use std::cell::{Cell, RefCell};
use std::collections::HashSet;
use std::rc::Rc;
use std::sync::{
    atomic::{AtomicBool, AtomicUsize, Ordering::SeqCst},
    Arc, Condvar, Mutex,
};
use std::thread;
use std::time::Duration;
use trial_pipeline::{Failure, Stage};

// Compiling this call with arbitrary type parameters checks that the
// implementation did not add Clone, Send or 'static bounds to the API.
fn run<I, J, O, E, P, A>(
    source: I,
    workers: usize,
    capacity: usize,
    prepare: P,
    analyze: A,
) -> Result<Vec<O>, Failure<E>>
where
    I: IntoIterator,
    P: FnMut(usize, I::Item) -> Result<J, E>,
    A: Fn(usize, J) -> Result<O, E> + Sync,
    J: Send,
    O: Send,
    E: Send,
{
    trial_pipeline::run(source, workers, capacity, prepare, analyze)
}

const LIMIT: Duration = Duration::from_secs(8);

struct ExitCount(Arc<AtomicUsize>);
impl Drop for ExitCount {
    fn drop(&mut self) {
        self.0.fetch_add(1, SeqCst);
    }
}
thread_local! { static ON_EXIT: RefCell<Option<ExitCount>> = const { RefCell::new(None) }; }

fn observe(exits: &Arc<AtomicUsize>, threads: &Mutex<HashSet<thread::ThreadId>>) {
    threads.lock().unwrap().insert(thread::current().id());
    ON_EXIT.with(|slot| {
        let mut slot = slot.borrow_mut();
        if slot.is_none() {
            *slot = Some(ExitCount(exits.clone()));
        }
    });
}

fn pool_and_lifetimes() {
    let owner = thread::current().id();
    let exits = Arc::new(AtomicUsize::new(0));
    let used = Mutex::new(HashSet::new());
    let gate = (Mutex::new(0), Condvar::new());
    let labels = [String::from("春"), String::from("雨")];
    let pulls = Rc::new(Cell::new(0));
    let source = (0..4096).map(|i| {
        assert_eq!(thread::current().id(), owner);
        pulls.set(pulls.get() + 1);
        Rc::new((i, labels[i % 2].as_str()))
    });
    let mut next = 0;
    let answers = run(
        source,
        4,
        0,
        |i, local| {
            assert_eq!((thread::current().id(), i, local.0), (owner, next, next));
            next += 1;
            Ok::<_, ()>((Box::new(i), local.1))
        },
        |i, (j, label)| {
            assert_ne!(thread::current().id(), owner, "analysis ran on the caller");
            assert_eq!(i, *j);
            observe(&exits, &used);
            if i < 4 {
                let mut n = gate.0.lock().unwrap();
                *n += 1;
                gate.1.notify_all();
                let (n, _) = gate.1.wait_timeout_while(n, LIMIT, |n| *n < 4).unwrap();
                assert_eq!(*n, 4, "four workers must overlap at capacity zero");
            }
            if i % 17 == 0 {
                thread::yield_now();
            }
            Ok((i, label))
        },
    )
    .unwrap();
    assert_eq!(used.into_inner().unwrap().len(), 4, "pool reuse");
    assert_eq!(exits.load(SeqCst), 4, "worker still alive after success");
    assert_eq!((next, pulls.get(), answers.len()), (4096, 4096, 4096));
    for (i, result) in answers.into_iter().enumerate() {
        assert_eq!(result, (i, labels[i % 2].as_str()));
    }
}

#[derive(Debug, PartialEq)]
struct Fault(usize); // deliberately move-only

fn errors() {
    let exits = Arc::new(AtomicUsize::new(0));
    let used = Mutex::new(HashSet::new());
    let prepared = Cell::new(0);
    let outcome = run(
        0..100,
        3,
        3,
        |i, _| {
            assert!(i <= 4, "prepared beyond a prepare failure");
            prepared.set(i + 1);
            if i == 4 {
                Err(Fault(104))
            } else {
                Ok(i)
            }
        },
        |i, _| {
            observe(&exits, &used);
            assert!(i < 4);
            if i == 2 {
                Err(Fault(102))
            } else {
                Ok(i)
            }
        },
    );
    assert_eq!(
        outcome,
        Err(Failure {
            index: 2,
            stage: Stage::Analyze,
            error: Fault(102)
        }),
        "earlier analysis failure outranks later prepare failure"
    );
    assert!((3..=5).contains(&prepared.get()));
    assert_eq!(
        exits.load(SeqCst),
        used.into_inner().unwrap().len(),
        "worker alive after failure"
    );

    let gate = (Mutex::new(false), Condvar::new());
    let got = run(
        0..150,
        2,
        1,
        |_, x| Ok(x),
        |i, x| {
            if i == 0 {
                let (ready, _) = gate
                    .1
                    .wait_timeout_while(gate.0.lock().unwrap(), LIMIT, |v| !*v)
                    .unwrap();
                assert!(*ready, "second worker never entered");
                return Err("first");
            }
            if i == 1 {
                *gate.0.lock().unwrap() = true;
                gate.1.notify_one();
                return Err("second");
            }
            Ok(x)
        },
    );
    assert_eq!(
        got,
        Err(Failure {
            index: 0,
            stage: Stage::Analyze,
            error: "first"
        })
    );
}

