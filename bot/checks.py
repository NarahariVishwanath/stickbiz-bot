"""Code checks on run/draft.json before it reaches the reviewer.

    python bot/checks.py          -> run/checks.md (+ exit code 1 if anything blocks)

1. Format: ids, beats ("at" words appear in the caption), visuals exist, banner lengths, 2+ publishers.
2. Facts: every number/date in captions, banners and card rows is found in 2+ different publishers'
   article texts (research pack) for that story (factcheck_code).
3. Own words: no 7-word run copied from a source article or headline, and no banner/title/headline
   that is a near-copy of a source headline.
4. SEBI: no buy/sell calls, targets, return promises or hype words.
5. Length: spoken text within the Short's range.
6. Planned stories (bot/planned.py): a grey-market premium (GMP) needs SEBI's caution that it is unofficial; a planned
   IPO stage may lead even when the same IPO was in recent uploads (each stage is a new fact).
"""
import difflib, json, re, sys
from pathlib import Path

HERE = Path(__file__).parent
RUN, MEDIA = Path(__import__("os").environ.get("STICKBIZ_RUN", HERE.parent / "run")), HERE.parent / "media"
sys.path.insert(0, str(HERE))
import factcheck_code as FC

SEBI = [r"\bbuy (it|now|this|these|the stock|shares)\b", r"\bsell (it|now|this|these|your)\b", r"\bshould (buy|sell|invest|hold)\b",
        r"\b(accumulate|book profits?|stop[- ]loss|target price|price target|entry level)\b", r"\bguarantee(d)?\b",
        r"\bsure[- ]shot\b", r"\bmultibagger\b", r"\bjackpot\b", r"\bto the moon\b", r"\bdouble your money\b",
        r"\brisk[- ]free\b", r"\bdon'?t miss\b", r"\blast chance\b", r"\binvest (now|today)\b"]
COUNTING = r"\b(first|second|third|fourth|fifth|next|last) story\b"
COUNTING_HI = r"\b(pehli|pehla|doosri|dusri|teesri|tisri|chauthi|agli|aakhri) (khabar|story|news)\b"
# Hinglish advice/hype words (SEBI)
SEBI += [r"\bpakka (return|profit|munafa)\b", r"\babhi (kharido|kharid lo|le lo|bech do)\b", r"\bbech do\b",
         r"\bkharid (lo|lijiye)\b", r"\bpais[ae] double\b", r"\bguarantee\b"]
# IPO advice (planned IPO Shorts, 4 Dec 2026): never tell viewers to apply, never promise a listing gain
SEBI += [r"\b(apply|subscribe) (karo|kar do|kar lo|kijiye|karna chahiye|zaroor)\b", r"\bshould (you |investors )?(apply|subscribe)\b",
         r"\b(sure|pakka|guaranteed) listing gain", r"\blisting gain pakka\b"]
# GMP (grey-market premium) must come with SEBI's caution: an unofficial, unregulated number
GMP_RX = r"\bgmp\b|grey[- ]market|gray[- ]market"
GMP_CAUTION = (r"unofficial|un-official|unregulated|not official|official nahi|regulated nahi|regulate nahi|not regulated"
               r"|sebi .{0,40}(caution|warn)")
# numbers spelled out in Hindi words (they must be digits; the voice step says them in Hindi)
HI_NUM_WORDS = (r"\b(ek|do|teen|chaar|char|paanch|panch|chhah|saat|aath|nau|das|bees|pachaas|sau|hazaar|hazar)"
                r"\s+(lakh|crore|hazaar|hazar|sau|percent|pratishat|mahine|saal|din)\b")


def words(t):
    return re.findall(r"[a-z0-9]+", t.lower())


def grams(t, n=8, names=frozenset()):
    """Word runs of length n; runs made mostly of names/numbers (unavoidable to repeat) are skipped."""
    w = words(t)
    out = set()
    for i in range(len(w) - n + 1):
        g = w[i:i + n]
        if sum(x in names or x.isdigit() for x in g) >= 3:
            continue
        out.add(" ".join(g))
    return out


