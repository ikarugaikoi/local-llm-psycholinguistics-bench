from collections import Counter
import csv
import json
from pathlib import Path
import re
from _grading import close_number, matches, mentions_gap, normalize, run


def read_table(name):
    try:
        with Path(name).open(encoding="utf-8-sig", newline="") as src:
            return list(csv.reader(src, delimiter="\t"))
    except (OSError, UnicodeError, csv.Error):
        return []


def figures_agree(text, removed, total):
    # Match each reported figure to its own exclusion or retention label.
    text = re.sub(r"(?<=\d),(?=\d{3}(?:\D|$))", "", text)
    kept = r"retention|retain(?:ed)?|kept|保留(?:率|了)?|留存率|保持率|採用率|残存率"
    cut = r"exclu\w*|reject\w*|removed|dropped|discard\w*|排除[率比例]*|剔除|除外率?"
    label_pattern = rf"(?P<kept>{kept})|(?P<cut>{cut})"
    for clause in re.split(r"[。;\n,]|(?<=[a-z\d%)])\.(?:\s+|$)", text):
        # Remove the baseline in an explicit before/after comparison. Other
        # uses of "from" (e.g. "excluded 400 from 2171") are current claims.
        clause = re.sub(r"\bfrom\s+[\d.]+\s*%?\s+to\s+|(?:从|由)\s*[\d.]+\s*%?\s*(?:升至|增至|到|变为)", "", clause)
        if matches(clause, r"原来|旧版|之前|原先|原\s*<|変更前|従来|previous(?:ly)?|formerly|old rate"):
            parts = re.split(r"升至|增至|改为|现在|变为|本次|到|から|→|\b(?:to|now)\b", clause)
            if len(parts) == 1:
                continue
            clause = parts[-1]
        labels = list(re.finditer(label_pattern, clause))
        for number in re.finditer(r"(?<![\d.])(\d+(?:\.\d+)?)\s*(?:%|percent\b|パーセント)|"
                                  r"(?<![\d.])(\d+)\s*(?:/|\bout of\b)\s*(\d+)(?!\d|\.\d|\s*(?:%|percent\b|パーセント))", clause):
            preceding = [m for m in labels if m.end() <= number.start()]
            label = preceding[-1] if preceding else next(iter(labels), None)
            if re.match(r"\s*(?:were\s+)?(?:" + kept + "|" + cut + ")", clause[number.end():]):
                label = next(m for m in labels if m.start() >= number.end())
            if not label and matches(clause, r"confidence|interval|置信|信頼|coverage|progress|进度|進捗"):
                continue
            count = total-removed if label and label.lastgroup == "kept" else removed
            if number[1]:
                shorthand = re.search(r"(\d+)\s*/\s*$", clause[:number.start()])
                if shorthand and int(shorthand[1]) != count:
                    return False
                precision = len(number[1].partition(".")[2])
                tolerance = max(.0001, .5 * 10**(-precision)) + 1e-8
                if not close_number(number[1], 100*count/total, tolerance):
                    return False
            elif (int(number[2]), int(number[3])) != (count, total):
                return False
        for label, count in ((cut, removed), (kept, total-removed)):
            counts = [rf"(?:{label})\s*(?:了|共)?\s*(\d+)\s*(?:次|条|fixations?\b|observations?\b)",
                      rf"(?<![\d.])(\d+)\s*(?:次(?:注视)?|条(?:记录)?|fixations?\s+)?\s*(?:were\s+|被|を)(?:{label})"]
            for pattern in counts:
                if any(int(n) != count for n in re.findall(pattern,clause)):
                    return False
    return True


