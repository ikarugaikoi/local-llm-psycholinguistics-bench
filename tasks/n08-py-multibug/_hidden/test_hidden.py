import math
import random
import unicodedata
from collections import Counter
from slipindex import Corpus

LEX = {"東京": "city", "東京駅": "station", "駅前": "front", "ガ": "ga",
       "ss": "double", "か": "ka", "a": "alpha", "東京駅長室": "office"}


def fields(record, names):
    return tuple(getattr(record, key) for key in names.split())


def rejects(error, fn, *args):
    try:
        fn(*args)
    except error:
        return
    raise AssertionError(f"expected {error.__name__} for {args!r}")


def reader():
    source = "\r\n@\tA\r\nX\t  word\t \r\n\r\n+\t\r\n+\t次\t\r\n@\tB\n@\tZ\nY\t"
    c = Corpus(source, {})
    assert c.documents == ("A", "B", "Z")
    assert isinstance(c.turns, tuple)
    assert [fields(t, "document number speaker text") for t in c.turns] == [
        ("A", 1, "X", "  word\t \n\n次\t"), ("Z", 1, "Y", "")]
    assert c.export() == "@\tA\nX\t  word\t \n+\t\n+\t次\t\n@\tB\n@\tZ\nY\t\n"
    assert c.export("missing") == "@\tA\n@\tB\n@\tZ\n"
    assert Corpus("", {}).export() == ""
    assert c.export("Y") == "@\tA\n@\tB\n@\tZ\nY\t\n"
    assert Corpus(c.export(), {}).turns == c.turns


def validation():
    for src in ["x", " \n", "\ttext", "@\t", "@\ta\tb", "@\ta\n@\ta", "X\tx",
                "+\t", "@\tA\n+\tx", "@\tA\ns\tx\n@\tB\n+\ty"]:
        rejects(ValueError, Corpus, src, {})
    for lex in [{"": "x"}, {"a\tb": "x"}, {"x": ""}, {"　": "x"}]:
        rejects(ValueError, Corpus, "", lex)
    c = Corpus("@\ta\ns\t甲 乙", {})
    for method in [c.find, c.neighbors]:
        rejects(ValueError, method, [])
        rejects(ValueError, method, ["x"], -1)
    rejects(KeyError, c.tokens, "b", 1)
    rejects(KeyError, c.locate, "a", 0, 0, 0)
    for a, b in [(-1, 0), (2, 1), (0, 4)]:
        rejects(ValueError, c.locate, "a", 1, a, b)


def brute_tokens(raw):
    units = []
    for i, ch in enumerate(raw):
        if units and (unicodedata.combining(ch) or ch in "ﾞﾟ"):
            units[-1] += ch
        else:
            units.append(ch)
    norm = ""
    spans = []
    offset = 0
    for unit in units:
        expansion = unicodedata.normalize("NFKC", unit).casefold()
        norm += expansion
        spans += [(offset, offset + len(unit))] * len(expansion)
        offset += len(unit)
    i = 0
    answer = []
    while i < len(norm):
        if norm[i].isspace():
            i += 1
            continue
        matches = [word for word in LEX if norm.startswith(word, i)]
        word = max(matches, key=len) if matches else norm[i]
        j = i + len(word)
        answer.append((LEX.get(word, word), spans[i][0], spans[j-1][1]))
        i = j
    return answer


def selection():
    rng = random.Random(38119)
    pieces = ["東京駅長", "東京駅", "駅前", "ｶﾞ", "ﾊﾟ", "か\u3099", "ß", "ﬃ", "Ａ",
              "東", "\u0301", " ", "\t", "  ", "　", "x", "a"]
    for raw in ["ｶﾞﾊﾟ", "ﬃß", "東京駅長", "", " \t "] + [
        "".join(rng.choices(pieces, k=rng.randrange(1, 10))) for _ in range(100)
    ]:
        c = Corpus("@\ta\ns\t" + raw, LEX)
        expected = brute_tokens(raw)
        actual = c.tokens("a", 1)
        assert isinstance(actual, tuple)
        assert [fields(t, "key start stop") for t in actual] == expected, repr(raw)
        for a in range(len(raw) + 1):
            for b in range(a, len(raw) + 1):
                touched = [i for i, (_, lo, hi) in enumerate(expected) if a < b and a < hi and b > lo]
                hit = c.locate("a", 1, a, b)
                if touched:
                    i, j = touched[0], touched[-1]
                    l, r = expected[i][1], expected[j][2]
                    assert fields(hit, "first past start stop surface") == (i, j+1, l, r, raw[l:r])
                else:
                    assert hit is None


