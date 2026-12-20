use reading_lattice::{best, segment, Path, Token};

#[test]
fn visible() {
    assert_eq!(
        segment("", 3),
        vec![Path {
            cost: 0,
            tokens: vec![]
        }]
    );
    assert!(segment("日本", 0).is_empty());
    let only = |cost, end, entry| Path {
        cost,
        tokens: vec![Token {
            start: 0,
            end,
            entry,
        }],
    };
    assert_eq!(best("本"), only(5, 3, Some(13)));
    assert_eq!(best("🦉"), only(8, 4, None));
    assert_eq!(
        segment("東京", 2),
        vec![only(-1, 6, Some(6)), only(6, 6, Some(1))]
    );
    println!("ALL PASS");
}
