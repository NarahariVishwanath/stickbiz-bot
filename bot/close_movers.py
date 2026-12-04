"""The day's top Nifty 50 gainers and losers for the 4:30 PM "movers" Short (owner's request, 4 Dec 2026).

    python bot/close_movers.py [--why]  # dry run: closing reports the writer would get (+ the "why it moved" search)

Source: the publishers' closing-bell reports (Economic Times, Moneycontrol, Business Standard, Mint...), found with
Bing News RSS and opened one per publisher (bot/planned.py helpers). NSE/BSE data is licensed and their sites are not
scraped. Only reports published after 15:25 IST today count. checks.py then confirms every board row: the stock's
name and its % must sit next to each other in 2+ publishers' texts.
-> one research-pack candidate "M1" (or None when fewer than 2 publishers have a closing report yet).
"""
import datetime as dt, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import planned as P

IST = P.IST
QUERIES = ["Nifty top gainers losers today", "Sensex Nifty closing bell top gainers losers", "stock market closing Sensex Nifty today",
           "Sensex today top losers gainers", "share market close today Nifty 50 gainers"]
MUST = r"top gainers?|top losers?|biggest gainers?|biggest losers?|(gainers|losers) (on|in|among) the (nifty|sensex)|among the (top )?(gainers|losers)"


# opening / mid-day pieces list intraday gainers, not the close (4 Dec 2026: a "BT Opening Bell" report got in)
NOT_CLOSE_TITLE = r"opening bell|pre-?open|pre-?market|mid-?day|first trade|trade setup|ahead of|what to expect|tomorrow|prediction"
CLOSE_WORDS = r"\b(closed|ended|settled|closing bell|at close|at the close|closing)\b"


def date_words(d):
    m = P.MONTHS[d.month - 1]
    return [f"{d.day} {m}", f"{d.day} {m[:3]}", f"{m} {d.day}", f"{m[:3]} {d.day}", f"{m[:3]}. {d.day}", f"{d.day}th {m}",
            f"{d.day}st {m}", f"{d.day}nd {m}", f"{d.day}rd {m}"]


def todays_close(text, today):
    """A closing report about TODAY: close words + today's date or weekday, and not only an earlier date."""
    if not re.search(CLOSE_WORDS, text, re.I):
        return False
    low = text.lower()
    has_today = any(w.lower() in low for w in date_words(today)) or f"on {today:%A}".lower() in low
    prev = today - dt.timedelta(days=1)
    while prev.weekday() >= 5:
        prev -= dt.timedelta(days=1)
    has_prev = any(w.lower() in low for w in date_words(prev)) or f"on {prev:%A}".lower() in low
    return has_today and not (has_prev and not any(w.lower() in low for w in date_words(today)))


def find(now=None):
    now = now or dt.datetime.now(IST)
    close = dt.datetime.combine(now.date(), dt.time(15, 25), IST)
    if now < close:
        return None, ["before the market close - no closing reports yet"]
    # Bing's pubDate is unreliable (4 Dec 2026: Times Now's closing report, published 15:39 IST, was dated 6 h 53 min
    # earlier, India TV's 7 h 35 min earlier), so search ~the last day (15 h + planned.BING_SLACK_H) and decide "today's close" from the article text.
    items = [it for it in P.multi_search(QUERIES, 15, now) if not re.search(NOT_CLOSE_TITLE, it["title"], re.I)]
    arts = [a for a in P.open_many(items, must=MUST, limit=10) if todays_close(a["text"], now.date())][:6]
    pubs = sorted({P.publisher(a["publisher"]) for a in arts})
    log = [f"closing reports today: {len(items)} found, {len(arts)} opened with a gainers/losers list ({', '.join(pubs) or 'none'})"]
    if len(pubs) < 2:
        return None, log + ["fewer than 2 publishers - no gainers/losers board today"]
    return {"n": "M1", "segment": "market close movers", "score": None, "mark": "CLOSE",
            "headline": "Today's top Nifty 50 gainers and losers at the close (for the board)",
            "brief": ("Story 1 of the movers Short: the 'movers' board - top 3 gainers and top 3 losers with their CLOSING % "
                      "exactly as 2+ of these reports give them, plus how Sensex/Nifty closed (one line)."),
            "publishers": pubs, "articles": arts}, log


