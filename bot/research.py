"""Step 1 of a slot: pull the latest news and pack the full article texts for the script writer.

    python bot/research.py <slot>          # slot = am | ipo | pm | movers | commodity | explain | night

Runs Trend Scout (feeds + verification) and the Story Builder, then opens up to 6 articles per
candidate story so the writer (Claude) can check every fact against 2+ different publishers.
Planned stories (bot/planned.py: IPO stages, "stock market holiday tomorrow?", F&O list changes) are only for the
12:30 "ipo" slot: candidates "P1", "P2"... with their own articles and a note at the top of the pack. With nothing
planned that slot writes run/nothing_planned.txt and stops (no Short that day). am/pm/night packs are news only.
Writes run/research.json (machine) and run/research.md (what Claude reads).
"""
import concurrent.futures, datetime as dt, html, json, re, sys, urllib.request
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parent
RUN = Path(__import__("os").environ.get("STICKBIZ_RUN", ROOT / "run"))
RUN.mkdir(exist_ok=True)
sys.path.insert(0, str(HERE))
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"
SLOT_FOCUS = {
    "ipo": "IPO & market calendar (12:30 PM IST): ONLY the planned stories below (IPO opens / allotment / listing / after listing, market holiday tomorrow, F&O list changes). Lead with P1; the 2nd story is the next planned one, else the day's biggest IPO or primary-market news from the candidates.",
    "am": "Morning (8 AM IST): overnight US/global markets and their effect on India, India pre-market news, results and policy news from the evening/night.",
    "pm": "Afternoon (4 PM IST): today's Sensex/Nifty close (always lead with it), sector moves, rupee, the day's biggest India company and policy news.",
    "movers": "Top gainers & losers (4:30 PM IST): today's top Nifty 50 gainers and losers at the close (the board, from M1) and WHY the biggest ones moved (R1..R4, only reasons 2+ publishers give). Only these stocks - no other news.",
    "commodity": "Commodities (5:30 PM IST): the day's biggest commodity moves in India (MCX: gold, silver, crude oil, natural gas, base metals; agri if big) - which moved most, by how much in ₹, WHY (dollar, Fed, OPEC, supply, demand, duties - as the articles say) and any other big commodity news. No stock-market stories.",
    "explain": "Explainer (7 PM IST): ONE 'why' or 'how' question behind the day's biggest money story (rupee, gold, crude, a rate move, a SEBI/RBI rule, a big company event) - answered as a cause-and-effect chain, every link from 2+ publishers. Not a news roundup. See 'Past explainers' - never repeat a question from the last 30 days.",
    "night": "Night (9 PM IST): evening wrap - policy, regulator (SEBI/RBI), corporate deals, results after hours, and any big global news of the day.",
}


