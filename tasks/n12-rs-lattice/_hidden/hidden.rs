use reading_lattice::{best, segment, Path, Token};
use std::cmp::{Ordering, Reverse};
use std::time::{Duration, Instant};

struct Oracle {
    words: Vec<(&'static str, usize, usize, i64)>,
    matrix: Vec<Vec<i64>>,
}

impl Oracle {
    fn new() -> Self {
        let words = include_str!("../data/lexicon.tsv")
            .lines()
            .map(|l| {
                let cols: Vec<_> = l.split_whitespace().collect();
                (
                    cols[0],
                    cols[1].parse().unwrap(),
                    cols[2].parse().unwrap(),
                    cols[3].parse().unwrap(),
                )
            })
            .collect();
        let matrix = include_str!("../data/connection.tsv")
            .lines()
            .map(|l| l.split_whitespace().map(|x| x.parse().unwrap()).collect())
            .collect();
        Self { words, matrix }
    }

    fn walk(
        &self,
        s: &str,
        pos: usize,
        prev: usize,
        cost: i64,
        prefix: &mut Vec<Token>,
        out: &mut Vec<Path>,
    ) {
        if pos == s.len() {
            out.push(Path {
                cost: cost + self.matrix[prev][0],
                tokens: prefix.clone(),
            });
            return;
        }
        let mut next = Vec::new();
        for (row, &(surface, left, right, word)) in self.words.iter().enumerate() {
            if s[pos..].starts_with(surface) {
                next.push((surface.len(), Some(1 + row), left, right, word));
            }
        }
        if next.is_empty() {
            let classify = |c: char| {
                if c.is_ascii_digit() {
                    (4, 3, 3, 2)
                } else if c.is_ascii_alphabetic() {
                    (3, 3, 4, 1)
                } else if (0x3041..=0x3096).contains(&(c as u32)) {
                    (2, 2, 5, 1)
                } else {
                    (5, 1, 7, 0)
                }
            };
            let (cat, limit, base, step) = classify(s[pos..].chars().next().unwrap());
            for (i, (byte, c)) in s[pos..].char_indices().take(limit).enumerate() {
                if classify(c).0 != cat {
                    break;
                }
                next.push((
                    byte + c.len_utf8(),
                    None,
                    cat,
                    cat,
                    base + (1 + i as i64) * step,
                ));
            }
        }
        for (len, entry, left, right, word) in next {
            prefix.push(Token {
                start: pos,
                end: pos + len,
                entry,
            });
            self.walk(
                s,
                pos + len,
                right,
                cost + self.matrix[prev][left] + word,
                prefix,
                out,
            );
            prefix.pop();
        }
    }

    fn check(&self, s: &str, k: usize) {
        let mut paths = vec![];
        self.walk(s, 0, 0, 0, &mut vec![], &mut paths);
        paths.sort_by(order);
        assert_eq!(best(s), paths[0], "best {s:?}");
        paths.truncate(k);
        assert_eq!(segment(s, k), paths, "N-best {s:?} k={k}");
    }
}

fn order(a: &Path, b: &Path) -> Ordering {
    let key = |t: &Token| (t.entry, Reverse(t.end - t.start));
    a.cost
        .cmp(&b.cost)
        .then_with(|| a.tokens.iter().map(key).cmp(b.tokens.iter().map(key)))
}

fn short_lines() {
    let oracle = Oracle::new();
    for s in [
        "頁頁",
        "",
        "日本語は読む",
        "東京都",
        "東京は京都",
        "xABC",
        "912",
        "ぁゖ゗",
        "あみあ",
        "aBcd",
        "123456",
        "📝１Ａ a\n",
        "あ\u{3099}",
        "ABC々12",
        "読み読む",
    ] {
        for k in 0..=8 {
            oracle.check(s, k);
        }
    }
    let atoms = [
        "東京",
        "都",
        "京都",
        "日本語",
        "読む",
        "読み",
        "は",
        "本",
        "頁",
        "x",
        "A",
        "ABC",
        "1",
        "12",
        "あ",
        "ゖ",
        "。",
        "🦉",
    ];
    let mut seed = 20261210u32;
    let mut draw = || {
        seed = seed.wrapping_mul(1664525).wrapping_add(1013904223);
        (seed >> 10) as usize
    };
    for _ in 0..320 {
        let s: String = (0..draw() % 6 + 1)
            .map(|_| atoms[draw() % atoms.len()])
            .collect();
        oracle.check(&s, draw() % 9);
    }
}

fn long_lines() {
    let sizes = [48, 2048, 8192];
    let unit = "東京あx";
    let count = 2400;
    let repeated = sizes.map(|n| "頁".repeat(n));
    let passage = unit.repeat(count);
    let (tx, rx) = std::sync::mpsc::channel();
    let worker = std::thread::spawn(move || {
        let start = Instant::now();
        let pages = repeated.map(|s| segment(&s, 4));
        let mixed = segment(&passage, 3);
        tx.send((start.elapsed(), pages, mixed)).unwrap();
    });
    let (elapsed, pages, mixed) = match rx.recv_timeout(Duration::from_secs(8)) {
        Ok(batch) => batch,
        Err(std::sync::mpsc::RecvTimeoutError::Timeout) => panic!("long batch exceeded 8 s"),
        Err(_) => {
            worker.join().unwrap();
            unreachable!()
        }
    };
    worker.join().unwrap();
    println!("long batch {:.3}s", elapsed.as_secs_f64());
    for (n, paths) in sizes.into_iter().zip(pages) {
        assert_eq!(paths.len(), 4);
        for (rank, path) in paths.iter().enumerate() {
            assert_eq!((path.cost, path.tokens.len()), (4, n));
            for (j, token) in path.tokens.iter().enumerate() {
                let bit = if j + 2 == n {
                    rank / 2
                } else if j + 1 == n {
                    rank % 2
                } else {
                    0
                };
                assert_eq!(
                    token,
                    &Token {
                        start: 3 * j,
                        end: 3 * j + 3,
                        entry: Some(18 + bit)
                    }
                );
            }
        }
    }

    // A block has three segmentations, all ending with ASCII x (right ID 3).
    // Check that changing any later block costs more than either change to
    // the first block. This gives all three complete expected token streams.
    let oracle = Oracle::new();
    let block = |prev| {
        let mut paths = vec![];
        oracle.walk(unit, 0, prev, 0, &mut vec![], &mut paths);
        paths.sort_by(order);
        paths
    };
    let first = block(0);
    let rest = block(3);
    assert_eq!(first.len(), 3);
    assert!(first[2].cost - first[0].cost < rest[1].cost - rest[0].cost);
    assert_eq!(mixed.len(), first.len());
    for (path, initial) in mixed.iter().zip(first) {
        let later_cost = rest[0].cost - oracle.matrix[3][0];
        assert_eq!(path.cost, initial.cost + (count as i64 - 1) * later_cost);
        let mut tokens = path.tokens.iter();
        for j in 0..count {
            let local = if j == 0 { &initial } else { &rest[0] };
            for t in &local.tokens {
                assert_eq!(
                    tokens.next(),
                    Some(&Token {
                        start: j * unit.len() + t.start,
                        end: j * unit.len() + t.end,
                        entry: t.entry
                    }),
                    "block {j}"
                );
            }
        }
        assert!(tokens.next().is_none());
    }
}

#[test]
fn hidden() {
    short_lines();
    long_lines();
    println!("ALL PASS");
}
