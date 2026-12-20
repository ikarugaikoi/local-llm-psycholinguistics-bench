import json
from pathlib import Path
from eyealign import place, assign

pages = json.loads(Path("pages.json").read_text(encoding="utf-8"))
samples = json.loads(Path("fixations.json").read_text(encoding="utf-8"))
page = pages["図書室"]
g = dict(page["grid"], cols=3, indent=1)
try:
    assert place(g, [["窓", "から"], ["見た"]]) == [
        [None, (0, 0), (1, 0)], [(1, 1)], [None, (2, 0), (2, 1)]], "split region"
    hits, totals = assign(page["grid"], page["paragraphs"], samples["図書室"][:3])
    assert hits == [(0, 0, "first"), (0, 2, "first"), (1, 0, "first")], "tracker projection"
    assert totals == [(235, 0, 0), (202, 0, 0)] + [(0, 0, 0)] * 5, "durations"
except (AssertionError, NotImplementedError) as error:
    raise SystemExit(f"FAIL visible layout/assignment: {type(error).__name__} {error}")
print("ALL PASS")
