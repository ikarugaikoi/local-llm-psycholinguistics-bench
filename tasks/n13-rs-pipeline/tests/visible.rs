use trial_pipeline::{run, Failure, Stage};

#[test]
fn visible() {
    let out = run(
        ["春", "の", "雨"],
        2,
        3,
        |i, s| Ok::<_, ()>((i, s)),
        |i, (j, s)| {
            assert_eq!(i, j);
            Ok(format!("{i}/{s}"))
        },
    );
    assert_eq!(out.unwrap(), ["0/春", "1/の", "2/雨"]);
    let bad = run(
        10..15,
        1,
        1,
        |_, n| Ok(n),
        |_, n| if n == 12 { Err(n) } else { Ok(n) },
    );
    assert_eq!(
        bad,
        Err(Failure {
            index: 2,
            stage: Stage::Analyze,
            error: 12
        })
    );
    println!("ALL PASS");
}
