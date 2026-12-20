use tier_export::{parse, Error, Kind};

#[test]
fn visible() {
    let export = "#校正\n\nr17\t本を\t名詞\nr17\t\"a\\tb\"\t\n";
    let rows = parse(export).unwrap();
    assert_eq!(rows.len(), 2);
    assert_eq!(
        (rows[0].line, rows[0].key, &*rows[0].form, &*rows[0].tag),
        (3, "r17", "本を", "名詞")
    );
    assert_eq!((&*rows[1].form, &*rows[1].tag), ("a\tb", ""));
    assert_eq!(
        parse("id\tbare"),
        Err(Error {
            line: 1,
            column: 8,
            kind: Kind::Missing
        })
    );
    assert_eq!(
        parse("i\t\"x"),
        Err(Error {
            line: 1,
            column: 5,
            kind: Kind::Unclosed
        })
    );
    println!("ALL PASS");
}
