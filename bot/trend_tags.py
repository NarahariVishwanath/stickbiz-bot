"""Trending-aware tags and hashtags (1 Dec 2026, owner's request: "when adding tags or hashtags pull the latest most
watched or hyped news and add the tags accordingly").

Sources (free, no new keys):
  - Google Trends daily trending searches, India (RSS)          -> what people search right now (+ traffic)
  - Google News India, Business top stories (RSS)               -> the most-covered business news right now
  - YouTube most popular News videos in India (Data API)        -> what is most watched (only when YT_* secrets exist)
How tags are picked:
  - every tag Claude wrote for the script gets a "hype score" = how often the hot lists mention it; sorted by it;
  - hot terms are ADDED (at most 3, after the story tags) only when at least 60% of their name/topic words appear in
    our headlines, story tags or on-screen heads (4 Dec: one shared word let unrelated trends in).
    Unrelated trends (cricket, films...) are never added: misleading tags break YouTube's spam policy.
  - the LEAD story's tags come first (then the other stories' tags), each group sorted by hype (4 Dec 2026: the
    hottest tags were the 2nd story's, so the 3 hashtags above an RBI title were all about an IPO);
  - hashtags: the first 3 story terms (YouTube shows them above the title), then the core channel tags.
Writes run/trends.json (what was found and why each tag was picked) and updates run/kit.json + run/description.txt.

    python bot/trend_tags.py refresh       # re-rank using the current run/ files (used right before upload)
"""
import json, os, re, sys, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

RUN = Path(os.environ.get("STICKBIZ_RUN") or Path(__file__).parent.parent / "run")
UA = {"User-Agent": "Mozilla/5.0 (compatible; StickBizBot/1.0)"}
TRENDS_RSS = "https://trends.google.com/trending/rss?geo=IN"
NEWS_RSS = "https://news.google.com/rss/headlines/section/topic/BUSINESS?hl=en-IN&gl=IN&ceid=IN:en"
CORE = ["StockMarket", "Nifty", "Sensex", "MarketNews", "Shorts", "StickBizBrief"]
CORE_COMMODITY = ["Commodities", "MCX", "GoldPrice", "CrudeOil", "Shorts", "StickBizBrief"]   # 5:30 PM commodity Short
CORE_MOVERS = ["TopGainers", "TopLosers", "Nifty50", "StockMarket", "Shorts", "StickBizBrief"]   # 4:30 PM movers Short
CORE_EXPLAIN = ["Explained", "StockMarket", "Finance", "MoneyMatters", "Shorts", "StickBizBrief"]   # 7 PM explainer Short
SLOT = ""               # set by apply() from run/kit.json
FINANCE = {"sensex", "nifty", "stock", "stocks", "share", "shares", "market", "markets", "ipo", "rbi", "sebi", "gst", "rupee",
           "gold", "silver", "crude", "oil", "bank", "banks", "banking", "budget", "tax", "income", "inflation", "repo",
           "mutual", "fund", "funds", "sip", "dividend", "bonus", "split", "results", "earnings", "profit", "fii", "dii",
           "crypto", "bitcoin", "fed", "dollar", "economy", "gdp", "nse", "bse", "listing", "merger", "acquisition", "stake"}
STOP = {"the", "and", "for", "with", "from", "news", "today", "live", "latest", "update", "updates", "india", "indian",
        "new", "how", "why", "what", "will", "after", "over", "its", "into", "this", "that", "are", "was", "has", "have",
        "brief", "stickbiz", "shorts", "video", "says", "said", "amid", "more", "than", "all"}


MONTHS = {"jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec", "january", "february",
          "march", "april", "june", "july", "august", "september", "october", "november", "december"}


def words(s):
    return [w for w in re.findall(r"[a-z0-9]+", (s or "").lower()) if len(w) > 2 and w not in STOP]


def key_words(s):
    """Names and topic words only: no numbers, months or filler (what a trend must share with our stories)."""
    return {w for w in words(s) if not w.isdigit() and w not in MONTHS and w not in {"points", "close", "closes", "past", "crore",
                                                                                   "lakh", "billion", "million", "percent", "week"}}