# Nifty 50 names (Dec 2026, a SEARCH HINT only: a stock missing here just gets no "why" search; the board rows are
# checked against the reports' text, not this list). name -> regex that finds it in an article.
NIFTY50 = {
    "Adani Enterprises": r"Adani Enterprises", "Adani Ports": r"Adani Ports", "Apollo Hospitals": r"Apollo Hospitals",
    "Asian Paints": r"Asian Paints", "Axis Bank": r"Axis Bank", "Bajaj Auto": r"Bajaj Auto",
    "Bajaj Finance": r"Bajaj Finance\b", "Bajaj Finserv": r"Bajaj Finserv", "Bharat Electronics": r"Bharat Electronics|\bBEL\b",
    "Bharti Airtel": r"Bharti Airtel|\bAirtel\b", "Cipla": r"\bCipla\b", "Coal India": r"Coal India",
    "Dr Reddy's": r"Dr\.? Reddy", "Eicher Motors": r"Eicher", "Eternal": r"\bEternal\b|\bZomato\b", "Grasim": r"Grasim",
    "HCL Technologies": r"HCL Tech", "HDFC Bank": r"HDFC Bank", "HDFC Life": r"HDFC Life", "Hindalco": r"Hindalco",
    "Hindustan Unilever": r"Hindustan Unilever|\bHUL\b", "ICICI Bank": r"ICICI Bank", "IndiGo": r"InterGlobe|\bIndiGo\b",
    "Infosys": r"Infosys", "ITC": r"\bITC\b", "Jio Financial": r"Jio Financial", "JSW Steel": r"JSW Steel",
    "Kotak Mahindra Bank": r"Kotak", "Larsen & Toubro": r"Larsen|\bL&T\b", "Mahindra & Mahindra": r"Mahindra & Mahindra|\bM&M\b",
    "Maruti Suzuki": r"Maruti", "Max Healthcare": r"Max Healthcare", "Nestle India": r"Nestl[eé]", "NTPC": r"\bNTPC\b",
    "ONGC": r"\bONGC\b", "Power Grid": r"Power Grid", "Reliance Industries": r"Reliance Industries|\bRIL\b",
    "SBI Life": r"SBI Life", "Shriram Finance": r"Shriram Finance", "State Bank of India": r"State Bank of India|\bSBI\b(?! Life)",
    "Sun Pharma": r"Sun Pharma", "Tata Consumer": r"Tata Consumer", "Tata Motors": r"Tata Motors", "Tata Steel": r"Tata Steel",
    "TCS": r"\bTCS\b|Tata Consultancy", "Tech Mahindra": r"Tech Mahindra", "Titan": r"\bTitan\b", "Trent": r"\bTrent\b",
    "UltraTech Cement": r"UltraTech", "Wipro": r"\bWipro\b",
}
PCT_NEAR = r"\d+(?:\.\d+)?\s*(?:%|per ?cent)"


def most_named(arts, top=4):
    """Nifty 50 stocks named next to a % in the most closing reports -> [(name, publishers)]."""
    seen = {}
    for a in arts:
        for name, rx in NIFTY50.items():
            if re.search(rf"(?:{rx}).{{0,90}}?{PCT_NEAR}", a["text"], re.I | re.S):
                seen.setdefault(name, set()).add(P.publisher(a["publisher"]))
    return sorted(seen.items(), key=lambda kv: -len(kv[1]))[:top]


def reasons(arts, now=None, top=4):
    """For the 4:30 PM movers Short: today's articles about WHY the most-named movers moved -> candidates R1..Rn."""
    now = now or dt.datetime.now(IST)
    out = []
    for i, (name, pubs) in enumerate(most_named(arts, top), 1):
        rx = NIFTY50[name]
        # 4 Dec 2026 dry run: Bing had only 1-2 items per stock by name, so search wider (why / stock / sector words)
        # and let open_many keep the articles whose TEXT names the stock
        items = [it for it in P.multi_search([f"{name} share price today", f"{name} shares", f"why {name} shares",
                                              f"{name} stock top gainer loser"], 15, now)
                 if not re.search(NOT_CLOSE_TITLE.replace("|tomorrow", ""), it["title"], re.I)]
        today = [w.lower() for w in date_words(now.date())] + [f"on {now:%A}".lower(), "today"]
        got = [a for a in P.open_many(items, must=rx, limit=4) if any(w in (a["title"] + " " + a["text"]).lower() for w in today)]
        got = [a for a in got if a["link"] not in {x["link"] for x in arts}]       # the closing reports are in M1 already
        out.append({"n": f"R{i}", "segment": "why it moved", "score": None, "mark": "WHY",
                    "headline": f"{name}: why did it move today? (named next to a % in {len(pubs)} closing reports)",
                    "brief": (f"Use only if 2+ publishers give the SAME reason for today's {name} move (results, order, "
                              "brokerage note, block deal, news, sector move). No reason in 2+ -> don't guess, skip it."),
                    "publishers": sorted({P.publisher(a["publisher"]) for a in got}), "articles": got})
    return out


if __name__ == "__main__":
    c, lg = find()
    print("\n".join(lg))
    for a in (c or {}).get("articles", []):
        print(f"[{a['publisher']}] {a['title'][:100]}")
    if c and "--why" in sys.argv:
        for r in reasons(c["articles"]):
            print(r["n"], r["headline"], r["publishers"])
            for a in r["articles"]:
                print(f"   [{a['publisher']}] {a['title'][:90]}")
