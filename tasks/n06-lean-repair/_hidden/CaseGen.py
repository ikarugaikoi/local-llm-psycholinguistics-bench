"""Generate the deterministic behavioral probes for this task. Uses Python stdlib."""

def cases():
    import random
    rng = random.Random(612)
    def tree(depth):
        code = rng.randrange(4 if depth else 2)
        if code == 0:
            return ".rest", []
        if code == 1:
            n = rng.randrange(32)
            return f"(.cue {n})", [n]
        l, ls = tree(depth - 1)
        if code == 2:
            return f"(.turn {l})", ls[::-1]
        r, rs = tree(depth - 1)
        return f"(.join {l} {r})", ls + rs
    probes = []
    for i in range(48):
        t, xs = tree(5)
        tail = [rng.randrange(8) for _ in range(i % 5)]
        for b, prefix in [("true", xs[::-1]), ("false", xs)]:
            probes.append(f"(CueTape.emit {b} {t} {tail} == {prefix + tail})")
    return {"readerFrames": probes}
