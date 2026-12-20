import hashlib
import json
import random
from pathlib import Path
from eyealign import place, assign

GRID = dict(cols=3, indent=1, width=7, height=8, pitch=11, left=-4, top=9, slack=5)
PUNCT = "、。，．！？）」』】"


def typeset(g, paragraphs):
    # Slice a flattened paragraph into regular-width portions with one lookahead.
    result = []
    next_id = 0
    for paragraph in paragraphs:
        chars = [(char, (next_id + i, j)) for i, word in enumerate(paragraph)
                 for j, char in enumerate(word)]
        next_id += len(paragraph)
        indent = [None] * g["indent"]
        start = 0
        while True:
            end = min(len(chars), start + g["cols"] - len(indent))
            if end < len(chars) and chars[end][0] in PUNCT:
                end += 1
            result.append(indent + [cell for _, cell in chars[start:end]])
            if end == len(chars):
                break
            indent = []
            start = end
    return result


def trace(g, ps, samples):
    # Hit-test printed rectangles directly. Classify from prior region history.
    rows = typeset(g, ps)
    history, hits = [], []
    totals = [[0, 0, 0] for p in ps for _ in p]
    for x, y, ms, hint in samples:
        found = None
        for r, row in enumerate(rows):
            if hint is not None and hint != r:
                continue
            extra = 0 if hint is None else g["slack"]
            t = g["top"] + r * g["pitch"]
            if t-extra <= y < t+g["height"]+extra:
                for c, cell in enumerate(row):
                    l = g["left"] + c * g["width"]
                    if l <= x < l+g["width"]:
                        found = cell
        if found is None:
            hits.append((None, None, "off"))
            continue
        rid, offset = found
        if any(old > rid for old in history):
            phase = 1
        elif rid in history and any(old < rid for old in history[history.index(rid):]):
            phase = 2
        else:
            phase = 0
        history.append(rid)
        hits.append((rid, offset, ["first", "regression", "return"][phase]))
        totals[rid][phase] += ms
    return hits, list(map(tuple, totals))


def fixtures():
    expected = {"pages.json": "653ae77055898fe8e77746106342eecc9081261de7b73df7f50f768af3b69664",
                "fixations.json": "4ae33fc08da58d23fa8e9fce02febbc6cfe2b3709980f5db2ba135110aec5968"}
    for name, digest in expected.items():
        assert hashlib.sha256(Path(name).read_bytes()).hexdigest() == digest, name
    pages = json.loads(Path("pages.json").read_bytes())
    logs = json.loads(Path("fixations.json").read_bytes())
    for name, page in pages.items():
        g, ps = page["grid"], page["paragraphs"]
        assert assign(g, ps, logs[name]) == trace(g, ps, logs[name]), name


def line_breaks():
    for cols in range(1, 6):
        for indent in range(cols):
            g = dict(GRID, cols=cols, indent=indent)
            for ch in PUNCT + "「 A":
                ps = [["あ" * (cols-indent), ch*3, "舟"], [], ["空"], []]
                assert place(g, ps) == typeset(g, ps), (cols, indent, ch)
    assert place(GRID, []) == []


def boundaries():
    # Test every boundary without introducing history effects.
    g = GRID
    ps = [[], ["朝日", "が昇る"], ["海"]]
    for y in range(-1, 65):
        for hint in (None, -1, 0, 1, 2, 3, 4, 8):
            samples = [(x, y, 3, hint) for x in (-5,-4,2,3,9,10,16,17,24)]
            assert assign(g, ps, samples) == trace(g, ps, samples), (y, hint)
    assert assign(g, [], [(0,0,1,None)]) == ([(None,None,"off")], [])


def pass_history():
    g = dict(GRID, cols=12, indent=0)
    ps = [["ab","c","d","e","f"]]
    path = [0, 1, None, 1, 4, 0, 2, 3, 4, None, 4, 2, 5]
    samples = [(g["left"] + (c if c is not None else 15)*7, 9, i+3, 0)
               for i,c in enumerate(path)]
    assert assign(g, ps, samples) == trace(g, ps, samples)


def generated():
    rng = random.Random(27954)
    for i in range(110):
        cols = rng.randint(1, 6)
        g = dict(GRID, cols=cols, indent=rng.randrange(cols), slack=rng.randrange(15),
                 height=rng.randint(1, 11), left=rng.randrange(-5, 15), width=rng.randint(1, 9))
        ps = [["".join(rng.choices("調査員🛶か\u3099 A"+PUNCT, k=rng.randint(1, 7)))
               for _ in range(rng.randrange(6))] for _ in range(rng.randrange(5))]
        layout = typeset(g, ps)
        assert place(g, ps) == layout, i
        samples = []
        for _ in range(65):
            row = rng.randrange(-1, len(layout)+1)
            x = g["left"] + rng.randrange(-2, (cols+2)*g["width"])
            y = g["top"] + row*g["pitch"] + rng.randrange(g["pitch"])
            hint = rng.choice([None, row, row, row-1, row+1])
            samples.append((x, y, rng.randrange(1, 301), hint))
        assert assign(g, ps, samples) == trace(g, ps, samples), i


failed = []
for label, fn in [("recordings", fixtures), ("hanging-and-breaks", line_breaks),
                  ("pixel-boundaries", boundaries), ("frontier-return", pass_history),
                  ("generated-pages", generated)]:
    try:
        fn()
    except Exception as error:
        print(f"FAIL {label}: {type(error).__name__} {str(error)[:90]}")
        failed.append(label)
if failed:
    raise SystemExit("FAILED " + ", ".join(failed))
print("ALL PASS")
