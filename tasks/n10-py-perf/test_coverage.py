from coverage_log import replay

cases = [
    ("empty", [("inspect", 22)], [(0, 0, 0)]),
    ("two cards", [("file", ["海","海","藻"]), ("file", ["藻"]), ("inspect", 2),
                   ("file", []), ("inspect", 2), ("withdraw", 1), ("inspect", 5)],
     [(1,1,0), (1,0,0), (1,1,0)]),
]
for label, events, expected in cases:
    try:
        assert replay(events) == expected
    except (AssertionError, NotImplementedError) as error:
        raise SystemExit(f"FAIL {label}: {type(error).__name__}")
print("ALL PASS")
