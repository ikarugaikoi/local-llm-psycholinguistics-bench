use fixation_book::*;
fn row(id: Id, start: Tick, end: Tick) -> Fixation {
    Fixation {
        id,
        trial: 7,
        eye: Eye::Left,
        span: Span { start, end },
    }
}

#[test]
fn visible() {
    let mut b = Book::new();
    let first = row(1, 10, 20);
    b.apply(&[Edit::Put(first.clone()), Edit::Put(row(2, 20, 30))])
        .unwrap();
    assert_eq!(b.len(), 2);
    let w = Span { start: 12, end: 20 };
    assert_eq!(
        b.hits(7, None, w),
        [first],
        "adjacent fixation at selection end"
    );
    assert_eq!(b.at(7, Some(Eye::Left), 20), [row(2, 20, 30)]);
    assert_eq!(
        b.summarize(7, None, w),
        Summary {
            hits: 1,
            dwell: [8, 0],
            covered: 8,
            gaps: vec![]
        }
    );
    assert_eq!(
        b.apply(&[Edit::Remove(1), Edit::Remove(99)]),
        Err(Rejected {
            at: 1,
            problem: Problem::Missing(99)
        })
    );
    assert!(b.get(1).is_some());
    println!("ALL PASS");
}
