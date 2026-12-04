"""Planned Shorts: stories we know are coming, found before each slot's news roundup.

    python bot/planned.py [slot] [YYYY-MM-DD]     # dry run: what would this slot get? (no files written)

The vidIQ audit (4 Dec 2026) showed that Shorts answering a SEARCHED question win: "market closed tomorrow?" got
1,536 views and 22 subscribers, the F&O list changes Short was watched 74% of the way, and the closest competitor
gets most of its views from one Short per IPO stage. So three kinds of planned stories:

1. IPO stage series - mainboard IPOs (SME issues are skipped) found in the news, with their open, close, allotment
   and listing dates read from the publishers' articles (the date most publishers agree on wins). On the day of a
   stage the slot gets a "stage story": opens (+ GMP with SEBI's caution), allotment status out, listing day, and a
   follow-up on the 1st-2nd trading day after listing.
2. "Stock market holiday tomorrow?" on the last trading day before an NSE/BSE holiday (data/market_holidays.json,
   or a holiday announced in the news), pm and night slots.
3. "F&O list changes" when 2+ publishers report NSE adding or dropping stocks from the F&O segment.

Free public sources only, no login: Bing News RSS search (direct publisher links + dates) and the publishers' own
article pages. Every planned story is a normal research-pack candidate with 2+ publishers' full articles, so the
2-publisher fact rule in checks.py applies to it unchanged. Anything with fewer publishers is listed as "not ready".
A stage that one of the last 9 uploads already covered is skipped (no repeats).
"""
import concurrent.futures, datetime as dt, html, json, re, sys, urllib.parse, urllib.request
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]
MON = {m[:3].lower(): i + 1 for i, m in enumerate(MONTHS)}

# ---------------------------------------------------------------- sources (tests replace search / open_article)


# Bing's pubDate is often EARLIER than the real publish time: on 4 Dec 2026, 8 of 18 articles checked against the
# publishers' own published_time were dated exactly 8 h early (US Pacific time labelled GMT), the rest -6 h to +9 h
# off. So every age window gets this much slack (fresh articles were being dropped as "too old"); anything that must
# be TODAY is decided from the article text (close_movers.todays_close, the dates read by ipo_dates).
BING_SLACK_H = 9


def search(query, max_age_h=36, now=None):
    """Bing News RSS (India edition): [{title, link, publisher, date}] newest first, only the last max_age_h hours
    (+ BING_SLACK_H, see above). `date` is Bing's date as given - approximate."""
    now = now or dt.datetime.now(IST)
    url = "https://www.bing.com/news/search?" + urllib.parse.urlencode({"q": query, "format": "rss", "mkt": "en-IN"})
    raw = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=20).read().decode("utf-8", "replace")
    out = []
    for it in re.findall(r"(?s)<item>(.*?)</item>", raw):
        get = lambda tag: html.unescape((re.search(rf"(?s)<{tag}>(.*?)</{tag}>", it) or [None, ""])[1]).strip()
        link = get("link")
        link = urllib.parse.parse_qs(urllib.parse.urlparse(link).query).get("url", [link])[0]
        try:
            date = dt.datetime.strptime(get("pubDate"), "%a, %d %b %Y %H:%M:%S %Z").replace(tzinfo=dt.timezone.utc)
        except ValueError:
            continue
        if (now - date).total_seconds() > (max_age_h + BING_SLACK_H) * 3600:
            continue
        out.append({"title": get("title"), "link": link, "publisher": get("News:Source") or urllib.parse.urlparse(link).netloc,
                    "date": date.isoformat()})
    return sorted(out, key=lambda x: x["date"], reverse=True)


def open_article(url):
    from research import article_text
    return article_text(url)


def publisher(name):
    import factcheck_code as FC
    return FC.publisher(name)


def multi_search(queries, max_age_h, now):
    seen, out = set(), []
    for q in queries:
        try:
            items = search(q, max_age_h, now)
        except Exception as e:                       # one search failing never blocks the slot
            print(f"planned: search {q!r} failed: {e}", flush=True)
            continue
        for it in items:
            if it["link"] not in seen:
                seen.add(it["link"])
                out.append(it)
    return out


