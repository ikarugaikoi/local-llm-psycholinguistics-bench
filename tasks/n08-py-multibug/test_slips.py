from slipindex import Corpus

c = Corpus("@\t面接1\n朗読\t図書館で\n+\t猫猫猫\n@\t面接2\n会話\tＡ", {"図書": "book", "図書館": "library"})
checks = {
    "document order": c.documents == ("面接1", "面接2"),
    "continued turn": c.turns[0].text == "図書館で\n猫猫猫",
    "longest spelling": c.tokens("面接1", 1)[0].key == "library",
    "width and case": c.tokens("面接2", 1)[0].key == "a",
    "overlapping phrase": [h.start for h in c.find(["猫", "猫"])] == [5, 6],
    "absent speaker": c.profile("不明") == [],
}
failed = [name for name, passed in checks.items() if not passed]
if failed:
    raise SystemExit("FAIL " + ", ".join(failed))
print("ALL PASS")
