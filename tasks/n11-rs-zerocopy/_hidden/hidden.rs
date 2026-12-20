use std::borrow::Cow;
use tier_export::{parse, Error, Kind::*};

fn diagnostics() {
    let cases = [
        ("\tid\tx", EmptyKey, 1),
        ("\"id\"\tx\ty", Quote, 1),
        (" 記\"\tx\ty", Quote, 3),
        (" 番\ta\"\tz", Quote, 5),
        ("語\tあ\t字\r", Carriage, 6),
        ("r\r\tx\ty", Carriage, 2),
        ("r\t\"猫\r\"\tt", Carriage, 5),
        ("r\t\"猫\\\r", Escape, 5),
        ("r\t裸\t\"読\\x", Escape, 7),
        ("番\t\"\\", Escape, 4),
        ("r\t\"字\\n", Unclosed, 7),
        ("r\t\"\" \tz", AfterQuote, 5),
        ("r\t\t\"a\"\r", AfterQuote, 7),
        ("  #comment", Missing, 11),
        ("r\t\"猫\"", Missing, 6),
        ("r\t\t\t\"", Extra, 4),
        ("e\u{301}🦉\t\u{301}\t読\t", Extra, 8),
        ("r\t猫\r\r\n", Carriage, 4),
        ("r\t\"z\\\r\n", Escape, 5),
        ("r\tx\t\"x\n", Unclosed, 7),
    ];
    for (line, kind, column) in cases {
        let input = format!("\n#任意\r\"\\\n済\t処理\t済\r\n{line}");
        assert_eq!(
            parse(&input),
            Err(Error {
                line: 4,
                column,
                kind
            }),
            "{line:?}"
        );
    }
}

// Generate encoded and decoded text together; record offsets before appending
// each field so identical spellings and empty slices can be distinguished.
#[derive(Debug)]
struct Field {
    value: String,
    pos: usize,
    owned: bool,
}

fn field(text: &mut String, n: usize) -> Field {
    let (wire, value, skip, owned) = [
        ("", "", 0, false),
        ("\"\"", "", 1, false),
        ("猫", "猫", 0, false),
        ("\"猫\"", "猫", 1, false),
        (" ab#\\t ", " ab#\\t ", 0, false),
        ("\"日\t月\"", "日\t月", 1, false),
        ("🦉e\u{301}", "🦉e\u{301}", 0, false),
        ("\"\\n\"", "\n", 1, true),
        ("\"語\\\\尾\\\"\"", "語\\尾\"", 1, true),
        ("\"\\t\\n猫\\t\"", "\t\n猫\t", 1, true),
    ][n % 10];
    let pos = text.len() + skip;
    text.push_str(wire);
    Field {
        value: value.to_owned(),
        pos,
        owned,
    }
}

fn check(input: &str, got: &Cow<'_, str>, expected: Field) {
    assert_eq!(got.as_ref(), expected.value, "decoded text");
    assert_eq!(
        matches!(got, Cow::Owned(_)),
        expected.owned,
        "storage for {expected:?}"
    );
    if !expected.owned {
        assert_eq!(
            got.as_ptr(),
            input[expected.pos..].as_ptr(),
            "wrong source occurrence"
        );
    }
}

fn views() {
    for blank in ["", "\n", "\r\n#\t\r\n", "#\\\"\r"] {
        assert!(parse(blank).unwrap().is_empty());
    }
    let mut state = 73u32;
    let mut draw = || {
        state = state.wrapping_mul(1664525).wrapping_add(1013904223);
        (state >> 12) as usize
    };
    let mut text = String::new();
    let mut expected = Vec::new();
    let mut line = 0;
    for i in 0..600 {
        if draw() % 3 == 0 {
            text.push_str("#\t\"\rX\r\n\n");
            line += 2;
        }
        line += 1;
        let pos = text.len();
        let key = ["同", " r", "x\\y", "📝", "e\u{301}"][draw() % 5];
        text.push_str(key);
        text.push('\t');
        let form = field(&mut text, draw());
        text.push('\t');
        let tag = field(&mut text, draw());
        expected.push((line, pos, key, form, tag));
        if i != 599 {
            text.push_str(if draw() % 2 == 0 { "\r\n" } else { "\n" });
        }
    }
    let rows = parse(&text).unwrap();
    assert_eq!(rows.len(), expected.len());
    for (row, (line, pos, key, form, tag)) in rows.iter().zip(expected) {
        assert_eq!((row.line, row.key), (line, key));
        assert_eq!(row.key.as_ptr(), text[pos..].as_ptr());
        check(&text, &row.form, form);
        check(&text, &row.tag, tag);
    }
}

#[test]
fn hidden() {
    let _: for<'a> fn(&'a str) -> Result<Vec<tier_export::Row<'a>>, Error> = parse;
    diagnostics();
    views();
    println!("ALL PASS");
}