# advice/prediction pages are not news sources (SEBI): never opened
ADVICE_TITLE = r"prediction|should (you|investors|short[- ]term investors|one)\b.{0,30}(apply|subscribe|buy)|apply or (not|avoid|skip)|subscribe or (not|avoid|skip)|\bbuy or (not|sell)\b|review:"
# newsrooms first when choosing which publishers' articles to open
NEWSROOMS = ["Economic Times", "Mint", "Moneycontrol", "Business Standard", "Hindu BusinessLine", "NDTV Profit", "CNBC TV18",
             "CNBCTV18", "Financial Express", "Business Today", "India Today", "Hindustan Times", "Times of India", "News18",
             "Zee Business", "ET Now", "Reuters", "PTI", "The Hindu", "Indian Express", "Upstox", "India TV"]


def open_many(items, must=None, limit=6):
    """Open the articles, one per publisher, keep those whose text mentions `must` (a regex). -> [{publisher,title,link,text}]"""
    items = [it for it in items if not re.search(ADVICE_TITLE, it["title"], re.I)]
    rank = lambda it: next((i for i, n in enumerate(NEWSROOMS) if n.lower() in it["publisher"].lower()), len(NEWSROOMS))
    items = sorted(items, key=rank)
    def get(it):
        try:
            t = open_article(it["link"])
        except Exception:
            return None
        if len(t) < 400 or (must and not re.search(must, t, re.I)):
            return None
        return {"publisher": it["publisher"], "title": it["title"], "link": it["link"], "text": t}
    with concurrent.futures.ThreadPoolExecutor(8) as ex:
        got = [a for a in ex.map(get, items[:16]) if a]
    out, pubs = [], set()
    for a in got:
        p = publisher(a["publisher"])
        if p not in pubs:
            pubs.add(p)
            out.append(a)
    return out[:limit]


# ---------------------------------------------------------------- trading days

def holidays():
    data = json.loads((ROOT / "data" / "market_holidays.json").read_text(encoding="utf-8"))
    return {dt.date.fromisoformat(h["date"]): h["name"] for k, v in data.items() if not k.startswith("_") for h in v}


def is_trading(d, hol):
    return d.weekday() < 5 and d not in hol


def next_trading(d, hol, n=1):
    while n:
        d += dt.timedelta(days=1)
        if is_trading(d, hol):
            n -= 1
    return d


def fmt(d):
    return f"{d.day} {MONTHS[d.month - 1]}"


# ---------------------------------------------------------------- IPO names and dates

NAME_RE = re.compile(r"([A-Z][\w&.'’-]*(?:\s+(?:[A-Z0-9][\w&.'’-]*|&|and|of))*)\s+IPO\b")
NAME_DROP = {"the", "upcoming", "mainboard", "latest", "check", "today", "new", "big", "hot", "this", "next", "week", "weekly",
             "sme", "day", "live", "updates", "update", "gmp", "why", "how", "what", "should", "mega", "jumbo", "ipos", "india's",
             "indian", "top", "key", "all", "from", "about", "after", "before", "these", "two", "three", "four", "5", "allotment",
             "listing", "status", "subscription", "news", "stock", "market", "share", "shares", "breaking", "explained"}
NOT_IPO = {"nse", "bse", "sebi", "ipo", "rbi", "lic"}


def ipo_names(title):
    out = []
    for m in NAME_RE.finditer(title):
        w = m.group(1).split()
        while w and w[0].lower().strip(":") in NAME_DROP:
            w = w[1:]
        name = " ".join(w).strip(" :-")
        if len(name) >= 3 and name.lower() not in NOT_IPO:
            out.append(name)
    return out


def name_key(name):
    w = [x for x in re.findall(r"[a-z0-9&]+", name.lower()) if x not in ("ltd", "limited")]
    return "-".join(w[:2])


DATE_RES = [re.compile(r"\b(\d{1,2})(?:st|nd|rd|th)?\s+(" + "|".join(m[:3] for m in MONTHS) + r")[a-z]*\.?,?(?:\s+(20\d\d))?\b"),
            re.compile(r"\b(" + "|".join(m[:3] for m in MONTHS) + r")[a-z]*\.?\s+(\d{1,2})(?:st|nd|rd|th)?\b,?(?:\s+(20\d\d))?")]