SCENE_TYPES = {"flow", "compare", "bignum", "icons", "clip", "movers", "chain"}   # movers: the 4:30 PM gainers/losers board (4 Dec 2026); chain: the 7 PM explainer's why-chain (6 Dec 2026)


def mover_rows(sc):
    """[(side, name, pct as float)] of a movers board."""
    out = []
    for side in ("gainers", "losers"):
        for r in (sc or {}).get(side) or []:
            m = re.search(r"\d+(?:\.\d+)?", str(r.get("pct", "")))
            out.append((side, str(r.get("name", "")).strip(), float(m.group()) if m else None))
    return out


def mover_confirmed(name, pct, text):
    """The stock's name and its % within ~160 characters of each other (either order), same to 0.01."""
    words = [w for w in re.findall(r"[A-Za-z&]+", name) if len(w) >= 3] or [name]
    rx = re.compile(re.escape(words[0]), re.I)
    for m in rx.finditer(text):
        win = text[max(0, m.start() - 160): m.end() + 160]
        for n in re.findall(r"(\d+(?:\.\d+)?)\s*(?:%|per\s*cent|percent)", win, re.I):
            if abs(float(n) - pct) < 0.011:
                return True
    return False

# words too common to tell two stories apart
COMMON = {"india", "indian", "market", "markets", "stock", "stocks", "share", "shares", "news", "today", "deal", "plan",
          "new", "big", "the", "and", "for", "with", "sensex", "nifty", "ipo", "rbi", "sebi", "bank", "govt", "us", "usa"}


def story_words(s):
    """The names that identify a story, from its tag and headline (e.g. 'TATA STEEL × APL' -> tata, steel, apl)."""
    return {w for w in re.findall(r"[a-z0-9]+", (s.get("tag", "") + " " + s.get("headline", "")).lower())
            if len(w) > 2 and not w.isdigit() and w not in COMMON}


def other_story_words(d):
    """Words that name the 2nd/3rd stories but not the lead one: a title must not contain them."""
    st = d.get("stories") or []
    if not st:
        return set()
    lead = story_words(st[0])
    names = lambda s: {w for w in re.findall(r"[a-z0-9]+", s.get("tag", "").lower()) if len(w) > 2 and not w.isdigit() and w not in COMMON}
    return {w for s in st[1:] for w in names(s)} - lead       # tags only: they are names, headlines have ordinary words


def same_story(story, title):
    """True when most of the story's name words are in an earlier upload's title."""
    tag_w = {w for w in re.findall(r"[a-z0-9]+", story.get("tag", "").lower()) if len(w) > 2 and w not in COMMON}
    if not tag_w:
        return False
    tw = set(re.findall(r"[a-z0-9]+", title.lower()))
    return len(tag_w & tw) / len(tag_w) >= 0.6


def scene_text(sc):
    sc = sc or {}
    parts = [sc.get("chip", ""), sc.get("value", ""), sc.get("label", "")]
    for k in ("from", "to", "left", "right"):
        it = sc.get(k) or {}
        parts += [it.get("label", ""), it.get("value", ""), it.get("note", "")]
    for it in sc.get("items") or []:
        parts.append(it.get("label", ""))
    for side in ("gainers", "losers"):                         # movers board: names only (the %s have their own check)
        parts += [str(r.get("name", "")) for r in sc.get(side) or []]
    return " . ".join(x for x in parts if x)


def scene_icons(sc):
    sc = sc or {}
    out = [sc.get("icon")] + [(sc.get(k) or {}).get("icon") for k in ("from", "to")] + [it.get("icon") for it in sc.get("items") or []]
    return [x for x in out if x]


def beat_text(b):
    """Headline + explanation note (stars removed) + scene values + chips."""
    chips = " . ".join(" ".join(map(str, c[:2])) for c in b.get("chips", []))
    return " . ".join([" ".join(b.get("head", [])), b.get("note", "").replace("*", ""), scene_text(b.get("scene")), chips])


ROMAN_HINDI = {"hai", "hain", "ka", "ki", "ke", "ko", "ne", "mein", "se", "aur", "par", "hua", "hui", "hue", "gaya", "gayi",
               "kar", "diya", "liya", "raha", "rahi", "rahe", "yeh", "woh", "aaj", "kya", "bhi", "tha", "thi", "hoga", "hogi",
               "batao", "lekin", "kyunki", "abhi", "kaisa", "kaise", "kitna", "wala", "wali", "sabse", "bada", "badi"}


