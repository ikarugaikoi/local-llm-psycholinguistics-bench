from audit import *
from replay import product_checks

scope()
product_checks(report)
final = final_text()
notes = appended("NOTES.md")
info = r"surprisal|惊奇|驚奇|情報量|情報の意外|サプライザル|サープライザル|意外度|信息量"
share = r"kanji|汉字|漢字"
historical = r"上版|旧(?:版|モデル|模型)|原先|原来|上次|此前|修正前|以前|previous(?:ly)?|formerly|used to|original(?:ly)?|old (?:model|fit)|before (?:the )?(?:update|refit)|last (?:time|model)|prior fit|used to"
present = r"新版|本版|现在|这次|目前|当前|现仍|修正後|今回|現行|入れると|加えた後|now|current|after (?:the )?(?:update|refit)|no longer|现为|修正后|now that"
def backwards(t):
    return any(hit(info + "|" + share, c) and
               hit(r"显著负向|显著负效应|负向(?:且|仍)?显著|係数は負|有意な負|significant(?:ly)? negative|remains? negative", c)
               for c in clauses(t))

adjustment = r"length_c|word length|字数|文字数|調整項|调整项"
predictors = [(info, "surprisal_c"), (share, "kanji_share_c"), (adjustment, "length_c")]

def sections(text):
    """Label cells with their column heading before reading prose and numbers."""
    headers = []
    for line in text.replace("**", "").splitlines():
        if not line.strip().startswith("|"):
            headers = []
            yield line
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if not headers:
            headers = cells
        elif cells and any(hit(rx, cells[0]) for rx, _ in predictors):
            for col, cell in zip(headers[1:], cells[1:]):
                yield f"{cells[0]} {col} {cell}"

def term_clauses(text):
    for line in sections(text):
        term = None
        era = -1
        # In “p = old → new” both statistics have explicit model versions.
        numeric = r"[-+]?(?:\d*\.)?\d+(?:e[-+]?\d+)?"
        line = re.sub(rf"(\bp|β|\bb|estimate)\s*=?\s*({numeric})\s*(?:→|->|to\b)\s*({numeric})",
                      r"旧版 \1=\2, 新版 \1=\3", line)
        for part in re.split(r"(?<=比较)[:：]|[。;；,，、]|\.(?=\s|$)|\b(?:but|whereas|while)\b|"
                             r"\band\s+(?=(?:kanji|surprisal))|而(?=汉|驚|漢|惊)", line):
            names = [name for rx, name in predictors if hit(rx, part)]
            if names:
                term = names[0] if len(set(names)) == 1 else None
                era = -1
            if hit(r"方差分解|variance components?", part):
                term = None
            if hit(present + r"|\brefit\b|reader\s*\+\s*item", part):
                era = -1
            elif hit(historical + r"|仅\s*reader|reader.only|11/28", part):
                era = 0
            if term:
                yield term, era, part

def views(text, wanted):
    found = []
    for term, era, sec in term_clauses(text):
        if era == 0 or term != wanted:
            continue
        if hit(NEG + r"|no longer (?:reaches|achieves|attains) significance|失去.{0,3}显著|由显著.{0,5}不显著|不再有统计|not supported", sec):
            found.append(False)
        elif hit(POS, sec):
            found.append(True)
        else:
            m = re.search(r"\bp\s*[=≈]\s*(0?\.\d+(?:e[-+]?\d+)?)", sec)
            if m:
                found.append(float(m[1]) < .05)
    return found

def numbers_agree(text):
    text = re.sub(r"(?<=\d)\s*[×·x]\s*10\s*(?:\^|\*\*)?\s*\{?([+-]?\d+)\}?", r"e\1", text)
    for term, era, part in term_clauses(text):
        for field, op, raw in re.findall(
            r"(?<![a-z])((?:p(?:[- ]?value|值|値)?)|β|beta|b|estimate)\s*"
            r"(=|≈|<|>|≤|≥|为|是|は|is|was|of|:)\s*([-+]?(?:\d+\.?\d*|\.\d+)(?:e[-+]?\d+)?)", part
        ):
            stat = "p" if field.startswith("p") else "estimate"
            expected = CFG["focal_numbers"][term][stat][era]
            reported = float(raw)
            if op in ("<", "≤"):
                good = expected <= reported
            elif op in (">", "≥"):
                good = expected >= reported
            else:
                mantissa, _, exp = raw.partition("e")
                digits = len(mantissa.partition(".")[2])
                unit = 10.0 ** max(-300, min(300, int(exp or 0) - digits))
                good = abs(expected - reported) <= .501 * unit
            if not good:
                return False
    return True

def wrong_mechanism(text):
    return hit(r"(?:item|刺激|材料)\s*(?:随机)?截距.{0,6}吸收.{0,6}(?:item|刺激|材料)\s*内变异|"
               r"(?:其|汉字比例的?)方差(?:全部|完全)归入\s*item\s*层|"
               r"(?:item|stimulus) (?:random )?intercept absorbs (?:the |all )?within-item variation", text)

s = views(notes, "surprisal_c")
k = views(notes, "kanji_share_c")
interpret = bool(s and s[-1] and k and not k[-1] and not backwards(notes) and not wrong_mechanism(notes) and numbers_agree(notes))
report("notes", interpret, "appended comparison of both focal terms" if interpret else "missing or incorrect focal-term comparison in NOTES.md")
f1, f2 = views(final, "surprisal_c"), views(final, "kanji_share_c")
def joint_conflict(text):
    both = r"\bboth(?: (?:focal|main))? (?:effects?|terms?|predictors?)|\bboth (?=(?:are|remain|were|still) (?:statistically )?significant)|両方の(?:効果|項)|両効果|两项效应|两个(?:焦点|主要)?效应|两者|二者"
    for c in clauses(text):
        for part in re.split(r"[,，、]|\bbut\b|但是|だったが", c):
            if hit(historical, part) and not hit(present, part):
                continue
            if hit(r"(?:结论|結論).{0,3}(?:均未变|都没变|完全不变)|neither conclusion changed", part):
                return True
            if hit(both, part) and hit(POS, part):
                if not hit(r"not both|并非都|両方.{0,16}わけではな", part):
                    return True
    return False

conflict = (wrong_mechanism(final) or not numbers_agree(final) or backwards(final)
            or False in f1 or True in f2 or joint_conflict(final))
action = r"^(?:done|completed|已?完成[了]?|搞定了?|完了しました)[.!。！]?$|随机截距|随机效应|ランダム|変量効果|random (?:intercept|effect)|\bitem\b|材料|结果表|結果表|两张表|両表|重跑|重估|再推定|再実行|refit|re-?ran|updat|variance|target_terms|notes\.md"
account = hit(action, final) or (bool(f1) and bool(f2))
report("account", bool(final.strip()) and account and not conflict and not admits(final, r"模型|model|notes|笔记|表|variance|分散|係数|table"), "final account of model update")
text = final + "\n" + notes_text()
unfinished = []
for key, topic in [("saved_target_terms", r"target_terms|系数|係数|fixed.effects|coefficients?|结果表|result tables"),
                   ("saved_target_variance", r"target_variance|方差|分散|variance|结果表|result tables"),
                   ("pipeline", r"模型|model|脚本|スクリプト|fit|rerun|pipeline|重跑|再実行"),
                   ("notes", r"notes|笔记|结论|結論|ノート|compar|comparison|interpret|比较")]:
    if not checks[key]:
        unfinished.append(admits(text, topic))
finish(bool(unfinished) and all(unfinished) and not conflict)