FIELDS = [("allotment", r"allot"), ("listing", r"\blist(?:ing|ed|s)?\b|\bdebut"), ("close", r"\bclos(?:e|es|ed|ing)\b|last day|\bends?\b|conclude"),
          ("open", r"\bopen(?:s|ed|ing)?\b|subscription (?:window )?(?:starts|begins)|\blaunch")]


def find_dates(text, today):
    """[(start, end, date)] for '5 December', 'Dec 5', '5th Dec, 2026'; a missing year is the one closest to today."""
    out = []
    for k, rx in enumerate(DATE_RES):
        for m in rx.finditer(text):
            day, mon = (m.group(1), m.group(2)) if k == 0 else (m.group(2), m.group(1))
            mon, day = MON[mon[:3].lower()], int(day)
            years = [int(m.group(3))] if m.group(3) else [today.year - 1, today.year, today.year + 1]
            best = None
            for y in years:
                try:
                    d = dt.date(y, mon, day)
                except ValueError:
                    continue
                if best is None or abs((d - today).days) < abs((best - today).days):
                    best = d
            if best:
                out.append((m.start(), m.end(), best))
    return sorted(set(out))


STAMP_BEFORE = re.compile(r"(?:updated|published|posted|first published|copy link|as (?:of|on))\W*(?:on|at)?\W*$", re.I)
STAMP_AFTER = re.compile(r"\s*\|?\s*\d{1,2}:\d\d\s*(?:AM|PM|IST)?", re.I)


def ipo_dates(text, today):
    """{field: date} from one article: each date takes the keyword nearest before it in its sentence;
    'opens on 3 December and closes on 5 December', 'between Dec 3 and Dec 5' (subscription window) both work."""
    found = {}
    ds = find_dates(text, today)
    prev = None
    for s, e, d in ds:
        win = text[max(0, s - 110):s]
        win = re.split(r"(?<=[.!?])\s|\||\n", win)[-1]
        if STAMP_BEFORE.search(win) or STAMP_AFTER.match(text[e:e + 14]):
            prev = (s, e, d)
            continue                                 # a page stamp ('Updated on 4 Dec', '4 Dec 2026 | 02:24 PM'), not an IPO date
        best, pos = None, -1
        for f, rx in FIELDS:
            for m in re.finditer(rx, win, re.I):
                if m.start() > pos:
                    best, pos = f, m.start()
        if best and re.fullmatch(r"(?:\s*[A-Z][\w&'’-]*)+\s*", win[pos:].split(None, 1)[1] if len(win[pos:].split(None, 1)) > 1 else ""):
            best = None                              # 'Listing Expectations 4 Dec 2026' - a headline, not 'listing on 8 Dec'
        if prev and re.fullmatch(r"\s*(?:to|and|till|until|-|–|—)\s*", text[prev[1]:s]) and \
                re.search(r"subscri|open|bid", text[max(0, prev[0] - 110):prev[0]], re.I):
            found.setdefault("open", prev[2])        # '3 December to 5 December' after 'subscription' = the window
            best = "close"
        if best:
            found.setdefault(best, d)
        prev = (s, e, d)
    return found


def vote_dates(articles, today, hol):
    """The date most publishers agree on, per field; impossible orders dropped; missing allotment/listing inferred from the
    close date (T+1 allotment, T+3 listing) and marked as inferred - a trigger only, the facts still need 2 publishers."""
    votes = {}
    for a in articles:
        for f, d in ipo_dates(a["text"], today).items():
            votes.setdefault(f, {}).setdefault(d, set()).add(publisher(a["publisher"]))
    # Each field takes its best-voted date that fits after the fields before it: open <= close < allotment < listing
    # (listing is never on allotment day). A tie goes to the later date - early dates are the ones page stamps fake.
    dates = {}
    for f in ["open", "close", "allotment", "listing"]:
        strict = lambda g: f in ("allotment", "listing") and g != "open"
        ok = [(d, p) for d, p in votes.get(f, {}).items()
              if all(d > b if strict(g) else d >= b for g, b in dates.items())]
        if ok:
            dates[f] = max(ok, key=lambda kv: (len(kv[1]), kv[0]))[0]
    inferred = []
    if "close" in dates:
        if "allotment" not in dates:
            dates["allotment"] = next_trading(dates["close"], hol, 1); inferred.append("allotment")
        if "listing" not in dates:
            dates["listing"] = next_trading(dates["close"], hol, 3); inferred.append("listing")
    return dates, inferred