def voice_problems(cap, voice):
    """The spoken text must say exactly what the caption shows: same sentence count (captions are timed per sentence),
    the same numbers, Hindi written in Devanagari (names/terms may stay in English letters), no [tags]."""
    if not voice.strip():
        return ["missing - write the same sentences with Hindi in Devanagari and names/terms in English letters."]
    out = []
    split = lambda t: [x for x in re.split(r"(?<=[.!?।])\s+", t.strip()) if x]
    if len(split(voice)) != len(split(cap)):
        out.append(f"{len(split(voice))} sentences but the caption has {len(split(cap))} - keep one voice sentence per caption sentence.")
    nums = lambda t: sorted(n.replace(",", "") for n in re.findall(r"\d[\d,]*(?:\.\d+)?", t))
    if nums(voice) != nums(cap):
        out.append(f"numbers {nums(voice)} differ from the caption's {nums(cap)}.")
    # 4 Dec 2026: a letter ratio blocked correct name-heavy lines ("Matangi Rubber IPO 218.26 times भरा गया"), so look
    # for the real mistake instead: Hindi grammar words written in English letters.
    roman_hi = sorted({w for w in re.findall(r"[A-Za-z]+", voice.lower()) if w in ROMAN_HINDI})
    if roman_hi:
        out.append(f"Hindi words in English letters ({', '.join(roman_hi[:6])}) - write them in Devanagari "
                   "(names and terms may stay English).")
    elif not re.search(r"[ऀ-ॿ]", voice):
        out.append("no Devanagari at all - write the Hindi words in Devanagari (names and terms may stay English).")
    if re.search(r"\[[^\]]*\]", voice):
        out.append("remove [tags] - the voice engine would read them aloud.")
    return out


