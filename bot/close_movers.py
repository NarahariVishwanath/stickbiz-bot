"""The day's top Nifty 50 gainers and losers for the 4 PM Short (owner's request, 4 Dec 2026).

    python bot/close_movers.py          # dry run: which closing reports would the writer get?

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
            "brief": ("For the 'movers' board in the Sensex/Nifty close story: top 3 gainers and top 3 losers with their % "
                      "exactly as 2+ of these reports give them; voice only the biggest gainer and loser (+ the reason if "
                      "2+ reports give one)."),
            "publishers": pubs, "articles": arts}, log


if __name__ == "__main__":
    c, lg = find()
    print("\n".join(lg))
    for a in (c or {}).get("articles", []):
        print(f"[{a['publisher']}] {a['title'][:100]}")