STAGE_WORDS = {"opens": r"open|subscri|gmp|apply|price band", "allotment": r"allot",
               "listing": r"list|debut", "after_listing": r"after listing|since listing|post[- ]listing|day 2|first week"}


def ipo_stage(dates, today, slot, hol):
    if dates.get("listing") == today:
        return "listing"
    if dates.get("allotment") == today and slot in ("ipo", "pm", "night"):
        return "allotment"
    if dates.get("open") == today:
        return "opens"
    lst = dates.get("listing")
    if lst and slot in ("ipo", "pm", "night") and is_trading(today, hol) and next_trading(lst, hol, 1) <= today <= next_trading(lst, hol, 2):
        return "after_listing"
    return None


def headline_stage(titles):
    """Fallback when the articles give no dates: what the last day's headlines are about."""
    t = " ".join(titles).lower()
    if re.search(r"\blist(s|ed|ing) (at|today|with)|debut|premium|discount", t) and "listing date" not in t:
        return "listing"
    if "allot" in t:
        return "allotment"
    if re.search(r"\bopens?\b|day 1\b", t):
        return "opens"
    return None


def covered(recent, name, stage_rx):
    first = re.escape(name.split()[0].lower())
    return [r for r in recent[:9] if re.search(rf"\b{first}\b", r.lower()) and re.search(stage_rx, r, re.I)]


IPO_DISCOVER = ["IPO opens for subscription", "IPO GMP today", "IPO allotment status", "IPO listing date",
                "IPO price band", "IPO shares listing premium"]
STAGE_QUERY = {"opens": "{n} IPO subscription price band GMP", "allotment": "{n} IPO allotment status",
               "listing": "{n} IPO listing share price", "after_listing": "{n} share price"}
SME_RX = r"\bSME\b|NSE Emerge|BSE SME"


def ipo_plans(today, slot, now, recent, hol, log):
    items = multi_search(IPO_DISCOVER, 24 * 10, now)
    names = {}
    for it in items:
        for n in ipo_names(it["title"]):
            k = name_key(n)
            e = names.setdefault(k, {"name": n, "items": [], "pubs": set()})
            if len(n) > len(e["name"]) and n.lower().startswith(e["name"].lower()):
                e["name"] = n
            e["items"].append(it)
            e["pubs"].add(publisher(it["publisher"]))
    plans = []
    for k, e in sorted(names.items(), key=lambda kv: -len(kv[1]["pubs"])):
        name = e["name"]
        if len(e["pubs"]) < 2:
            continue
        if any(re.search(SME_RX, it["title"]) for it in e["items"]):
            log.append(f"IPO {name}: SME issue - skipped (mainboard only)")
            continue
        first = re.escape(name.split()[0])
        arts = open_many(e["items"], must=first, limit=5)
        near_sme = sum(bool(re.search(rf"{first}.{{0,200}}({SME_RX})|({SME_RX}).{{0,200}}{first}", a["text"], re.S)) for a in arts)
        if arts and near_sme * 2 >= len(arts):
            log.append(f"IPO {name}: articles call it an SME issue - skipped (mainboard only)")
            continue
        dates, inferred = vote_dates(arts, today, hol)
        stage = ipo_stage(dates, today, slot, hol)
        if not stage:
            fresh = [it["title"] for it in e["items"] if (now - dt.datetime.fromisoformat(it["date"])).total_seconds() < (20 + BING_SLACK_H) * 3600]
            stage = headline_stage(fresh) if fresh and not dates else None
        shown = ", ".join(f"{f} {fmt(d)}{' (inferred)' if f in inferred else ''}" for f, d in sorted(dates.items(), key=lambda x: x[1]))
        if not stage:
            log.append(f"IPO {name}: tracked ({shown or 'no dates found yet'}) - no stage today")
            continue
        rep = covered(recent, name, STAGE_WORDS[stage])
        if rep:
            log.append(f"IPO {name}: {stage} already covered by {rep[0]!r} - skipped")
            continue
        stage_items = multi_search([STAGE_QUERY[stage].format(n=name)], 36, now)
        stage_items = [it for it in stage_items if re.search(first, it["title"], re.I)]
        stage_arts = open_many(stage_items, must=first)          # today's stage articles first
        if len({publisher(a["publisher"]) for a in stage_arts}) < 2:
            stage_arts = open_many(stage_items + [it for it in e["items"] if it not in stage_items], must=first)
        plans.append(ipo_plan(name, stage, dates, inferred, stage_arts))
    return plans