def get(url, timeout=20):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout).read()


# ---------------------------------------------------------------- sources
def google_trends():
    out = []
    root = ET.fromstring(get(TRENDS_RSS))
    ns = {"ht": "https://trends.google.com/trending/rss"}
    for it in root.iter("item"):
        term = (it.findtext("title") or "").strip()
        tr = it.findtext("ht:approx_traffic", default="", namespaces=ns) or ""
        n = int(re.sub(r"\D", "", tr) or 0)
        news = [x.text or "" for x in it.iter() if x.tag.endswith("news_item_title")]
        if term:
            out.append({"term": term, "traffic": n, "news": news})
    return out


BACKUP_NEWS = ["https://economictimes.indiatimes.com/markets/rssfeeds/1977021501.cms", "https://www.livemint.com/rss/markets"]


def google_news():
    """Most-covered business headlines now; Google News first, the ET Markets + Mint feeds if it refuses (429)."""
    try:
        root = ET.fromstring(get(NEWS_RSS))
        return [re.sub(r"\s+-\s+[^-]+$", "", it.findtext("title") or "") for it in root.iter("item")][:40]
    except Exception:
        out = []
        for u in BACKUP_NEWS:
            try:
                out += [(it.findtext("title") or "").strip() for it in ET.fromstring(get(u)).iter("item")][:25]
            except Exception:
                pass
        if not out:
            raise
        return out


def youtube_popular():
    if not os.environ.get("YT_REFRESH_TOKEN"):
        return []
    sys.path.insert(0, str(Path(__file__).parent))
    from upload_youtube import token
    q = urllib.parse.urlencode({"part": "snippet,statistics", "chart": "mostPopular", "regionCode": "IN",
                                "videoCategoryId": "25", "maxResults": 50})
    req = urllib.request.Request(f"https://www.googleapis.com/youtube/v3/videos?{q}", headers={"Authorization": f"Bearer {token()}"})
    items = json.loads(urllib.request.urlopen(req, timeout=30).read()).get("items", [])
    return [{"title": i["snippet"].get("title", ""), "tags": i["snippet"].get("tags", []),
             "views": int(i.get("statistics", {}).get("viewCount", 0))} for i in items]


def competitor_shorts():
    """The tracked competitors' best Shorts of the week, saved by research.py (bot/competitor_ideas.py)."""
    p = RUN / "competitors.json"
    if not p.exists():
        return []
    d = json.loads(p.read_text(encoding="utf-8"))
    return [{"title": v["title"], "tags": v.get("tags", []), "views": v["views"]} for v in d.get("top", [])]


def collect():
    src, errors = {}, {}
    for name, fn in (("trends", google_trends), ("news", google_news), ("youtube", youtube_popular),
                     ("competitors", competitor_shorts)):
        try:
            src[name] = fn()
        except Exception as e:                                    # one source down never blocks the post
            src[name], errors[name] = [], str(e)[:200]
    return src, errors


# ---------------------------------------------------------------- ranking
def story_context(lead_only=False):
    """Names/topics of all our stories, or with lead_only=True of the lead story only (the hook + the first story)."""
    sc = json.loads((RUN / "script.json").read_text(encoding="utf-8"))
    parts = []
    segs = [s for s in sc.get("segments", []) if s.get("id") not in ("outro", "recap")]
    if lead_only:
        segs = segs[:2] if segs and segs[0].get("id") == "hook" else segs[:1]
    for s in segs:
        parts += [s.get("headline", ""), s.get("tag", "")]              # names/topics only, not the narration
        for b in s.get("beats") or []:
            parts += [" ".join(b.get("head") or [])]
    if not lead_only:
        parts += sc.get("ticker", [])
    return " ".join(parts)


MATCH_SHARE = 0.6       # a hot term is about our story only if >= 60% of its key words appear in the story
MAX_ADDED = 3           # at most this many hot terms, placed AFTER the story's own tags


