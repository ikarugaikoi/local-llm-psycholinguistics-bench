"""Generate the deterministic behavioral probes for this task. Uses Python stdlib."""

def visible_groups():
    return {"closedDiscourse": [
        "(infer [] (.name 3) == some .entity)",
        "(infer [] (.var 2) == none)",
        "(infer [] (.pack 7 (.name 4) (.cite 7 4)) == some (.sigma 7))",
        "(infer [] (.snd (.pack 7 (.name 4) (.cite 7 4))) == some (.fact 7 (.name 4)))",
        "(infer [] (.pack 7 (.name 5) (.cite 7 4)) == none)",
    ]}

# Small nominal syntax represented by tuples. The oracle enumerates typing
# conclusions and checks each constructor's premises against those judgments.
def judgments(ctx, term):
    op, *args = term
    ent = ("entity",)
    def types(t):
        return judgments(ctx, t)
    if op == "var":
        return [v for k, v in ctx if k == args[0]][:1]
    if op == "name":
        return [ent]
    if op == "cite":
        k, n = args
        return [("fact", k, ("name", n))]
    if op == "pack":
        k, w, p = args
        return [("sigma", k) for a in types(w) for b in types(p)
                if a == ent and b == ("fact", k, w)]
    if op in ("fst", "snd"):
        p, = args
        witness = p[2] if p[0] == "pack" else ("fst", p)
        return [ent if op == "fst" else ("fact", a[1], witness)
                for a in types(p) if a[0] == "sigma"]
    if op == "lam":
        k, x, body = args
        if any(slot == x for slot, _ in ctx):
            return []
        return [("pi", k) for a in judgments([(x, ent)] + ctx, body)
                if a == ("fact", k, ("var", x))]
    if op == "app":
        f, w = args
        return [("fact", a[1], w) for a in types(f) for b in types(w)
                if a[0] == "pi" and b == ent]
    raise ValueError(term)


def render(t):
    if isinstance(t, int):
        return str(t)
    return "(." + " ".join([t[0]] + [render(x) for x in t[1:]]) + ")"


def probe(ctx, t):
    decls = ", ".join(f"({i}, {render(a)})" for i, a in ctx)
    types = judgments(ctx, t)
    want = "some " + render(types[0]) if types else "none"
    return f"(infer [{decls}] {render(t)} == {want})"


def cases():
    import random
    groups = visible_groups()
    rng = random.Random(71206)
    for i in range(12):
        k, x = rng.randrange(16), rng.randrange(30, 50)
        var = lambda n: ("var", n)
        box, fn, w = var(0), var(1), var(x)
        who, ev = ("fst", box), ("snd", box)
        ctx = [(0, ("sigma", k)), (1, ("pi", k)), (1, ("entity",)),
               (2, ("entity",)), (3, ("fact", k, ("name", x)))]
        lam = ("lam", k, x, ("app", fn, w))
        closed = ("pack", k, ("name", x), ("cite", k, x))
        tests = {
            "openWitness": [ev, ("pack", k, who, ev), ("snd", ("pack", k, who, ev))],
            "slotLookup": [fn, var(3), var(5), ("app", var(2), w)],
            "dependentPi": [lam, ("app", lam, who), ("app", fn, ("fst", closed)),
                            ("app", ("lam", k, x, ("cite", k, x)), who)],
            "freshBinder": [("lam", k, 2, ("app", fn, var(2))),
                            ("lam", k+1, x, ("app", fn, w)), ("lam", k, x, var(3))],
            "projectionShape": [("snd", closed), ("fst", closed), ("fst", ev),
                                ("snd", fn), ("fst", ("pack", k, who, ("cite", k, x)))],
            "indexIdentity": [("pack", k, ("name", x), var(3)),
                              ("pack", k+1, who, ("app", fn, who)),
                              ("pack", k, who, ("app", fn, var(2))),
                              ("pack", k, ("fst", closed), ("snd", closed)),
                              ("pack", k, ("cite", k, x), ("cite", k, x))],
            "domainAndHead": [("app", fn, ev), ("app", var(9), ("name", x)),
                              ("app", closed, who), ("app", fn, ("name", x))]
        }
        for name, terms in tests.items():
            groups.setdefault(name, []).extend(probe(ctx, t) for t in terms)
    ctx = [(0, ("sigma", 1)), (3, ("pi", 1)), (8, ("fact", 1, ("var", 99)))]
    groups["uncheckedContext"] = [probe(ctx, ("var", 8))]
    terms = [("var", 0), ("var", 3), ("name", 6), ("cite", 1, 6),
             ("pack", 1, ("name", 6), ("cite", 1, 6))]
    mixed = []
    for i in range(72):
        p, w = rng.choices(terms, k=2)
        k = rng.randrange(3)
        options = [("fst", p), ("snd", p), ("app", p, w), ("pack", k, w, p),
                   ("lam", k, i, p), ("pack", 1, ("fst", p), ("snd", p)),
                   ("snd", ("pack", 1, w, ("app", ("var", 3), w)))]
        candidate = rng.choice(options)
        mixed.append(probe(ctx, candidate))
        if len(repr(candidate)) < 240:
            terms.append(candidate)
    groups["nestedTerms"] = mixed
    return groups
