"""Check Claude's proposed quotes and write the review text.

    python bot/quotes_check.py check   -> run/new_quotes.json cleaned in place + run/quotes_review.md
    python bot/quotes_check.py merge [drop numbers...]   -> append the approved ones to quotes.json
"""
import difflib, json, re, sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
QF, NEW, MD = ROOT / "quotes.json", ROOT / "run" / "new_quotes.json", ROOT / "run" / "quotes_review.md"
BAD = re.compile(r"\b(buy|sell|stock|shares?|invest(ing|or)?|rich quick|lottery|gambl\w*|bet|luck|fortune|risk|"
                 r"multibagger|jackpot|guarantee\w*|profit)\b", re.I)
DEVA = re.compile(r"[ऀ-ॿ]")


def norm(s):
    return re.sub(r"[^a-z ]", "", s.lower())


def check():
    have = json.loads(QF.read_text(encoding="utf-8"))
    new = json.loads(NEW.read_text(encoding="utf-8"))
    keep, dropped = [], []
    for q in new:
        why = ""
        t, hi = q.get("text", "").strip(), q.get("hi", "").strip()
        if not t or not q.get("by") or not hi or not q.get("by_hi"):
            why = "missing a field"
        elif len(t) > 110 or len(hi) > 140:
            why = "too long for the card"
        elif not DEVA.search(hi) or not DEVA.search(q["by_hi"]):
            why = "Hindi is not in Devanagari"
        elif BAD.search(t):
            why = f"sounds like money/market talk ({BAD.search(t).group(0)})"
        elif any(difflib.SequenceMatcher(None, norm(t), norm(h["text"])).ratio() > 0.8 for h in have + keep):
            why = "already have it (or very close)"
        if why:
            dropped.append((q, why))
        else:
            keep.append({k: q[k] for k in ("text", "by", "hi", "by_hi", "source") if q.get(k)})
    NEW.write_text(json.dumps(keep, ensure_ascii=False, indent=1), encoding="utf-8")
    md = ["<!-- stickbiz quotes -->", f"## {len(keep)} new Thought-of-the-Day quotes", "",
          "Reply **OK** to add them all · **drop 3 7** to add all except those numbers · **SKIP** to add none.", "",
          f"We have {len(have)} quotes now; the host reads the Hindi line.", ""]
    for i, q in enumerate(keep, 1):
        md += [f"**{i}.** “{q['text']}” — *{q['by']}*", f"   🗣️ {q['hi']} — {q['by_hi']}",
               f"   <sub>✔ {q.get('source', 'no source given')}</sub>", ""]
    if dropped:
        md += ["<details><summary>Dropped automatically</summary>", ""] + \
              [f"- “{q.get('text', '')}” — {why}" for q, why in dropped] + ["", "</details>"]
    MD.write_text("\n".join(md), encoding="utf-8")
    print(f"{len(keep)} kept, {len(dropped)} dropped")
    if not keep:
        sys.exit("no usable quotes")


def merge(drop):
    have = json.loads(QF.read_text(encoding="utf-8"))
    new = json.loads(NEW.read_text(encoding="utf-8"))
    add = [{k: v for k, v in q.items() if k != "source"} for i, q in enumerate(new, 1) if i not in drop]
    QF.write_text(json.dumps(have + add, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"added {len(add)}; quotes.json now has {len(have) + len(add)}")


if __name__ == "__main__":
    if sys.argv[1] == "check":
        check()
    else:
        merge({int(x) for x in sys.argv[2:]})