def about_story(term, ctx_w):
    """4 Dec fix: one shared word was enough before, so 'how china became superpower', 'skylab falls on australia' and
    'rice price hike control telugu' got onto market Shorts. Now most of the term must be about our stories."""
    if re.search(ADVICE_TAG, term, re.I):
        return False
    tw = key_words(term)
    return bool(tw) and len(tw & ctx_w) / len(tw) >= MATCH_SHARE


# advice/prediction tags are never added (SEBI; competitors' tags include "<ipo> apply or avoid", 4 Dec 2026)
ADVICE_TAG = (r"\bapply\b|\bavoid\b|\bbuy\b|\bsell\b|\btarget|\bmultibagger|\bprediction|\bpredict|\bstop ?loss|\btips?\b"
              r"|\blisting gain|\bjackpot|\bguarantee|\bsure ?shot|\bkharid|\bbech")


def rank(base_tags, ctx, src, lead_ctx=""):
    ctx_w = key_words(ctx)
    lead_w = key_words(lead_ctx)
    hot_text = " ".join([t["term"] + " " + " ".join(t["news"]) for t in src["trends"]] + src["news"] +
                        [v["title"] + " " + " ".join(v["tags"]) for v in src["youtube"] + src.get("competitors", [])]).lower()
    why = {}

    def hype(tag):
        ws = words(tag)
        if not ws:
            return 0
        return sum(hot_text.count(w) for w in ws) / len(ws)

    def lead(tag):                     # 4 Dec fix: the lead story's tags come first, so the 3 hashtags above the
        return bool(lead_w) and about_story(tag, lead_w)          # title are about the story the title is about
    scored = sorted(base_tags, key=lambda t: (not lead(t), -hype(t)))
    for t in base_tags:
        why[t] = f"{'lead ' if lead(t) else ''}story tag, hype {hype(t):.1f}"
    added = []
    for tr in sorted(src["trends"], key=lambda x: -x["traffic"]):    # searched right now, and about our stories / markets
        if about_story(tr["term"], ctx_w) and tr["term"].lower() not in [a.lower() for a in added + scored]:
            added.append(tr["term"].lower())
            why[tr["term"].lower()] = f"Google Trends India ({tr['traffic']:,}+ searches)"
    pop = {}
    for v in src["youtube"]:                                       # most-watched news videos: their tags that match our stories
        for tg in v["tags"]:
            if about_story(tg, ctx_w) and len(tg) <= 30:
                pop[tg.lower()] = pop.get(tg.lower(), 0) + v["views"]
    for tg, views in sorted(pop.items(), key=lambda x: -x[1])[:5]:
        if tg not in [a.lower() for a in added + scored]:
            added.append(tg)
            why[tg] = f"tag on most-watched YouTube news ({views:,} views)"
    comp = {}
    for v in src.get("competitors", []):                           # competitors' best Shorts this week (same 60% rule)
        for tg in v["tags"]:
            if about_story(tg, ctx_w) and len(tg) <= 30:
                comp[tg.lower()] = comp.get(tg.lower(), 0) + v["views"]
    for tg, views in sorted(comp.items(), key=lambda x: -x[1])[:5]:
        if tg not in [a.lower() for a in added + scored]:
            added.append(tg)
            why[tg] = f"tag on competitors' top Shorts this week ({views:,} views)"
    tail = [t for t in scored if t.lower() == "stickbiz brief"]
    body = [t for t in scored if t.lower() != "stickbiz brief"]
    tags = body + added[:MAX_ADDED] + (tail or ["stickbiz brief"])    # story tags lead; hot terms only top them up
    seen, out = set(), []
    for t in tags:
        k = t.lower().strip()
        if k and k not in seen:
            seen.add(k)
            out.append(k)
    return out, why


GENERIC = {"stock", "stocks", "market", "markets", "news", "today", "share", "hindi", "hinglish", "live", "latest", "update"}


