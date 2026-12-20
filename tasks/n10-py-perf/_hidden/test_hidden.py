import hashlib
import random
import signal
from collections import Counter
from coverage_log import replay


def brute(events):
    deck = []
    result = []
    for kind, arg in events:
        if kind == "inspect":
            start = max(0, len(deck)-arg)
            block = deck[start:]
            keys = {x for line in block for x in line}
            histogram = Counter(min(3, sum(key in line for line in block)) for key in keys)
            result.append((histogram[1], histogram[2], histogram[3]))
        elif kind == "withdraw":
            deck = deck[:len(deck)-arg]
        else:
            deck.append(arg)
    return result


def boundaries():
    cards = [[], ["", "絵", "絵"], ["絵", "Ａ"], ["A", "絵"], ["絵"], ["絵", ""]]
    stream = []
    for i, labels in enumerate(cards, 1):
        stream.append(("file", labels))
        stream.extend(("inspect", w) for w in range(i+3))
    for i in range(len(cards), 0, -1):
        stream.extend([("withdraw", 0), ("withdraw", 1), ("file", ["e\u0301","é",""]),
                       ("inspect", i), ("inspect", 1), ("withdraw", 1), ("inspect", i+1)])
    assert replay(stream) == brute(stream)
    correction = [("file", ["海"])] * 5 + [("withdraw", 2), ("inspect", 6)]
    assert replay(correction) == [(0, 0, 1)], "third surviving occurrence after correction"
    assert replay([]) == []
    assert replay([("file", [])]) == []


def short_edits():
    rng = random.Random(80523)
    labels = ["猫","ﾈｺ","ねこ","", "冊","駅","(", "７", "7", "川", "川辺"]
    for i in range(125):
        stream = []
        depth = 0
        for _ in range(rng.randint(10, 120)):
            n = rng.randrange(10)
            if n < 5:
                stream.append(("file", rng.choices(labels, k=rng.randrange(9))))
                depth += 1
            elif n < 7:
                count = rng.randrange(depth+1)
                stream.append(("withdraw", count))
                depth -= count
            else:
                stream.append(("inspect", rng.randrange(depth+7)))
        assert replay(stream) == brute(stream), i


def workload():
    rng = random.Random(715619)
    stream = []
    vocab = ["見出し" + str(i) for i in range(32000)]
    def file_card():
        a, b, c = rng.choices(vocab, k=3)
        stream.append(("file", [a, b, c, a]))
    for _ in range(18000):
        file_card()
    depth = 18000
    for i in range(4800):
        if i % 7 == 0:
            n = rng.randrange(1, 9)
            stream.append(("withdraw", n))
            depth -= n
        file_card()
        depth += 1
        stream.append(("inspect", rng.randrange(depth//4, depth+1200)))
    return stream


def fingerprint(results):
    return hashlib.sha256("".join(f"{a},{b},{c}\n" for a,b,c in results).encode("ascii")).hexdigest()


def speed():
    events = workload()
    def timeout(signum, frame):
        raise TimeoutError("2 s replay limit")
    signal.signal(signal.SIGALRM, timeout)
    signal.setitimer(signal.ITIMER_REAL, 2)
    try:
        answers = replay(events)
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
    assert isinstance(answers, list) and len(answers) == 4800
    assert all(isinstance(row, tuple) and len(row) == 3 for row in answers)
    assert fingerprint(answers) == "45a5b55be05597ac0e75b211b2ff74de49e6035e983e4bd69b7ff2a2912f9c7e", "wide-window answers"


if __name__ == "__main__":
    failed = []
    for name, check in [("rank-boundaries", boundaries), ("edited-windows", short_edits),
                        ("wide-window-replay", speed)]:
        try:
            check()
        except Exception as error:
            print(f"FAIL {name}: {type(error).__name__} {str(error)[:90]}")
            failed.append(name)
    if failed:
        raise SystemExit("FAILED " + ", ".join(failed))
    print("ALL PASS")