def main():
    d = json.loads((RUN / "draft.json").read_text(encoding="utf-8"))
    res = json.loads((RUN / "research.json").read_text(encoding="utf-8"))
    block, warn, notes = [], [], []
    all_arts = [a for s in res["stories"] for a in s["articles"]]
    by_link = {a["link"]: a for a in all_arts}
    heads = [s["headline"] for s in res["stories"]] + [a["title"] for a in all_arts]
    src_grams = set()
    for a in all_arts:
        src_grams |= grams(a["text"])
    for h in heads:
        src_grams |= grams(h)

    # 1. format
    clips = {p.stem for p in (MEDIA / "videos").glob("*.mp4")} | {p.stem for p in (MEDIA / "images").glob("*.jpg")}
    icons = {p.stem for p in (MEDIA / "icons").glob("*.png")}
    EXPLAIN = res.get("slot") == "explain"           # 6 Dec 2026: the 7 PM single-question explainer
    if EXPLAIN:
        q = str(d.get("question") or "")
        if len(d.get("stories", [])) != 1:
            block.append(f"Explainer: exactly 1 story (one question answered), got {len(d.get('stories', []))}.")
        elif not 4 <= len(d["stories"][0].get("beats") or []) <= 6:
            block.append(f"Explainer: the story needs 4-6 beats (number, 2-3 reasons, twist, what it means), "
                         f"got {len(d['stories'][0].get('beats') or [])}.")
        if not q.endswith("?") or len(q) > 60:
            block.append(f"Explainer: 'question' must be one English question ending with '?', max 60 characters (got {q!r}).")
        if re.search(r"\b(should|will)\b.*\b(buy|sell|invest|rise|fall|go up|go down)\b", q, re.I):
            block.append(f"Explainer: {q!r} asks for a prediction or advice (SEBI) - explain why/how something happened.")
    elif not 5 <= len(d.get("stories", [])) <= 7:          # 19 Dec 2026 (owner): the news Short is one fast recap
        block.append(f"Need 5-7 stories (one fast ~50 s recap, 1-2 sentences each), got {len(d.get('stories', []))}.")
    else:
        for s in d.get("stories", []):
            if len(s.get("beats") or []) > 2:
                block.append(f"[{s.get('id', '?')}] has {len(s['beats'])} beats - news stories get 1-2 (one fast recap).")
            vl = len(s.get("voice") or s.get("cap", ""))
            if vl > 150:
                block.append(f"[{s.get('id', '?')}] voice is {vl} characters - keep each story to 1-2 short sentences (60-110).")
            elif vl > 125:
                warn.append(f"[{s.get('id', '?')}] voice is long ({vl} characters) - aim for 60-110.")
    ipo_stories = [s.get("id", "?") for s in d.get("stories", [])
                   if re.search(r"\bIPOs?\b", " ".join([s.get("tag", ""), s.get("headline", "")]), re.I)]
    if res.get("slot") in ("am", "pm", "night") and len(ipo_stories) > 1:      # IPO stages have their own 12:30 Short
        block.append(f"News Short with {len(ipo_stories)} IPO stories ({', '.join(ipo_stories)}) - keep at most 1 IPO story "
                     "and cover the day's other news (markets, economy, RBI/SEBI, companies, global).")
    if res.get("slot") == "movers":                                # the 4:30 PM Short exists for the board
        first = (d.get("stories") or [{}])[0]
        if not any(((b.get("scene") or {}).get("type") == "movers") for b in first.get("beats", [])):
            block.append("Movers Short: story 1 needs the gainers/losers board (a beat with scene type 'movers').")
    hk = d.get("hook") or {}
    hs = hk.get("scene") or {}
    if hs.get("type") != "hook" or not hs.get("value") or len(hk.get("head") or []) != 2:
        block.append("hook needs head (2 lines) and scene {type: hook, value, icon, tone, label, tape}.")
    if hs.get("icon") and hs["icon"] not in icons:
        block.append(f"[hook] unknown icon {hs['icon']!r}.")
    if len(str(hs.get("value", ""))) > 12:
        warn.append(f"[hook] slam number is long: {hs.get('value')!r}")
    rc = d.get("recap") or {}
    if EXPLAIN:
        if not rc.get("cap", "").lower().startswith("ek line mein"):
            block.append("Explainer: recap.cap must start with 'Ek line mein:' (the takeaway).")
        if not 1 <= len(rc.get("items") or []) <= 3:
            block.append(f"Explainer: recap needs 1-3 items, got {len(rc.get('items') or [])}.")
    elif rc:                                          # 19 Dec 2026: news Shorts have no opening recap any more
        warn.append("News Short: 'recap' is ignored (the whole Short is the recap since 19 Dec 2026) - leave it out.")
    for it in rc.get("items") or []:
        if it.get("icon") not in icons:
            block.append(f"[recap] unknown icon {it.get('icon')!r}.")
        if len(it.get("text", "")) > 48:
            warn.append(f"[recap] row is long ({len(it.get('text', ''))} chars): {it.get('text')!r}")
    # the closing question (4 Dec 2026): short, a real question, asks for a comment
    ask = d.get("ask") or {}
    if not ask.get("cap"):
        block.append("ask: missing - end with ONE short Hinglish question about the lead story + 'Comment mein batao!'.")
    else:
        if "?" not in ask["cap"]:
            block.append(f"ask: must be a question: {ask['cap']!r}")
        if len(ask["cap"]) > 90:
            warn.append(f"ask: long ({len(ask['cap'])} chars) - keep it under ~70.")
        if not re.search(r"comment", ask["cap"], re.I):
            warn.append("ask: should end with 'Comment mein batao!'")
    if "?" not in d.get("pinned_comment", ""):
        block.append("pinned_comment must be a question to viewers (the same one as `ask`).")
    for t in d.get("titles", []):
        for w in other_story_words(d):
            if re.search(r"\b" + re.escape(w) + r"\b", t, re.I):
                block.append(f"[title] {t!r} names another story ({w!r}) - titles are about the lead story only.")
                break
    # repeats (4 Dec 2026): the same story led ~8 Shorts in 9 days and views fell
    recent = [r["title"] for r in res.get("recent", [])]
    planned_keys = {p["key"] for p in res.get("planned", []) if p.get("ready")}
    lead_planned = bool(d.get("stories")) and d["stories"][0].get("planned") in planned_keys
    if d.get("stories") and recent and lead_planned:
        notes.append(f"[repeat] lead is the planned story {d['stories'][0]['planned']} - a new stage, so earlier uploads of it are fine")
    elif d.get("stories") and recent:
        lead = d["stories"][0]
        led = [t for t in recent[:3] if same_story(lead, t)]
        seen9 = [t for t in recent[:9] if same_story(lead, t)]
        if len(led) >= 2:
            block.append(f"[repeat] the lead story ({lead.get('tag')}) was in {len(led)} of the last 3 uploads: {led[0]!r} - "
                         f"lead with a different story, or put a clearly NEW fact in the hook and title.")
        elif len(seen9) >= 2:
            warn.append(f"[repeat] the lead story ({lead.get('tag')}) was in {len(seen9)} of the last 9 uploads - is there something new?")
    # planned stories: the writer should lead with the ready one (warning only - a bigger breaking story may win)
    ready = [p for p in res.get("planned", []) if p.get("ready")]
    if ready and d.get("stories") and not lead_planned:
        warn.append(f"[planned] the research pack had a planned lead ({ready[0]['key']}: {ready[0]['headline']}) but the lead "
                    f"story is not it - fine only if a bigger story broke.")
    for s in d.get("stories", []):
        if s.get("planned") and s["planned"] not in planned_keys:
            block.append(f"[{s.get('id', '?')}] planned {s['planned']!r} is not a ready planned story in the research pack.")
    # GMP: every story that mentions it must carry the unofficial-number caution; so must the lead if the hook/title does
    for s in d.get("stories", []):
        txt = " ".join([s.get("cap", "")] + [beat_text(b) for b in s.get("beats", [])])
        if re.search(GMP_RX, txt, re.I) and not re.search(GMP_CAUTION, txt, re.I):
            block.append(f"[{s.get('id', '?')}] mentions GMP / grey market without SEBI's caution - add that GMP is an "
                         f"unofficial, unregulated number (e.g. 'GMP ek unofficial number hai, SEBI ise regulate nahi karta').")
    outer = " ".join([hk.get("cap", ""), " ".join(hk.get("head") or []), scene_text(hs), ask.get("cap", ""),
                      d.get("pinned_comment", "")] + d.get("titles", []) + d.get("thumbnail_texts", []))
    if re.search(GMP_RX, outer, re.I):
        st0 = (d.get("stories") or [{}])[0]
        lead_txt = " ".join([st0.get("cap", "")] + [beat_text(b) for b in st0.get("beats", [])])
        if not re.search(GMP_CAUTION, lead_txt, re.I):
            block.append("[hook/title] mentions GMP but the lead story never says it is unofficial and unregulated.")
        else:
            warn.append("[hook/title] GMP in the hook/title/thumbnail: keep it a search word, never a promise of listing gains.")
    # the spoken `voice` text (since 1 Dec 2026): same sentences and numbers as the caption, Hindi in Devanagari
    for label, part in [("hook", hk), ("recap", rc), ("ask", ask)] + [(s.get("id", "?"), s) for s in d.get("stories", [])]:
        if label in ("ask", "recap") and not part.get("cap"):
            continue
        for msg in voice_problems(part.get("cap", ""), part.get("voice", "")):
            block.append(f"[{label}] voice: {msg}")
    # every number in the hook and the recap must also be in the stories (those are fact-checked)
    story_text = " ".join(s["cap"] + " " + " ".join(beat_text(b) for b in s["beats"]) for s in d["stories"])
    story_nums = {n.replace(",", "") for n in re.findall(r"\d[\d,]*(?:\.\d+)?", story_text)}
    extra = " ".join([hk.get("cap", ""), " ".join(hk.get("head") or []), scene_text(hs), hs.get("tape", ""),
                      rc.get("cap", ""), ask.get("cap", "")] + [it.get("text", "") for it in rc.get("items") or []])
    for n in re.findall(r"\d[\d,]*(?:\.\d+)?", extra):
        if n.replace(",", "") not in story_nums:
            block.append(f"[hook/recap] number {n} is not in any story — use the same figures as the stories.")
    for s in d["stories"]:
        sid = s.get("id", "?")
        pubs = {FC.publisher(r["publisher"]) for r in s.get("sources", [])}
        if len(pubs) < 2:
            block.append(f"[{sid}] needs sources from 2+ different publishers (has {sorted(pubs)}).")
        for k, b in enumerate(s.get("beats", [])):
            if k and (not b.get("at") or b["at"] not in s["cap"]):
                block.append(f"[{sid}] beat {k + 1}: 'at' words {b.get('at')!r} not found in the caption.")
            sc = b.get("scene") or {}
            if sc.get("type") not in SCENE_TYPES:
                block.append(f"[{sid}] beat {k + 1}: scene type {sc.get('type')!r} is not one of {sorted(SCENE_TYPES)}.")
            if sc.get("type") == "chain":
                its = sc.get("items") or []
                if res.get("slot") != "explain":
                    block.append(f"[{sid}] beat {k + 1}: the 'chain' scene is only for the 9 PM explainer.")
                if not 1 <= len(its) <= 4 or any(len(str(it.get("label", ""))) > 30 for it in its):
                    block.append(f"[{sid}] beat {k + 1}: a chain needs 1-4 steps (it grows beat by beat), each label max 30 characters.")
            for ic in scene_icons(sc):
                if ic not in icons:
                    block.append(f"[{sid}] beat {k + 1}: unknown icon {ic!r}.")
            if sc.get("type") == "movers":
                rows = mover_rows(sc)
                if res.get("slot") != "movers":
                    block.append(f"[{sid}] beat {k + 1}: the gainers/losers board is only for the 4:30 PM movers Short.")
                if not (2 <= len(sc.get("gainers") or []) <= 3 and 2 <= len(sc.get("losers") or []) <= 3):
                    block.append(f"[{sid}] beat {k + 1}: the board needs 2-3 gainers and 2-3 losers.")
                arts_all = [(FC.publisher(a["publisher"]), a["text"]) for a in all_arts]
                for side, name, pct in rows:
                    if pct is None or not name:
                        block.append(f"[{sid}] board row {name!r}: needs a name and a % like 2.45.")
                        continue
                    pubs = sorted({p for p, t in arts_all if mover_confirmed(name, pct, t)})
                    if len(pubs) < 2:
                        block.append(f"[{sid}] board: {name} {pct}% ({side[:-1]}) is next to each other in {len(pubs)} "
                                     f"publisher(s) {pubs or ''} - needs 2+, or drop that row.")
                    else:
                        notes.append(f"[{sid}] ✅ board {name} {pct}% ({', '.join(pubs[:3])})")
            if sc.get("type") == "clip" and (sc.get("video") or sc.get("image")) not in clips:
                block.append(f"[{sid}] beat {k + 1}: unknown clip {(sc.get('video') or sc.get('image'))!r}.")
            if len(b.get("head", [])) != 2:
                block.append(f"[{sid}] beat {k + 1}: head needs exactly 2 lines.")
            for line in b.get("head", []):
                if len(line) > 22:
                    warn.append(f"[{sid}] headline line is long ({len(line)} chars): {line!r}")
            note = b.get("note", "")
            if not note:
                warn.append(f"[{sid}] beat {k + 1} has no explanation note.")
            elif len(note.replace("*", "")) > 140:
                warn.append(f"[{sid}] beat {k + 1}: note is long ({len(note)} chars).")
            if note and note.count("*") % 2:
                block.append(f"[{sid}] beat {k + 1}: unmatched * in the note.")
        if not s.get("beats"):
            block.append(f"[{sid}] has no beats.")

    # 2. facts: numbers and dates (captions + banners + rows) must be in 2+ publishers -> blocking;
    #    names in the caption -> warning only (English capitalises sentence starts, so name spotting is fuzzy)
    claims = []
    for s in d["stories"]:
        links = {r["link"] for r in s.get("sources", [])}
        cand = [c for c in res["stories"] if any(a["link"] in links for a in c["articles"])]
        pool = {a["link"]: a for c in cand for a in c["articles"]}
        pool.update({l: by_link[l] for l in links if l in by_link})
        arts = [(FC.publisher(a["publisher"]), FC.norm(a["text"])) for a in pool.values()]
        arts = [(p, t, FC.parse_numbers(t)) for p, t in arts]
        extra = " . ".join(beat_text(b) for b in s["beats"])
        facts = [f for f in FC.facts_in(s["cap"]) if f["type"] != "name" or not re.search(r"(^|[.!?]\s+)" + re.escape(f["text"]), s["cap"])]
        facts += [f for f in FC.facts_in(extra) if f["type"] in ("number", "date")]
        seen = set()
        for f in facts:
            key = (f["type"], f["text"].lower())
            if key in seen:
                continue
            seen.add(key)
            pubs = []
            for pub, txt, nums in arts:
                if pub not in pubs and FC.found(f, txt, nums):
                    pubs.append(pub)
            claims.append({"segment_id": s["id"], "claim": f["text"], "type": f["type"], "sources": pubs,
                           "status": "supported" if len(pubs) >= 2 else "weak"})
    for c in claims:
        if c["status"] == "supported":
            notes.append(f"[{c['segment_id']}] ✅ {c['claim']} ({', '.join(c['sources'][:3])})")
        elif c["type"] in ("number", "date"):
            block.append(f"[{c['segment_id']}] {c['type']} “{c['claim']}” is in {len(c['sources'])} publisher(s) "
                         f"({', '.join(c['sources']) or 'none'}) — needs 2+, or remove it.")
        else:
            warn.append(f"[{c['segment_id']}] name “{c['claim']}” found in {len(c['sources'])} publisher(s) — check spelling.")

    # 3. own words
    texts = [("hook", d["hook"]["cap"])] + [(s["id"], s["cap"]) for s in d["stories"]] + \
            [("recap", (d.get("recap") or {}).get("cap", "")), ("ask", (d.get("ask") or {}).get("cap", ""))] + \
            [("recap row", it.get("text", "")) for it in (d.get("recap") or {}).get("items") or []] + \
            [("hook headline", " ".join(d["hook"].get("head") or []) + " . " + scene_text(d["hook"].get("scene")))] + \
            [(s["id"] + " headline", " ".join(b.get("head", []))) for s in d["stories"] for b in s["beats"]] + \
            [(s["id"] + " note", b.get("note", "").replace("*", "")) for s in d["stories"] for b in s["beats"]] + \
            [("title", t) for t in d["titles"]] + [(s["id"] + " summary", s["summary"]["line"]) for s in d["stories"]]
    names = frozenset(w.lower() for _, t in texts for w in re.findall(r"\b[A-Z][A-Za-z]+", t)) | {"crore", "lakh", "rs"}
    for where, t in texts:
        hit = grams(t, names=names) & src_grams
        if hit:
            block.append(f"[{where}] copies the source word for word: “{sorted(hit)[0]}…” — rephrase.")
    short = [(s["id"] + " headline", s["headline"]) for s in d["stories"]] + [("title", t) for t in d["titles"]] + \
            [(s["id"] + " headline", " ".join(b.get("head", []))) for s in d["stories"] for b in s["beats"]]
    for where, t in short:
        for h in heads:
            r = difflib.SequenceMatcher(None, t.lower(), h.lower()).ratio()
            if r >= 0.72:
                block.append(f"[{where}] is too close to a source headline ({r:.0%}): {t!r} vs {h[:80]!r}")
                break

    # competitors' Short titles (research pack, 4 Dec 2026) are ideas only: a title that is a near-identical copy is
    # blocked. Shared search phrases ("Stock Market Holiday Tomorrow?") are fine, so the bar is high (90%).
    for t in d.get("titles", []):
        for ct in res.get("competitor_titles", []):
            r = difflib.SequenceMatcher(None, re.sub(r"[^\w ]", "", t.lower()), re.sub(r"[^\w ]", "", ct.lower())).ratio()
            if r >= 0.9:
                block.append(f"[title] {t!r} is a near-copy of a competitor's title ({r:.0%}): {ct[:80]!r} - write your own.")
                break

    # 4. SEBI + no story counting
    for where, t in texts + [("pinned", d.get("pinned_comment", ""))]:
        for p in SEBI:
            m = re.search(p, t, re.I)
            if m:
                block.append(f"[{where}] SEBI: advice/hype wording “{m.group(0)}”.")
        m = re.search(COUNTING, t, re.I)
        if m:
            block.append(f"[{where}] says “{m.group(0)}” — don't count stories out loud.")
        m = re.search(COUNTING_HI, t, re.I)
        if m:
            block.append(f"[{where}] says “{m.group(0)}” — don't count stories out loud.")
        if re.search(r"[\u0900-\u097F]", t):
            block.append(f"[{where}] has Devanagari letters — write Hinglish in Roman letters.")
        m = re.search(HI_NUM_WORDS, t, re.I)
        if m:
            block.append(f"[{where}] spells a number in words (“{m.group(0)}”) — write digits (e.g. 5 lakh, 3 mahine).")

    # 5. length - estimated from what is actually spoken (numbers expanded), ~45 s target since 4 Dec 2026
    # (was ~90 s). Shyam at speed 1.12 says ~15.5 characters a second; + ~115 chars for the quote and disclaimer,
    # + ~4.5 s of gaps.
    from hindi_numbers import speak_numbers
    parts = [hk, rc if EXPLAIN else {}, ask] + d.get("stories", [])
    # the explainer has no quote card: only the disclaimer + the "follow" line are added (~130 chars)
    # 17 Dec 2026: no quote card in any Short - only the disclaimer + the "follow" line are added (~130 chars)
    spoken_chars = sum(len(speak_numbers(p.get("voice") or p.get("cap", ""), lang="hi")) for p in parts) + 130
    # 6 Dec 2026 (measured): Shyam at speed 1.2 says ~14.8 chars/s on typical scripts (16+ on short punchy lines);
    # +220 chars = quote + disclaimer + the "follow" line; +2.4 s = 0.25 s lead-in, 0.2 s gaps, tail
    est = spoken_chars / 14.8 + 2.4
    if EXPLAIN:                                       # 50-60 s target: warn over 62 s, block over 66 s
        if est > 66:
            block.append(f"Too long: about {est:.0f} s ({spoken_chars} spoken characters). An explainer is 50-60 s: "
                         "the story's voice ~600-750 characters - cut a reason or shorten sentences.")
        elif est > 62:
            warn.append(f"A bit long: about {est:.0f} s - aim for 50-60 s.")
        elif est < 40:
            block.append(f"Too short: about {est:.0f} s ({spoken_chars} spoken characters) - explain the why chain fully.")
    elif est > 60:
        block.append(f"Too long: about {est:.0f} s ({spoken_chars} spoken characters). Aim for ~50 s - 5-7 stories, "
                     f"1-2 short sentences each (all story voice texts together 380-560 characters).")
    elif est > 56:
        warn.append(f"A bit long: about {est:.0f} s - aim for ~50 s.")
    elif est < 30:
        block.append(f"Too short: about {est:.0f} s ({spoken_chars} spoken characters).")
    notes.append(f"Estimated length: about {est:.0f} s")

    md = ["## Automatic checks", "", f"**{'❌ BLOCKED' if block else '✅ PASSED'}** — {len(block)} blocking, {len(warn)} warnings, "
          f"{sum(1 for c in claims if c['status'] == 'supported')} facts confirmed in 2+ publishers", ""]
    md += [f"- ❌ {x}" for x in block] + [f"- ⚠️ {x}" for x in warn] + ["", "<details><summary>Confirmed facts</summary>", ""] + \
          [f"- {x}" for x in notes] + ["", "</details>"]
    (RUN / "checks.md").write_text("\n".join(md), encoding="utf-8")
    (RUN / "checks.json").write_text(json.dumps({"blocking": block, "warnings": warn}, ensure_ascii=False, indent=1), encoding="utf-8")
    print("\n".join(md[:3] + [f"- ❌ {x}" for x in block] + [f"- ⚠️ {x}" for x in warn]))
    sys.exit(1 if block else 0)


if __name__ == "__main__":
    main()
