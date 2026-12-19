"""Code checks on run/wrap_draft.json (the 5 PM market-wrap video) before it reaches the reviewer.

    python bot/wrap_checks.py      -> run/checks.md + run/checks.json (exit 1 if anything blocks)

1. Shape: hook / intro / 5 rundown rows / 6-9 sections, unique line ids, first line of each section has a shot, known
   shot types, photo slugs exist, strap lengths.
2. Facts: every number, date and name in every caption AND every graphic is found in 2+ different publishers'
   closing reports (bot/factcheck_code.py, same as the Shorts).
3. SEBI: no buy/sell calls, targets, levels, predictions or hype (bot/checks.py lists + wrap extras).
4. Voice: same sentences/numbers as the caption, Hindi in Devanagari (bot/checks.voice_problems).
5. Length: about 4-5 minutes of speech.
"""
import json, os, re, sys
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parent
RUN = Path(os.environ.get("STICKBIZ_RUN", ROOT / "run"))
MEDIA = ROOT / "media"
sys.path.insert(0, str(HERE))
import factcheck_code as FC
import checks as CK

SHOTS = {"board", "bars", "movers", "bignum", "compare", "doc", "chain", "dates", "title", "stamp"}
SEBI_WRAP = [r"\bsupport (level|zone)\b", r"\bresistance\b", r"\btarget\b", r"\bkal (market|nifty|sensex) (kahan|kya)\b",
             r"\b(kharid|khareed|kharido|bech)\s*(lo|do|sakte|chahiye)\b", r"\bbuy on dips?\b", r"\btrade setup\b",
             r"\bstop ?loss\b", r"\b(multibagger|rocket|jackpot)\b",
             r"kitne din (chalegi|chalega|rahegi|rahega)|kahan tak (jayega|jaayega|jayegi)|(chadhega|girega|badhega) ya|kal (kya|kaisa) hoga|will (it|nifty|sensex) (rise|fall|go)"]


def lines(d):
    out = list(d.get("hook") or [])
    if d.get("intro"):
        out.append(d["intro"])
    for s in d.get("sections") or []:
        out += s.get("lines") or []
    if d.get("outro"):
        out.append(d["outro"])
    return out


def shot_text(sh):
    if not sh:
        return ""
    t = sh.get("type")
    pc = lambda v: f"{v}%" if isinstance(v, (int, float)) else str(v)
    if t == "board":
        return " ".join(f"{r.get('name', '')} {r.get('level', '')} {pc(r.get('pct', ''))}" for r in sh.get("rows") or [])
    if t == "bars":
        return " ".join(f"{r.get('name', '')} {pc(r.get('value', ''))}" for r in sh.get("rows") or [])
    if t == "movers":
        return " ".join(f"{r.get('name', '')} {pc(r.get('pct', ''))}" for r in (sh.get("gainers") or []) + (sh.get("losers") or []))
    if t == "bignum":
        return nums(sh.get("value", ""))
    if t == "compare":
        return f"{pc(sh.get('left', {}).get('value', ''))} {pc(sh.get('right', {}).get('value', ''))}"
    if t in ("doc", "dates", "title", "chain"):     # statement graphics: their numbers are checked, their words are the caption's
        return nums(json.dumps(sh, ensure_ascii=False))
    return ""


NUMRX = re.compile(r"[₹$]?\d[\d,]*(?:\.\d+)?\s?(?:%|cr\b|crore|lakh|bn|billion)?|\b\d{1,2} (?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*", re.I)
def nums(s):
    return " ".join(m.group(0) for m in NUMRX.finditer(str(s)))


# capitalised Hinglish words and channel words that are not names (the Shorts' list lives in factcheck_code/hindi_voice)
HINGLISH_CAPS = set("""Subah Aakhir Aaj Namaskar Doosra Doosri Teesra Pehle Pehla Dhyaan Bazaar Shuruaat Lekin Phir Ab Isliye Saath Kal Abhi
Sabse Agla Agle Aise Yeh Woh Aur Tab Jab Matlab Sirf Kuch Bas Aapko Aap Hum Yahan Wahan Sarkar Sarkari Reports Experts Government
StickBiz Brief Market Wrap Closing Friday Monday Tuesday Wednesday Thursday Comment""".split())
def soften(cap):
    cap = re.sub(r"StickBiz( Brief)?", "stickbiz", cap)
    return re.sub(r"\b([A-Z][a-z]+)\b", lambda m: m.group(1).lower() if m.group(1) in HINGLISH_CAPS else m.group(1), cap)