def article_text(url, limit=12000):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,*/*", "Accept-Language": "en-IN,en;q=0.9"})
    with urllib.request.urlopen(req, timeout=20) as r:
        raw = r.read(2_000_000).decode("utf-8", "replace")
    raw = re.sub(r"(?is)<(script|style|noscript|nav|header|footer|aside|form)[^>]*>.*?</\1>", " ", raw)
    paras = re.findall(r"(?is)<p[^>]*>(.*?)</p>", raw)
    text = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", p)) for p in paras)
    if len(text) < 600:
        text = html.unescape(re.sub(r"<[^>]+>", " ", raw))
    text = re.sub(r"\s+", " ", text).strip()
    title = re.search(r"(?is)<title[^>]*>(.*?)</title>", raw)
    head = html.unescape(title.group(1)).strip() if title else ""
    return (head + "\n" + text)[:limit]


def past_explainers(days=30):
    """Titles of our 7 PM explainers in the last `days` days, from the scripts saved on the "runs" branch
    (runs/<date>-explain/draft.json), newest first - so the writer never answers the same question twice.
    Anything going wrong returns [] (never blocks the slot)."""
    import subprocess
    git = lambda *a: subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    git("fetch", "-q", "--depth", "1", "origin", "runs")
    keys = sorted({p.split("/")[1] for p in git("ls-tree", "-d", "--name-only", "FETCH_HEAD", "runs/").stdout.split()
                   if p.endswith("-explain")}, reverse=True)
    since = (dt.datetime.now(IST).date() - dt.timedelta(days=days)).isoformat()
    out = []
    for k in keys:
        if k[:10] < since:
            break
        r = git("show", f"FETCH_HEAD:runs/{k}/draft.json")
        if r.returncode == 0:
            try:
                d = json.loads(r.stdout)
                out.append({"date": k[:10], "title": (d.get("titles") or [""])[0], "question": d.get("question", "")})
            except ValueError:
                pass
    return out


def recent_uploads(limit=9):
    """Our own latest uploads (public RSS feed, no key needed), newest first, so the writer does not lead with the
    same story again (4 Dec 2026: the Tata Steel-APL deal led about 8 Shorts in 9 days and views fell to 29-100)."""
    import xml.etree.ElementTree as ET
    cid = json.loads((ROOT / "config.json").read_text(encoding="utf-8")).get("youtube_channel_id")
    if not cid:
        return []
    url = f"https://www.youtube.com/feeds/videos.xml?channel_id={cid}"
    root = ET.fromstring(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=20).read())
    ns = {"a": "http://www.w3.org/2005/Atom"}
    out = []
    for e in root.findall("a:entry", ns)[:limit]:
        out.append({"title": (e.findtext("a:title", "", ns) or "").strip(), "published": (e.findtext("a:published", "", ns) or "")[:16]})
    return out


def main(slot):
    import trend_scout, story_builder, planned
    t0 = dt.datetime.now(IST)
    try:
        recent = recent_uploads()
    except Exception as e:                       # the feed being down never blocks a slot
        print("recent uploads skipped:", e, flush=True)
        recent = []
    # planned stories (IPO stages, holiday tomorrow, F&O list changes) have their OWN Short, the 12:30 "ipo" slot
    # (4 Dec 2026, owner: the news Shorts had become IPO-only). The am/pm/night Shorts are news only.
    plans, plan_log = [], []
    if slot == "ipo":
        try:
            plans, plan_log = planned.find(slot, dt.datetime.now(IST), recent)
        except Exception as e:
            print("planned stories failed:", e, flush=True)
            plan_log = [f"tracker failed: {e}"]
        if not any(p["ready"] for p in plans):
            (RUN / "nothing_planned.txt").write_text("\n".join(plan_log) or "nothing planned", encoding="utf-8")
            print("Nothing planned today (no IPO stage, holiday or F&O change with 2+ publishers) - no IPO Short.")
            print("\n".join(plan_log))
            return
    if slot == "commodity":
        return commodity_pack(slot, recent, t0)
    if slot == "movers":
        return movers_pack(slot, recent, t0)
    print(f"[{t0:%H:%M} IST] Trend Scout...", flush=True)
    sys.argv = ["trend_scout.py"]
    trend_scout.main()
    story = story_builder.build(90.0)
    cands = sorted(story["candidates"], key=lambda c: -c.get("score", 0))[:14]

    jobs = []
    for c in cands:
        refs = [{"publisher": c["headline_source"], "title": c["headline"], "link": c["headline_link"]}] + list(c.get("references", []))
        seen = set()
        for r in refs:
            link = (r.get("link") or "").split("?.tsrc")[0]
            if not link or link in seen or "news.google.com" in link:
                continue
            seen.add(link)
            jobs.append((c["n"], {"publisher": r["publisher"], "title": r.get("title", ""), "link": link}))
    arts = {}

    def get(job):
        n, r = job
        try:
            txt = article_text(r["link"])
            return n, dict(r, text=txt) if len(txt) > 400 else None
        except Exception:
            return n, None

    with concurrent.futures.ThreadPoolExecutor(12) as ex:
        for n, a in ex.map(get, jobs):
            if a and len(arts.setdefault(n, [])) < 6:
                arts[n].append(a)

    for i, p in enumerate(plans):
        p["n"] = f"P{i + 1}"
    # competitors' best Shorts + tags this week (ideas only; trend_tags.py reads run/competitors.json too)
    try:
        import competitor_ideas
        comp = competitor_ideas.collect()
    except Exception as e:                       # YouTube API down never blocks a slot
        print("competitor ideas skipped:", e, flush=True)
        comp = None
    if comp:
        (RUN / "competitors.json").write_text(json.dumps(comp, ensure_ascii=False, indent=1), encoding="utf-8")
    focus = SLOT_FOCUS[slot]
    if dt.datetime.now(IST).weekday() >= 5 and slot in ("am", "pm"):
        # 5 Dec 2026 flow test: on Saturday/Sunday there is no Sensex/Nifty close or pre-market to lead with
        focus += (" WEEKEND: the Indian stock market is closed today - do NOT report a Sensex/Nifty move or close for "
                  "today; lead with the day's biggest India business/economy/policy news, or the week's market wrap if "
                  "2+ publishers have one.")
    out = {"slot": slot, "focus": focus, "generated_ist": dt.datetime.now(IST).isoformat(timespec="minutes"),
           "recent": recent, "planned": [{k: v for k, v in p.items() if k != "articles"} for p in plans],
           "competitor_titles": (comp or {}).get("all_titles", []), "stories": []}
    md = [f"# Research pack — {slot.upper()} slot — {dt.datetime.now(IST):%d %b %Y %H:%M} IST", "", f"Slot focus: {focus}", ""]
    if slot == "explain":                        # 6 Dec 2026: never answer the same question twice in 30 days
        try:
            past = past_explainers()
        except Exception as e:
            print("past explainers skipped:", e, flush=True)
            past = []
        out["past_explainers"] = past
        md += ["## Past explainers (last 30 days, newest first) — do NOT answer any of these questions again", ""]
        md += [f"- {p['date']} — {p['question'] or p['title']}" for p in past] or ["- (none yet)"]
        md += [""]
    if recent:
        md += ["## Our last uploads (newest first) — do NOT lead with these stories again unless there is a NEW fact", ""]
        md += [f"- {r['published'].replace('T', ' ')} UTC — {r['title']}" for r in recent] + [""]
    md += planned.pack_md(plans, plan_log)
    if comp:
        md += competitor_ideas.pack_md(comp)
    for p in plans:
        if not p["ready"]:
            continue
        out["stories"].append({"n": p["n"], "segment": "planned", "score": None, "mark": "PLANNED", "planned": p["key"],
                               "headline": p["headline"], "brief": p["angle"], "publishers": p["publishers"], "articles": p["articles"]})
        md += [f"## Candidate {p['n']} — PLANNED {p['kind']} · {p['stage']} — {p['name']} — {len(p['publishers'])} publishers opened",
               f"What: {p['headline']}", f"Write `\"planned\": \"{p['key']}\"` in this story if you use it.", ""]
        for x in p["articles"]:
            md += [f"### [{x['publisher']}] {x['title']}", f"Link: {x['link']}", "", x["text"][:5000], ""]
    for c in cands:
        a = arts.get(c["n"], [])
        pubs = sorted({x["publisher"] for x in a})
        out["stories"].append({"n": c["n"], "segment": c["segment"], "score": c.get("score"), "mark": c.get("mark"),
                               "headline": c["headline"], "brief": c.get("brief", ""), "publishers": pubs, "articles": a})
        md += [f"## Candidate {c['n']} — score {c.get('score')} — {c['segment']} — {c.get('mark')} — {len(pubs)} publishers opened",
               f"Source headline (DO NOT copy): {c['headline']}", f"Brief: {c.get('brief', '')}", ""]
        for x in a:
            md += [f"### [{x['publisher']}] {x['title']}", f"Link: {x['link']}", "", x["text"][:5000], ""]
    # (4 Dec 2026: the gainers/losers board moved from this 4 PM pack to its own 4:30 PM "movers" Short - movers_pack)
    (RUN / "research.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    (RUN / "research.md").write_text("\n".join(md), encoding="utf-8")
    print(f"{len(cands)} candidates, {sum(len(v) for v in arts.values())} articles opened "
          f"in {(dt.datetime.now(IST) - t0).seconds}s", flush=True)


def movers_pack(slot, recent, t0):
    """The 4:30 PM movers Short (owner, 4 Dec 2026): the closing reports' top Nifty 50 gainers & losers (M1, the board)
    + today's articles on why the most-named movers moved (R1..R4). No Short on weekends / holidays / when fewer than 2
    publishers have a closing report even after waiting a little."""
    import close_movers, time
    if dt.datetime.now(IST).weekday() >= 5:
        (RUN / "nothing_planned.txt").write_text("weekend - market closed, no movers Short", encoding="utf-8")
        print("Weekend: the market is closed - no movers Short today.")
        return
    mc, mlog = None, []
    for attempt in range(3):                     # closing reports keep coming out until ~16:15
        try:
            mc, mlog = close_movers.find()
        except Exception as e:
            mc, mlog = None, [f"closing movers failed: {e}"]
        print("\n".join(mlog), flush=True)
        if mc or attempt == 2:
            break
        print("waiting 4 min for more closing reports...", flush=True)
        time.sleep(240)
    if not mc:
        (RUN / "nothing_planned.txt").write_text("\n".join(mlog) + "\n(holiday, or the closing reports are late)", encoding="utf-8")
        print("No movers Short today: fewer than 2 publishers have a closing report.")
        return
    try:
        why = close_movers.reasons(mc["articles"])
    except Exception as e:
        print("why-it-moved search failed:", e, flush=True)
        why = []
    out = {"slot": slot, "focus": SLOT_FOCUS[slot], "generated_ist": dt.datetime.now(IST).isoformat(timespec="minutes"),
           "recent": recent, "planned": [], "competitor_titles": [], "stories": [mc] + why}
    md = [f"# Research pack — {slot.upper()} slot — {dt.datetime.now(IST):%d %b %Y %H:%M} IST", "", f"Slot focus: {SLOT_FOCUS[slot]}", ""]
    if recent:
        md += ["## Our last uploads (newest first) — do NOT lead with these stories again unless there is a NEW fact", ""]
        md += [f"- {r['published'].replace('T', ' ')} UTC — {r['title']}" for r in recent] + [""]
    md += [f"## Candidate {mc['n']} — TODAY'S TOP GAINERS & LOSERS (Nifty 50, at the close) — {len(mc['publishers'])} "
           "publishers opened", f"Brief: {mc['brief']}", "Use CLOSING figures only - ignore intraday 'trading at' lines.", ""]
    for x in mc["articles"]:
        md += [f"### [{x['publisher']}] {x['title']}", f"Link: {x['link']}", "", x["text"][:6000], ""]
    for c in why:
        md += [f"## Candidate {c['n']} — {c['headline']} — {len(c['publishers'])} publishers opened", f"Brief: {c['brief']}", ""]
        for x in c["articles"]:
            md += [f"### [{x['publisher']}] {x['title']}", f"Link: {x['link']}", "", x["text"][:4000], ""]
    (RUN / "research.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    (RUN / "research.md").write_text("\n".join(md), encoding="utf-8")
    print(f"movers pack: board from {len(mc['publishers'])} publishers, {len(why)} why-candidates, "
          f"{sum(len(c['articles']) for c in why)} articles in {(dt.datetime.now(IST) - t0).seconds}s", flush=True)


def commodity_pack(slot, recent, t0):
    """The 5:30 PM commodity Short: movers (global benchmark + Indian coverage) and their articles, from commodities.py."""
    import commodities
    if dt.datetime.now(IST).weekday() >= 5:      # MCX is shut on Saturday and Sunday: no moves to report
        (RUN / "nothing_planned.txt").write_text("weekend - MCX closed, no commodity Short", encoding="utf-8")
        print("Weekend: MCX is closed - no commodity Short today.")
        return
    try:
        cands, mv, log = commodities.find()
    except Exception as e:
        print("commodity research failed:", e, flush=True)
        cands, mv, log = [], [], [f"commodity tracker failed: {e}"]
    out = {"slot": slot, "focus": SLOT_FOCUS[slot], "generated_ist": dt.datetime.now(IST).isoformat(timespec="minutes"),
           "recent": recent, "planned": [], "movers": mv, "competitor_titles": [], "stories": []}
    md = [f"# Research pack — {slot.upper()} slot — {dt.datetime.now(IST):%d %b %Y %H:%M} IST", "", f"Slot focus: {SLOT_FOCUS[slot]}", ""]
    if recent:
        md += ["## Our last uploads (newest first) — do NOT lead with these stories again unless there is a NEW fact", ""]
        md += [f"- {r['published'].replace('T', ' ')} UTC — {r['title']}" for r in recent] + [""]
    md += commodities.pack_md(mv, log)
    for c in cands:
        out["stories"].append({k: v for k, v in c.items() if k != "mover"})
        md += [f"## Candidate {c['n']} — {c['segment']} — {c['headline']} — {len(c['publishers'])} publishers opened",
               f"Brief: {c['brief']}", ""]
        for x in c["articles"]:
            md += [f"### [{x['publisher']}] {x['title']}", f"Link: {x['link']}", "", x["text"][:5000], ""]
    (RUN / "research.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    (RUN / "research.md").write_text("\n".join(md), encoding="utf-8")
    print(f"{len(cands)} commodity candidates, {sum(len(c['articles']) for c in cands)} articles opened "
          f"in {(dt.datetime.now(IST) - t0).seconds}s", flush=True)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "night")
