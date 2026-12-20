use fixation_book::*;
use std::collections::BTreeMap;

fn row(id: Id, trial: Trial, eye: Eye, start: Tick, end: Tick) -> Fixation {
    Fixation {
        id,
        trial,
        eye,
        span: Span { start, end },
    }
}

fn load(rows: &[Fixation]) -> Book {
    let mut book = Book::new();
    book.apply(&rows.iter().cloned().map(Edit::Put).collect::<Vec<_>>())
        .unwrap();
    book
}

fn adjacent() {
    let left = row(Id::MAX, 7, Eye::Left, -9, 0);
    let right = row(0, 7, Eye::Right, 0, 10);
    let mut b = load(&[left.clone(), right.clone()]);
    let window = Span { start: -8, end: 0 };
    assert_eq!(b.hits(7, None, window), [left]);
    assert_eq!(b.at(7, None, 0), [right]);
    assert!(b.at(7, None, 10).is_empty());
    let mut copy = b.hits(7, None, window);
    copy[0].span.end = 7;
    assert_eq!(b.get(Id::MAX).unwrap().span.end, 0);
    assert_eq!(b.apply(&[]), Ok(()));
}

fn moved_rows() {
    let mut b = Book::new();
    assert!(b.is_empty());
    let v1 = row(9, 4, Eye::Left, -9, 10);
    let v2 = row(9, 4, Eye::Right, -5, 6);
    let v3 = row(9, 8, Eye::Right, 1, 12);
    let w = Span {
        start: -10,
        end: 14,
    };
    b.apply(&[Edit::Put(v1.clone())]).unwrap();
    let snapshot = b.clone();
    b.apply(&[Edit::Put(v2.clone())]).unwrap();
    assert!(
        b.hits(4, Some(Eye::Left), w).is_empty(),
        "old eye still indexed"
    );
    assert_eq!(b.at(4, None, 2), [v2.clone()]);
    b.apply(&[Edit::Put(v3.clone())]).unwrap();
    assert!(b.at(4, None, 2).is_empty(), "old trial still indexed");
    assert_eq!(snapshot.hits(4, None, w), [v1.clone()]);
    assert_eq!(
        b.apply(&[
            Edit::Put(v2.clone()),
            Edit::Remove(9),
            Edit::Remove(9),
            Edit::Put(v1.clone())
        ]),
        Err(Rejected {
            at: 2,
            problem: Problem::Missing(9)
        })
    );
    assert_eq!(b.get(9), Some(&v3));
    assert_eq!(b.hits(8, None, w), [v3]);
    assert!(b.hits(4, None, w).is_empty());
    for (l, r) in [(4, 4), (8, -1)] {
        let bad = row(51, 2, Eye::Left, l, r);
        assert_eq!(
            b.apply(&[Edit::Remove(9), Edit::Put(bad), Edit::Remove(77)]),
            Err(Rejected {
                at: 1,
                problem: Problem::EmptyOrReversed(51)
            })
        );
        assert_eq!(b.len(), 1);
    }
    b.apply(&[
        Edit::Remove(9),
        Edit::Put(v2.clone()),
        Edit::Put(v1.clone()),
    ])
    .unwrap();
    assert_eq!(b.hits(4, None, w), [v1]);
    b.apply(&[Edit::Remove(9)]).unwrap();
    assert!(b.is_empty());
}

fn ties() {
    let records = [
        row(Id::MAX, 3, Eye::Right, 1, 8),
        row(0, 3, Eye::Left, 1, 9),
        row(8, 3, Eye::Left, 1, 8),
        row(5, 3, Eye::Right, 0, 20),
    ];
    let b = load(&records);
    let want = [3, 2, 0, 1].map(|i| records[i].clone());
    assert_eq!(
        b.hits(3, None, Span { start: 4, end: 6 }),
        want,
        "(start,end,id) ties"
    );
    assert_eq!(b.at(3, None, 7), want);
}

fn full_width() {
    let w = Span {
        start: Tick::MIN,
        end: Tick::MAX,
    };
    let b = load(&[
        row(1, 0, Eye::Left, w.start, w.end),
        row(2, 0, Eye::Left, w.start, w.end),
        row(3, 0, Eye::Right, -1, 2),
    ]);
    let report = Summary {
        hits: 3,
        covered: u64::MAX,
        dwell: [2 * u128::from(u64::MAX), 3],
        gaps: vec![],
    };
    assert_eq!(b.summarize(0, None, w), report, "full signed-clock range");
    assert_eq!(b.at(0, None, Tick::MIN).len(), 2);
    assert!(b.at(0, None, Tick::MAX).is_empty());
    assert_eq!(
        b.summarize(0, Some(Eye::Right), w).gaps,
        [
            Span {
                start: w.start,
                end: -1
            },
            Span {
                start: 2,
                end: w.end
            }
        ]
    );
}