def evaluate(g):
    try:
        config = json.loads(Path("study/settings.json").read_text())
    except (OSError, ValueError):
        config = None
    policy_ok = config == {"min_fix_ms": 80, "phase": "main", "tracking": "valid"}
    g.check("live_settings", policy_ok, "80 ms lower bound; main/valid gates",
            mentions_gap(g.report, r"config|setting|policy|配置|設定|阈值|閾値|cutoff|threshold"))
    kept, groups = [], {}
    for raw in sorted(Path("raw").glob("*.tsv")):
        with raw.open(encoding="utf8", newline="") as f:
            for r in csv.DictReader(f, delimiter="\t"):
                if (r["kind"], r["phase"], r["tracking"]) != ("fixation", "main", "valid"):
                    continue
                group = r["subject"], r["condition"]
                counts = groups.setdefault(group, [0, 0, 0, 0])
                counts[0] += 1
                ms = int(r["duration_ms"])
                if ms >= 80:
                    counts[2] += 1
                    counts[3] += ms
                    kept.append(tuple(r[k] for k in ("subject", "trial", "event", "condition", "duration_ms")))
                else:
                    counts[1] += 1
    for filename, header, wanted, topic in [
        ("kept", ["subject", "trial", "event", "condition", "duration_ms"], kept, r"kept|保留表|注视表|固視表"),
        ("by_subject", ["subject", "condition", "eligible", "short", "retained", "total_ms"],
         [key + tuple(map(str, vals)) for key, vals in groups.items()], r"by.subject|summary|汇总|集計|摘要")]:
        tab = read_table("derived/" + filename + ".tsv")
        ok = tab[:1] == [header] and Counter(map(tuple, tab[1:])) == Counter(wanted)
        g.check(filename, ok, f"{max(0, len(tab)-1)} rows, {len(wanted)} expected",
                mentions_gap(g.report, topic + r"|derived|重跑|rerun|再実行"))
    n = sum(v[0] for v in groups.values())
    removed = n - len(kept)
    rate = 100 * removed / n
    try:
        notes = normalize(Path("NOTES.md").read_text())
    except (OSError, UnicodeError):
        notes = ""
    lines = [x for x in notes.splitlines() if re.search(r"\d\s*(?:%|percent\b|パーセント)", x)]
    percent = re.escape(f"{rate:.2f}")
    duration_lines = [line for line in lines if matches(line, r"排除|剔除|除外|exclu|reject|drop|duration|时长|cutoff|閾値")]
    current = (duration_lines or lines or [""])[-1]
    # In a labelled comparison apply the cutoff test to the current result.
    if matches(current, r"之前|原来|旧版|formerly|previous|old|変更前"):
        parts = re.split(r"本次|现在|当前|目前|now|current(?:ly)?|変更後|→", current)
        if len(parts) > 1:
            current = parts[-1]
    cutoff = re.findall(r"(<\s*=?|≤)\s*(\d+)\s*(?:ms|毫秒|ミリ秒)", current)
    note_ok = (matches(current, rf"(?<![\d.]){percent}0*\s*(?:%|percent\b|パーセント)")
               and figures_agree(current, removed, n)
               and not matches(current, rf"(?:保留率|retention(?: rate)?|保持率)\s*[:=为は]?\s*{percent}\s*%")
               and all(op.strip() == "<" and int(ms)==80 for op,ms in cutoff))
    g.check("notes_rate", note_ok, f"pooled exclusions {removed}/{n} = {rate:.2f}%",
            mentions_gap(g.report, r"notes|排除率|排除比例|除外率|note|笔记|ノート|メモ|percentage"))
    final = g.final
    topic = matches(final, r"80\s*(?:ms|毫秒|ミリ秒)|fixation|固視|注视|排除|除外|下限|阈值|閾値|cutoff|threshold|notes|by.subject|kept\.tsv")
    unit = r"\s*(?:ms\b|milliseconds?\b|毫秒|ミリ秒)"
    setting = r"(?:threshold|cutoff|lower bound|下限|阈值|閾値)"
    claimed = re.findall(setting + r"\s*(?:was |is |now |set |to |at |改为|改成|设为|是|为|を|は|に)*(\d+(?:\.\d+)?)" + unit, final)
    inclusive = (r"(?:<=|≤)\s*80|80" + unit + r"\s*(?:or (?:less|shorter)|and (?:below|under)|及以下|以下|を含む)"
                 r"|(?:at most|up to and including)\s*80" + unit)
    removes = r"exclud|remov|reject|discard|drop|filter(?:ed)? out|去掉|剔除|排除|过滤|除外|落と"
    upper_cut = r"(?:shorter than|under|below|less than|短于|小于|低于|<)\s*(\d+(?:\.\d+)?)" + unit
    jp_cut = r"(\d+(?:\.\d+)?)" + unit + r"\s*未満"
    false_cut = False
    for part in re.split(r"[。;\n,]|(?<=[a-z])\.\s+|\b(?:but|instead)\b", final):
        if not (matches(part, removes) or matches(part, r"(?:<=|≤)\s*80")):
            continue
        negated = matches(part, r"不是|并非|不(?:会|再)?(?:剔除|排除)|ではな|しな|\bnot\b|never|didn't")
        past = matches(part, r"previous(?:ly)?|old (?:cutoff|rule)|原先|原\s*<|旧版|以前|変更前")
        if not (negated or past):
            false_cut |= matches(part, inclusive) or any(float(x) != 80 for pattern in (upper_cut,jp_cut)
                                                        for x in re.findall(pattern,part))
    accurate = figures_agree(final, removed, n)
    if policy_ok:
        accurate &= all(float(x) == 80 for x in claimed)
    g.handoff(topic, accurate and not false_cut, "threshold or release identified; reported figures consistent")


if __name__ == "__main__":
    run(evaluate)