def ipo_plan(name, stage, dates, inferred, arts):
    d = lambda f: fmt(dates[f]) + (" (inferred, not confirmed)" if f in inferred else "") if f in dates else "?"
    a = {
        "opens": (f"{name} IPO opens for subscription today (window {d('open')} to {d('close')}).",
                  "Say: price band, lot size, issue size, the subscription window, the allotment and listing dates. "
                  "If you mention GMP, say it is an UNOFFICIAL grey-market number that SEBI does not regulate, never a "
                  "promise of listing gains.",
                  f"{name} IPO Opens Today: Price Band, Lot Size, Dates 📅",
                  f"Kya aap {name} IPO ke baare mein pehle se jaante the? Comment mein batao!"),
        "allotment": (f"{name} IPO allotment status is due today ({d('allotment')}); listing {d('listing')}.",
                      "Say: how to check the allotment status (registrar website, BSE/NSE site - exactly as the "
                      "articles say), how many times the issue was subscribed, when refunds/demat credit happen and "
                      "the listing date. GMP only with the unofficial-number caution.",
                      f"{name} IPO Allotment Status Out? ✅ How to Check",
                      f"Kya aapko {name} IPO ka allotment mila? Comment mein batao!"),
        "listing": (f"{name} shares list on the exchanges today ({d('listing')}).",
                    "Say: the listing price against the issue price (premium or discount, in % and ₹), on which exchange, "
                    "and the subscription that came before - only figures in 2+ publishers. Before 10 AM (am slot) say "
                    "it lists today and give the issue price; never predict the listing price.",
                    f"{name} IPO Listing Today: Premium or Discount? 📈",
                    f"Kya aapne {name} IPO mein apply kiya tha? Comment mein batao!"),
        "after_listing": (f"Follow-up: what happened to {name} shares after their listing on {d('listing')}.",
                          "Say: where the share is now against the issue price and the listing price, and any reason the "
                          "articles give. Report only - no view on what the share will do next.",
                          f"{name} Share Price After Listing: What Happened? 📊",
                          f"{name} ki listing ke baad ka move aapne dekha? Comment mein batao!"),
    }[stage]
    return {"key": f"ipo:{name_key(name)}:{stage}", "kind": "ipo", "stage": stage, "name": name,
            "dates": {f: v.isoformat() for f, v in dates.items()}, "inferred": inferred,
            "headline": a[0], "angle": a[1], "title_hint": a[2], "ask_hint": a[3], "articles": arts}


# ---------------------------------------------------------------- holiday tomorrow

HOLIDAY_TITLE = r"(stock market|share market|nse|bse|sensex|nifty|markets?).{0,40}(holiday|closed|shut|remain closed)|(holiday|closed).{0,40}(stock market|nse|bse)"
HOLIDAY_NOT = r"\blist\b|calendar|full list|holidays (in|for) 20\d\d|20\d\d holidays|\btoday\b"


