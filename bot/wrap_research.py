"""Research pack for the daily 5 PM market-wrap VIDEO (owner, 19 Dec 2026): today's closing-bell reports.

    python bot/wrap_research.py [--date YYYY-MM-DD]   -> run/wrap_research.md + run/wrap_research.json
                                                        (or run/nothing_planned.txt on a holiday / no reports)

Same rule as the Shorts: NSE/BSE data is licensed and their sites are not scraped. Every figure the wrap uses must sit in
2+ publishers' closing reports (bot/wrap_checks.py checks it). Reports are found with Bing News RSS (bot/planned.py) and
opened one per publisher; only reports about TODAY's close count (bot/close_movers.todays_close).
"""
import datetime as dt, json, re, sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import planned as P
import close_movers as CM

ROOT = HERE.parent
RUN = ROOT / "run"
IST = P.IST
QUERIES = ["stock market closing bell Sensex Nifty today", "Sensex Nifty close today market wrap", "Nifty closing today sectoral indices",
           "Sensex today top gainers losers close", "market wrap Nifty Sensex ends", "FII DII data today provisional",
           "Nifty Bank close today", "share market close today Nifty 50", "Sensex Nifty settle today midcap smallcap",
           "rupee closes against dollar today", "stock market today why Sensex fell rose"]
MUST = r"\b(sensex|nifty)\b"


def main():
    date = sys.argv[sys.argv.index("--date") + 1] if "--date" in sys.argv else None
    now = dt.datetime.now(IST)
    day = dt.date.fromisoformat(date) if date else now.date()
    RUN.mkdir(exist_ok=True)
    (RUN / "nothing_planned.txt").unlink(missing_ok=True)
    hol = P.holidays()
    if not P.is_trading(day, hol):
        (RUN / "nothing_planned.txt").write_text(f"{day} is not a trading day ({hol.get(day, 'weekend')}) - no market wrap.", encoding="utf-8")
        print("not a trading day"); return
    if not date and now < dt.datetime.combine(day, dt.time(15, 45), IST):
        (RUN / "nothing_planned.txt").write_text("before 3:45 PM - the closing auction (3:30-3:40) is not over yet.", encoding="utf-8")
        print("too early"); return
    ref = dt.datetime.combine(day, dt.time(23, 0), IST) if date else now
    items = [it for it in P.multi_search(QUERIES, 20 if not date else 40, ref) if not re.search(CM.NOT_CLOSE_TITLE, it["title"], re.I)]
    arts = [a for a in P.open_many(items, must=MUST, limit=14) if CM.todays_close(a["text"], day)]
    pubs = sorted({P.publisher(a["publisher"]) for a in arts})
    log = [f"closing reports for {day}: {len(items)} found, {len(arts)} opened ({', '.join(pubs) or 'none'})"]
    if len(pubs) < 2:
        (RUN / "nothing_planned.txt").write_text("\n".join(log + ["fewer than 2 publishers with today's closing report - try again later"]), encoding="utf-8")
        print("\n".join(log)); return
    pack = {"date": day.isoformat(), "weekday": f"{day:%A}", "publishers": pubs, "articles": arts,
            "next_holiday": next((f"{d.isoformat()} {n}" for d, n in sorted(hol.items()) if d > day), "")}
    (RUN / "wrap_research.json").write_text(json.dumps(pack, ensure_ascii=False, indent=1), encoding="utf-8")
    md = [f"# Closing reports for {pack['weekday']} {day:%d %b %Y} ({len(arts)} publishers: {', '.join(pubs)})", "",
          "Use ONLY figures that 2+ of these publishers state (bot/wrap_checks.py checks every number).",
          f"Next NSE holiday in data/market_holidays.json: {pack['next_holiday'] or 'none listed'}", ""]
    for i, a in enumerate(arts, 1):
        md += [f"## A{i} · {a['publisher']} — {a['title']}", a["link"], "", a["text"][:9000], ""]
    (RUN / "wrap_research.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(log))


if __name__ == "__main__":
    main()