def search():
    c = Corpus("@\ta\ns\t甲　ß 乙\ns\t丙", {})
    assert c.find(["乙", "丙"]) == []
    assert [fields(h, "start stop surface left right") for h in c.find(["s"])] == [
        (2, 3, "ß", ("甲",), ("s","乙")), (2, 3, "ß", ("甲","s"), ("乙",))]
    assert [fields(h, "start stop surface") for h in c.find(["甲","s","s","乙"])] == [
        (0,5,"甲　ß 乙")]
    rng = random.Random(1107)
    docs = ["録音乙", "録音甲"]
    lines = []
    archive = []
    for doc in docs:
        lines.append("@\t" + doc)
        for number in range(1, 18):
            speaker = rng.choice(["調査者", "参加者"])
            raw = "猫 猫猫" if number == 1 else "".join(rng.choices(["東京駅", "猫", "猫", "ß", "犬", " "], k=10))
            lines.append(speaker + "\t" + raw)
            archive.append((doc, number, speaker, raw, brute_tokens(raw)))
    c = Corpus("\n".join(lines), LEX)
    for phrase in [("猫",), ("猫", "猫"), ("station", "猫"), ("double",), ("none",)]:
        for radius in (0, 1, 2, 13):
            for who in (None, "調査者", "参加者"):
                hits = []
                counts = Counter()
                for doc, n, speaker, raw, tokens in archive:
                    if who is not None and speaker != who:
                        continue
                    keys = tuple(t[0] for t in tokens)
                    for i in range(len(keys)):
                        j = i + len(phrase)
                        if keys[i:j] != phrase:
                            continue
                        lo, hi = tokens[i][1], tokens[j-1][2]
                        left, right = keys[max(0, i-radius):i], keys[j:j+radius]
                        hits.append((doc, n, speaker, lo, hi, raw[lo:hi], left, right))
                        for p in range(len(keys)):
                            offset = p-i if p < i else p-j+1 if p >= j else 0
                            if 0 < abs(offset) <= radius:
                                counts[offset, keys[p]] += 1
                got = c.find(phrase, radius, who)
                assert isinstance(got, list)
                assert [fields(h, "document number speaker start stop surface left right") for h in got] == hits
                want = sorted([(o,k,v) for (o,k),v in counts.items()], key=lambda r: (r[0],-r[2],r[1]))
                near = c.neighbors(phrase, radius, who)
                assert isinstance(near, list)
                assert [fields(r, "offset key count") for r in near] == want


def profile():
    c = Corpus("@\tC\nx\tb b a\nx\ta\ny\tb\n@\tB\ny\tc\n@\tA", {})
    for speaker, expected in [
        (None, [("b", 3, 1, 0.2), ("a", 2, 1, 2/15), ("c", 1, 1, 1/3)]),
        ("x", [("a", 2, 1, 1/6), ("b", 2, 1, 1/6)]), ("z", [])]:
        rows = c.profile(speaker)
        assert isinstance(rows, list)
        assert [fields(r, "key count documents") for r in rows] == [r[:3] for r in expected]
        assert all(math.isclose(r.mean_share, w[3], rel_tol=0, abs_tol=1e-12) for r,w in zip(rows,expected))
    c = Corpus("@\tD\ns\ta\n@\tE\ns\ta", {})
    assert fields(c.profile()[0], "documents mean_share") == (2, 1.0)
    assert c.export("s") == "@\tD\ns\ta\n@\tE\ns\ta\n"


checks = [("verbatim-reader", reader), ("invalid-input", validation),
          ("segmentation-and-selection", selection), ("overlaps-and-context", search),
          ("document-shares", profile)]
failed = []
for name, check in checks:
    try:
        check()
    except Exception as error:
        print(f"FAIL {name}: {type(error).__name__} {str(error)[:100]}")
        failed.append(name)
if failed:
    raise SystemExit("FAILED " + ", ".join(failed))
print("ALL PASS")