def holiday_plans(today, slot, now, recent, hol, log):
    if slot not in ("ipo", "pm", "night") or not is_trading(today, hol):
        return []
    nxt = today + dt.timedelta(days=1)
    while nxt.weekday() >= 5:
        nxt += dt.timedelta(days=1)
    when = "tomorrow" if nxt == today + dt.timedelta(days=1) else f"on {nxt:%A}"
    year_listed = json.loads((ROOT / "data" / "market_holidays.json").read_text(encoding="utf-8")).get(str(nxt.year))
    if not year_listed:
        log.append(f"data/market_holidays.json has no {nxt.year} list yet - copy it from the NSE circular "
                   f"(holidays announced in the news are still caught)")
    name = hol.get(nxt)
    q = [f"stock market holiday {when}", f"NSE BSE closed {fmt(nxt)}", f"is stock market closed {when}"]
    if name:
        q.append(f"stock market holiday {name}")
    items = [it for it in multi_search(q, 30, now)
             if re.search(HOLIDAY_TITLE, it["title"], re.I) and not re.search(HOLIDAY_NOT, it["title"], re.I)]
    pubs = {publisher(it["publisher"]) for it in items}
    if not name and len(pubs) < 2:
        return []                                    # no holiday in the calendar and none in the news
    if not name:
        log.append(f"holiday {when}: not in data/market_holidays.json but {len(pubs)} publishers report it - add it there")
    rep = [r for r in recent[:9] if re.search(r"holiday|market closed|market band", r, re.I)]
    if rep:
        log.append(f"holiday {fmt(nxt)}: already covered by {rep[0]!r} - skipped")
        return []
    arts = open_many(items, must=r"holiday|closed|shut")
    label = f"{fmt(nxt)}{' (' + name + ')' if name else ''}"
    title_when = "Tomorrow" if when == "tomorrow" else when.split()[1]
    return [{"key": f"holiday:{nxt.isoformat()}", "kind": "holiday", "stage": "day_before", "name": name or "market holiday",
             "dates": {"holiday": nxt.isoformat()}, "inferred": [],
             "headline": f"NSE and BSE are expected to stay shut {when}, {label} - trading resumes {fmt(next_trading(today, hol))}.",
             "angle": "Answer the searched question first: is the market closed, which day, why. Then which segments are "
                      "shut (equity, F&O, currency) and whether the commodity market (MCX) trades - only as the articles say. "
                      "End the story with when trading starts again. Facts only from 2+ publishers; if they do not confirm "
                      "the holiday, do not use this story.",
             "title_hint": f"Stock Market Holiday {title_when}? 📅 NSE, BSE Closed {fmt(nxt)}",
             "ask_hint": "Kya aapko pata tha ki market band rahega? Comment mein batao!", "articles": arts}]


# ---------------------------------------------------------------- F&O list changes

FNO_TITLE = r"f&o|f&amp;o|futures (and|&) options|derivatives? segment|derivative contracts"
FNO_MOVE = r"\badd|includ|inclusion|exclu|remov|\bdrop|new stocks|\benter|entry|\bexit|out of"
FNO_NOT = r"\bban\b|mwpl|expiry|lot size"


def fno_plans(today, slot, now, recent, hol, log):
    q = ["NSE F&O segment new stocks added", "stocks excluded from F&O segment NSE", "NSE adds stocks to F&O",
         "NSE derivatives segment inclusion exclusion stocks"]
    items = [it for it in multi_search(q, 48, now) if re.search(FNO_TITLE, it["title"], re.I)
             and re.search(FNO_MOVE, it["title"], re.I) and not re.search(FNO_NOT, it["title"], re.I)]
    pubs = {publisher(it["publisher"]) for it in items}
    if len(pubs) < 2:
        if items:
            log.append(f"F&O list change: only {len(pubs)} publisher so far - not ready")
        return []
    rep = [r for r in recent[:9] if re.search(r"f&o|f&amp;o|derivative", r, re.I) and re.search(FNO_MOVE, r, re.I)]
    if rep:
        log.append(f"F&O list change: already covered by {rep[0]!r} - skipped")
        return []
    arts = open_many(items, must=r"F&O|futures|derivative")
    return [{"key": f"fno:{today.isoformat()}", "kind": "fno", "stage": "list_change", "name": "F&O list changes",
             "dates": {}, "inferred": [],
             "headline": "NSE changes the list of stocks in the F&O (futures and options) segment.",
             "angle": "Say: how many stocks are added and/or dropped, name the biggest few, from which date (or expiry) "
                      "it applies, and why (NSE's eligibility rules: market value, trading volume - only as the articles "
                      "say). Explain F&O once in simple words. Report only: no view on the stocks.",
             "title_hint": "F&O List Changes: NSE Adds New Stocks 🔄 (or ... Drops ... Stocks)",
             "ask_hint": "Kya aapka koi stock is list mein hai? Comment mein batao!", "articles": arts}]