fn window_and_cancellation() {
    // A failing prefix of an unbounded source. Polling outside its window
    // panics immediately, even for an implementation trying to collect it.
    for (w, cap, fail) in [(1, 0, 0), (4, 0, 8), (3, 1, 5), (2, 11, 57), (16, 64, 127)] {
        let done: Vec<_> = (0..fail + w + cap)
            .map(|_| AtomicBool::new(false))
            .collect();
        let mut index = 0usize;
        let source = std::iter::from_fn(|| {
            let i = index;
            index += 1;
            assert!(i < fail + w + cap, "polled past the failing window at {i}");
            if let Some(last) = i.checked_sub(w + cap) {
                assert!(
                    done[..=last].iter().all(|b| b.load(SeqCst)),
                    "unfinished prefix at poll {i}"
                );
            }
            Some(i)
        });
        let result = run(
            source,
            w,
            cap,
            |i, x| {
                assert_eq!(i, x);
                Ok(i)
            },
            |i, _| {
                if i == fail {
                    return Err(i);
                }
                if i % 3 == 0 {
                    thread::yield_now();
                }
                assert!(!done[i].swap(true, SeqCst), "job analyzed twice");
                Ok(i)
            },
        );
        assert_eq!(
            result,
            Err(Failure {
                index: fail,
                stage: Stage::Analyze,
                error: fail
            })
        );
        assert!(done[..fail].iter().all(|b| b.load(SeqCst)));
    }
}

fn serial_oracle() {
    let mut seed = 314159u32;
    let mut draw = || {
        seed = seed.wrapping_mul(1664525).wrapping_add(1013904223);
        (seed >> 12) as usize
    };
    for trial in 0..110 {
        let n = draw() % 73;
        let p = draw() % (n + 5);
        let a = draw() % (n + 5);
        let workers = 1 + draw() % 5;
        let capacity = draw() % 6;
        let expected = (0..n)
            .map(|i| {
                if i == p {
                    Err(Failure {
                        index: i,
                        stage: Stage::Prepare,
                        error: (i, 1),
                    })
                } else if i == a {
                    Err(Failure {
                        index: i,
                        stage: Stage::Analyze,
                        error: (i, 2),
                    })
                } else {
                    Ok(i * i + 1)
                }
            })
            .collect::<Result<Vec<_>, _>>();
        let mut polls = 0;
        let source = std::iter::from_fn(|| {
            assert!(polls <= n, "polled after None");
            let i = polls;
            polls += 1;
            (i < n).then_some(i)
        });
        let got = run(
            source,
            workers,
            capacity,
            |i, x| {
                if i == p {
                    Err((i, 1))
                } else {
                    Ok(x * x)
                }
            },
            |i, y| if i == a { Err((i, 2)) } else { Ok(y + 1) },
        );
        assert_eq!(got, expected, "trial {trial}");
    }
    assert!(run(
        std::iter::empty::<usize>(),
        2,
        0,
        |_, _| Err::<(), _>(1),
        |_, _| Err::<(), _>(2)
    )
    .unwrap()
    .is_empty());
}

#[test]
fn hidden() {
    // Propagate panics with their case names. A stuck join or send cannot keep
    // this test binary alive beyond the watchdog.
    let (tx, rx) = std::sync::mpsc::channel();
    thread::spawn(move || {
        let status = std::panic::catch_unwind(|| {
            window_and_cancellation();
            pool_and_lifetimes();
            errors();
            serial_oracle();
        });
        let _ = tx.send(status);
    });
    let result = rx
        .recv_timeout(Duration::from_secs(30))
        .expect("pipeline watchdog: possible deadlock");
    if let Err(panic) = result {
        std::panic::resume_unwind(panic);
    }
    println!("ALL PASS");
}