fn observations(
    rows: &BTreeMap<Id, Fixation>,
    trial: Trial,
    eye: Option<Eye>,
    w: Span,
) -> Vec<Fixation> {
    let mut hits: Vec<_> = rows
        .values()
        .filter(|r| {
            r.trial == trial
                && eye.is_none_or(|e| r.eye == e)
                && w.start.max(r.span.start) < w.end.min(r.span.end)
        })
        .cloned()
        .collect();
    hits.sort_by_key(|r| (r.span.start, r.span.end, r.id));
    hits
}

fn check_query(b: &Book, rows: &BTreeMap<Id, Fixation>, trial: Trial, eye: Option<Eye>, w: Span) {
    let hits = observations(rows, trial, eye, w);
    assert_eq!(b.hits(trial, eye, w), hits, "scan overlap");
    let at = observations(
        rows,
        trial,
        eye,
        Span {
            start: w.start,
            end: w.start + 1,
        },
    );
    assert_eq!(b.at(trial, eye, w.start), at, "scan instant");
    let mut summary = Summary {
        hits: hits.len(),
        ..Summary::default()
    };
    let mut timeline: Vec<Segment> = Vec::new();
    // These generated windows have small integral endpoints. Counting one
    // tick at a time is independent of interval clipping and event sweeping.
    for t in w.start..w.end {
        let mut n = [0u128; 2];
        for r in &hits {
            if r.span.start <= t && t < r.span.end {
                n[usize::from(r.eye == Eye::Right)] += 1;
            }
        }
        summary.dwell[0] += n[0];
        summary.dwell[1] += n[1];
        let eyes = match n {
            [0, 0] => Eyes::Neither,
            [0, _] => Eyes::Right,
            [_, 0] => Eyes::Left,
            _ => Eyes::Both,
        };
        if let Some(prev) = timeline.last_mut().filter(|s| s.eyes == eyes) {
            prev.span.end = t + 1;
        } else {
            timeline.push(Segment {
                span: Span {
                    start: t,
                    end: t + 1,
                },
                eyes,
            });
        }
        if eyes != Eyes::Neither {
            summary.covered += 1;
        }
    }
    summary.gaps = timeline
        .iter()
        .filter(|s| s.eyes == Eyes::Neither)
        .map(|s| s.span)
        .collect();
    assert_eq!(b.summarize(trial, eye, w), summary);
    if eye.is_none() {
        assert_eq!(b.timeline(trial, w), timeline);
    }
}

fn differential() {
    let mut seed = 917u32;
    let mut draw = |n| {
        seed = seed.wrapping_mul(1664525).wrapping_add(1013904223);
        (seed >> 9) % n
    };
    let mut b = Book::default();
    let mut model = BTreeMap::new();
    for _ in 0..450 {
        let mut edits = vec![];
        for _ in 0..1 + draw(5) {
            let id = u64::from(draw(27));
            let trial = draw(4);
            let eye = if draw(2) == 0 { Eye::Left } else { Eye::Right };
            let start = i64::from(draw(25)) - 12;
            edits.push(if draw(5) == 0 {
                Edit::Remove(id)
            } else {
                Edit::Put(row(id, trial, eye, start, start + i64::from(draw(14)) - 1))
            });
        }
        let mut staged = model.clone();
        let mut expected = Ok(());
        for (at, e) in edits.iter().enumerate() {
            let problem = match e {
                Edit::Put(r) if r.span.start >= r.span.end => Some(Problem::EmptyOrReversed(r.id)),
                Edit::Put(r) => {
                    staged.insert(r.id, r.clone());
                    None
                }
                Edit::Remove(id) if staged.remove(id).is_none() => Some(Problem::Missing(*id)),
                Edit::Remove(_) => None,
            };
            if let Some(problem) = problem {
                expected = Err(Rejected { at, problem });
                break;
            }
        }
        if expected.is_ok() {
            model = staged;
        }
        assert_eq!(b.apply(&edits), expected);
        assert_eq!((b.len(), b.is_empty()), (model.len(), model.is_empty()));
        for id in 0..27 {
            assert_eq!(b.get(id), model.get(&id));
        }
        let trial = draw(4);
        for w in [
            Span {
                start: -14,
                end: 27,
            },
            Span {
                start: i64::from(draw(22)) - 12,
                end: i64::from(draw(26)) - 8,
            },
        ] {
            for eye in [None, Some(Eye::Left), Some(Eye::Right)] {
                check_query(&b, &model, trial, eye, w);
            }
        }
    }
}

#[test]
fn hidden() {
    let checks: &[(&str, fn())] = &[
        ("adjacent", adjacent),
        ("relocated ID", moved_rows),
        ("chronological ties", ties),
        ("wide dwell", full_width),
        ("edit/query differential", differential),
    ];
    let mut failed = vec![];
    for &(name, check) in checks {
        if std::panic::catch_unwind(check).is_err() {
            failed.push(name);
        }
    }
    assert!(failed.is_empty(), "failed checks: {failed:?}");
    println!("ALL PASS");
}