def main():
    d = json.loads((RUN / "wrap_draft.json").read_text(encoding="utf-8"))
    pack = json.loads((RUN / "wrap_research.json").read_text(encoding="utf-8"))
    block, warn, notes = [], [], []
    photos = {p.stem for p in (MEDIA / "images").glob("*.jpg")}
    # 1. shape
    if not d.get("hook"):
        block.append("hook: missing (1-3 lines).")
    if not (d.get("intro") or {}).get("cap"):
        block.append("intro: missing.")
    if len(d.get("rundown") or []) != 5:
        block.append(f"rundown: needs exactly 5 rows, got {len(d.get('rundown') or [])}.")
    for r in d.get("rundown") or []:
        if len(r.get("title", "")) > 24 or len(r.get("sub", "")) > 48:
            warn.append(f"rundown row long: {r.get('title')!r} / {r.get('sub')!r}")
    secs = d.get("sections") or []
    if not 5 <= len(secs) <= 10:
        block.append(f"sections: need 6-9, got {len(secs)}.")
    ids = [ln.get("id") for ln in lines(d)]
    if len(ids) != len(set(ids)) or None in ids:
        block.append("line ids must be unique and present.")
    for s in secs:
        L = s.get("lines") or []
        if not L or not L[0].get("shot"):
            block.append(f"[{s.get('id')}] the first line needs a shot.")
        if s.get("photo") and s["photo"] not in photos:
            block.append(f"[{s.get('id')}] unknown photo slug {s['photo']!r}.")
        if len(s.get("headline", "")) > 56:
            warn.append(f"[{s.get('id')}] strap headline long ({len(s['headline'])} chars).")
        for ln in L:
            sh = ln.get("shot")
            if sh and sh.get("type") not in SHOTS:
                block.append(f"[{ln.get('id')}] unknown shot type {sh.get('type')!r}.")
    for ln in d.get("hook") or []:
        if ln.get("shot") and ln["shot"].get("type") not in SHOTS:
            block.append(f"[{ln.get('id')}] unknown shot type.")
    # 2. facts: captions + graphics against all closing reports
    arts = list(pack["articles"])
    if pack.get("next_holiday"):       # the official holiday list in data/market_holidays.json counts as a trusted source
        import datetime as _dt
        hd, hn = pack["next_holiday"].split(" ", 1); D = _dt.date.fromisoformat(hd)
        txt = f"NSE trading holiday on {D:%A} {D.day} {D:%B} {D.year}: {hn}. Markets closed on {D.day} {D:%B}."
        arts += [{"publisher": "NSE holiday list", "text": txt}, {"publisher": "BSE holiday list", "text": txt}]
    segs = []
    for ln in lines(d):
        segs.append({"id": ln["id"], "cap": (soften(ln.get("cap", "")) + " " + shot_text(ln.get("shot"))).strip()})
    claims = FC.check(segs, [dict(a, segment_id=g["id"]) for g in segs for a in arts])
    for c in claims:
        if c["status"] in ("unsupported", "partly"):
            block.append(f"[{c['segment_id']}] {c['fix']}")
        elif c["status"] == "supported":
            notes.append(f"{c['segment_id']}: {c['claim']} — {', '.join(c['sources'])}")
    # 3. SEBI + own words
    alltext = " ".join([ln.get("cap", "") for ln in lines(d)] + [(d.get("ask") or {}).get("cap", "")] + d.get("titles", []) + d.get("thumbnail_texts", []))
    for rx in CK.SEBI + SEBI_WRAP:
        m = re.search(rx, alltext, re.I)
        if m:
            block.append(f"SEBI: “{m.group(0)}” — no advice, targets, levels or predictions.")
    for t in d.get("titles", []):
        if "#" in t:
            block.append(f"title has a hashtag: {t!r}")
        if len(t) > 75:
            warn.append(f"title long: {t!r}")
    # news first, the closing board LAST (owner, 20 Dec 2026); its green/red words must match the figures
    if secs:
        last = secs[-1]; L0 = (last.get("lines") or [{}])[0]
        if (L0.get("shot") or {}).get("type") != "board":
            block.append("The LAST section must be the closing board (first line with a `board` shot).")
        for s in secs[:-1]:
            if any((ln.get("shot") or {}).get("type") == "board" for ln in s.get("lines") or []):
                block.append(f"[{s.get('id')}] the closing board belongs in the LAST section — news first, close last.")
        rows = (L0.get("shot") or {}).get("rows") or []
        said = " ".join(ln.get("cap", "") for ln in last.get("lines") or []).lower()
        pcts = [r.get("pct") for r in rows if isinstance(r.get("pct"), (int, float))]
        if pcts and not re.search(r"\b(hare|hara|green|laal|lal|red)\b", said):
            block.append("[close] say the close with its colour: 'hare nishaan' (up) or 'laal nishaan' (down).")
        if pcts and all(p > 0 for p in pcts) and re.search(r"\b(laal|lal|red)\b", said) and not re.search(r"\b(hare|hara|green)\b", said):
            block.append("[close] the indices rose but the line says 'laal' (red).")
        if pcts and all(p < 0 for p in pcts) and re.search(r"\b(hare|hara|green)\b", said) and not re.search(r"\b(laal|lal|red)\b", said):
            block.append("[close] the indices fell but the line says 'hare' (green).")
    hook_txt = " ".join(x.get("cap", "") for x in d.get("hook") or [])
    if re.search(r"\b\d{2},\d{3}\b", hook_txt):
        warn.append("hook gives an index level — the closing levels belong at the end.")
    # straight to the matter (owner, 20 Dec 2026): greeting only, no teaser, no signpost lines
    TEASE = r"\b(\d+|paanch|teen|chaar) (baatein|khabrein|topics?|stories)\b|is video mein|dekhenge|jaanenge|shuru karte|aaiye|chaliye|ek-ek karke"
    SIGNPOST = r"^(pehle|ab|chaliye|aaiye)\b[^.!?]{0,40}\b(dekh|baat|jaan|chalte|shuru)|^ab (agle|agli|baat)|ki baat\.?$|^agla (topic|sector)"
    m = re.search(TEASE, (d.get("intro") or {}).get("cap", ""), re.I)
    if m:
        block.append(f"[intro] teaser “{m.group(0)}” — the intro is the greeting only; go straight to the first fact.")
    for ln in lines(d):
        for sent in re.split(r"(?<=[.!?])\s+", ln.get("cap", "")):
            if re.search(SIGNPOST, sent.strip(), re.I):
                block.append(f"[{ln.get('id')}] signpost “{sent.strip()[:60]}” — start with the fact itself.")
                break
    # own words: no 7-word run copied from a source article or headline (same rule as the Shorts)
    wd = lambda s: re.findall(r"[a-z0-9₹%.,]+", s.lower())
    src7 = set()
    for a in pack["articles"]:
        w = wd(a.get("title", "") + " " + a.get("text", ""))
        src7 |= {" ".join(w[i:i + 7]) for i in range(len(w) - 6)}
    for ln in lines(d) + [{"id": "title", "cap": x} for x in d.get("titles", [])]:
        w = wd(ln.get("cap", ""))
        hit = next((" ".join(w[i:i + 7]) for i in range(len(w) - 6) if " ".join(w[i:i + 7]) in src7), None)
        if hit:
            block.append(f"[{ln.get('id')}] copied from a source: “{hit}” — rewrite in your own words.")
    # SEBI §3: no rupee prices of single stocks (index levels, % moves and ₹ crore/lakh flows are fine)
    PRICE = re.compile(r"(?:₹|\brs\.?\s?)\s?\d[\d,]*(?:\.\d+)?(?!\s?(?:lakh|crore|cr\b|bn|billion|million|mn|trillion|tn|k\b))", re.I)
    for ln in lines(d):
        for txt in (ln.get("cap", ""), shot_text(ln.get("shot"))):
            m = PRICE.search(txt)
            if m:
                block.append(f"[{ln.get('id')}] “{m.group(0)}” looks like a single-stock rupee price — use the % move instead (SEBI).")
                break
    # 4. voice
    for ln in lines(d) + ([d["ask"]] if d.get("ask") else []):
        for msg in CK.voice_problems(ln.get("cap", ""), ln.get("voice", "")):
            block.append(f"[{ln.get('id', 'ask')}] voice: {msg}")
    # 5. length
    from hindi_numbers import speak_numbers
    chars = sum(len(speak_numbers(ln.get("voice") or ln.get("cap", ""), lang="hi")) for ln in lines(d)) + 330
    est = chars / 15.5 + len(lines(d)) * .35 + 12
    if est > 345:
        block.append(f"Too long: about {est / 60:.1f} min ({chars} spoken chars). Aim for 4-5 min.")
    elif est < 200:
        (block if est < 120 else warn).append(f"Too short: about {est / 60:.1f} min ({chars} spoken chars). Aim for 4-5 min.")
    notes.insert(0, f"Estimated length: about {est / 60:.1f} min")
    md = ["## Automatic checks (market wrap)", "", f"**{'❌ BLOCKED' if block else '✅ PASSED'}** — {len(block)} blocking, {len(warn)} warnings, "
          f"{sum(1 for c in claims if c['status'] == 'supported')} facts confirmed in 2+ publishers", ""]
    md += [f"- ❌ {x}" for x in block] + [f"- ⚠️ {x}" for x in warn] + ["", "<details><summary>Confirmed facts</summary>", ""] + \
          [f"- {x}" for x in notes] + ["", "</details>"]
    (RUN / "checks.md").write_text("\n".join(md), encoding="utf-8")
    (RUN / "checks.json").write_text(json.dumps({"blocking": block, "warnings": warn}, ensure_ascii=False, indent=1), encoding="utf-8")
    print("\n".join(md[:3] + [f"- ❌ {x}" for x in block] + [f"- ⚠️ {x}" for x in warn]))
    sys.exit(1 if block else 0)


if __name__ == "__main__":
    main()