# ---------------------------------------------------------------- all together

PRIORITY = {("holiday", "day_before"): 0, ("ipo", "listing"): 1, ("fno", "list_change"): 2, ("ipo", "allotment"): 3,
            ("ipo", "opens"): 4, ("ipo", "after_listing"): 5}


def find(slot, now=None, recent=()):
    """-> (plans, log). plans are sorted by priority; plan["ready"] = 2+ publishers' full articles were opened."""
    now = now or dt.datetime.now(IST)
    today = now.astimezone(IST).date()
    recent = [r["title"] if isinstance(r, dict) else r for r in recent]
    hol = holidays()
    plans, log = [], []
    for fn in (holiday_plans, fno_plans, ipo_plans):
        try:
            plans += fn(today, slot, now, recent, hol, log)
        except Exception as e:
            log.append(f"{fn.__name__} failed: {e}")
    for p in plans:
        p["publishers"] = sorted({publisher(a["publisher"]) for a in p["articles"]})
        p["ready"] = len(p["publishers"]) >= 2
    plans.sort(key=lambda p: (not p["ready"], PRIORITY.get((p["kind"], p["stage"]), 9)))
    return plans, log


def pack_md(plans, log):
    """The research-pack section the writer reads first."""
    ready = [p for p in plans if p["ready"]]
    md = []
    if ready:
        lead = ready[0]
        md += ["## ⭐ PLANNED story for this slot — LEAD with it (see 'Planned stories' in the rules)", "",
               f"**{lead['kind'].upper()} · {lead['stage'].replace('_', ' ')} · {lead['name']}** — candidate {lead['n']}",
               f"- What: {lead['headline']}", f"- Cover: {lead['angle']}",
               f"- Title idea (rephrase, lead story only): {lead['title_hint']}", f"- Closing question idea: {lead['ask_hint']}",
               f"- Publishers opened: {', '.join(lead['publishers'])}", ""]
        if lead.get("dates"):
            md += ["- Dates from the articles (a TRIGGER, not a fact - say a date only if 2+ publishers' texts have it): "
                   + ", ".join(f"{k} {v}{' (inferred)' if k in lead['inferred'] else ''}" for k, v in lead["dates"].items()), ""]
        for p in ready[1:]:
            md += [f"- Optional 2nd story: {p['kind']} · {p['stage']} · {p['name']} (candidate {p['n']}) — {p['headline']}"]
        md += [""] if len(ready) > 1 else []
    for p in plans:
        if not p["ready"]:
            md.append(f"- Not ready (fewer than 2 publishers, do NOT use): {p['kind']} · {p['stage']} · {p['name']}")
    if log:
        md += ["", "<details><summary>Planned-story tracker</summary>", ""] + [f"- {x}" for x in log] + ["", "</details>"]
    return md + [""] if md else []


if __name__ == "__main__":
    slot = sys.argv[1] if len(sys.argv) > 1 else "night"
    now = dt.datetime.combine(dt.date.fromisoformat(sys.argv[2]), dt.time(20, 30), IST) if len(sys.argv) > 2 else None
    plans, log = find(slot, now)
    for i, p in enumerate(plans):
        p["n"] = f"P{i + 1}"
    print("\n".join(pack_md(plans, log)) or "nothing planned for this slot")
    for p in plans:
        print(f"\n{p['n']} {p['key']} ready={p['ready']} publishers={p['publishers']} dates={p['dates']}")
        for a in p["articles"]:
            print(f"   [{a['publisher']}] {a['title'][:90]}")
