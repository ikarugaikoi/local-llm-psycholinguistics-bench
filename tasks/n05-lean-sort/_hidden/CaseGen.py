"""Generate the deterministic behavioral probes for this task. Uses Python stdlib."""

def cases():
    import random
    def check(a, xs):
        want = sorted(xs, key=lambda x: abs(x - a))
        return f"(Lag.rank {a} {xs} == {want})"
    groups = {"basicLag": [check(a, xs) for a, xs in
                           [(4, []), (7, [2]), (0, [3, 0, 2, 0]),
                            (8, [1, 10, 7, 8, 10])]]}
    groups["stableTies"] = [check(a, xs) for a, xs in
                            [(10, [12, 8, 10, 9, 11, 12]),
                             (12, [11, 13, 13, 11]), (8, [16, 0, 16, 0])]]
    rng = random.Random(20261205)
    groups["mixedLags"] = []
    for i in range(100):
        a = rng.randrange(1, 15)
        offset = 2**80 if i % 9 == 0 else 0
        xs = [offset + rng.randrange(2*a + 1) for _ in range(rng.randrange(26))]
        groups["mixedLags"].append(check(offset + a, xs))
    return groups