def ht(t):
    return "#" + "".join(w.capitalize() for w in re.findall(r"[A-Za-z0-9]+", t))


def hashtags(tags, why, n_story=3):
    """First 3 (shown above the title): the hottest story-specific tags; broad ones like 'stock market news' after."""
    def generic(t):
        return set(re.findall(r"[a-z0-9]+", t.lower())) <= GENERIC
    ok = [t for t in tags if t != "stickbiz brief" and len(ht(t)) <= 24]
    story = ([t for t in ok if not generic(t)] + [t for t in ok if generic(t)])[:n_story]
    out = []
    core = CORE_COMMODITY if SLOT == "commodity" else CORE_MOVERS if SLOT == "movers" else CORE_EXPLAIN if SLOT == "explain" else CORE
    for h in [ht(t) for t in story] + ["#" + c for c in core]:
        if h.lower() not in [x.lower() for x in out]:
            out.append(h)
    return out[:10]


# ---------------------------------------------------------------- apply to the run files
def apply(src=None, errors=None):
    kit_p = RUN / "kit.json"
    kit = json.loads(kit_p.read_text(encoding="utf-8"))
    global SLOT
    SLOT = kit.get("slot", "")
    base = kit.get("tags_written") or kit["tags"]                  # always start from Claude's original tags
    kit["tags_written"] = base
    if src is None:
        src, errors = collect()
    base_tags = [t.strip() for t in base.split(",") if t.strip()]
    tags, why = rank(base_tags, story_context(), src, story_context(lead_only=True))
    hts = hashtags(tags, why)
    kit["tags"] = ", ".join(tags)
    kit["hashtags"] = " ".join(hts)
    lines = kit["description"].rstrip().split("\n")
    if lines and lines[-1].startswith("#"):
        lines[-1] = kit["hashtags"]
    else:
        lines += ["", kit["hashtags"]]
    kit["description"] = "\n".join(lines)
    cap = kit.get("instagram_caption", "").rstrip().split("\n")
    if cap and cap[-1].startswith("#"):
        ig = []
        for h in hts + [ht(t) for t in tags if len(t) < 24]:
            if h.lower() not in [x.lower() for x in ig]:
                ig.append(h)
        cap[-1] = " ".join(ig[:14])
        kit["instagram_caption"] = "\n".join(cap)
    kit_p.write_text(json.dumps(kit, ensure_ascii=False, indent=1), encoding="utf-8")
    desc_p = RUN / "description.txt"
    if desc_p.exists():
        txt = desc_p.read_text(encoding="utf-8")
        head, sep, _ = txt.partition("DESCRIPTION:\n")       # build_script writes ONE line break here (2 Dec fix)
        if not sep:                                            # no marker: keep the file as it is
            head, sep = txt, ""
        head = re.sub(r"TAGS:\n.*?\n", "TAGS:\n" + kit["tags"] + "\n", head, count=1, flags=re.S)
        head = re.sub(r"\nTRENDING: .*?\n\n", "\n", head, count=1, flags=re.S)       # replace, never stack, on re-runs
        head = head.replace("\nPINNED COMMENT:", "\nTRENDING: " + " | ".join(f"{t} ({why[t]})" for t in tags[:5] if t in why)
                            + "\nHASHTAGS: " + kit["hashtags"] + "\n\nPINNED COMMENT:", 1)
        desc_p.write_text(head + sep + kit["description"], encoding="utf-8")
    report = {"sources": {k: (len(v) if isinstance(v, list) else v) for k, v in src.items()}, "errors": errors or {},
              "top_trends": [t["term"] for t in sorted(src["trends"], key=lambda x: -x["traffic"])[:15]],
              "top_news": src["news"][:10], "tags": tags, "why": {t: why.get(t, "") for t in tags}, "hashtags": hts}
    (RUN / "trends.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print("tags:", kit["tags"])
    print("hashtags:", kit["hashtags"])
    if errors:
        print("sources down (kept going):", errors)
    return report


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "refresh":
        apply()
    else:
        print(__doc__)
