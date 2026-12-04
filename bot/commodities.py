"""Research for the 5:30 PM commodity Short (slot "commodity", owner's request 4 Dec 2026: "commodity markets, most
moved, reason and any news regarding it").

    python bot/commodities.py            # dry run: today's movers + the candidates the writer would get

1. Movers: free Yahoo Finance chart data for the global benchmarks (gold, silver, WTI and Brent crude, natural gas,
   copper, aluminium) + the rupee. The % move = the latest price against the previous day's close. This is only a
   TRIGGER that ranks which commodity leads: the global futures are in dollars and trade in another time zone, so the
   numbers said in the Short (MCX prices in ₹, % moves, reasons) must come from 2+ publishers' articles, as always.
2. News: Bing News RSS (India) for each of the top movers ("gold price today MCX", ...) and for the commodity market in
   general (OPEC, MCX, metals, agri). Articles opened one per publisher (bot/planned.py helpers), advice pages skipped.
-> (candidates, movers, log). Each candidate has the research-pack story shape: n, segment, headline, brief, articles.
"""
import datetime as dt, json, re, sys, urllib.request
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import planned as P

IST = P.IST
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"

# symbol, name, unit, Indian search words (MCX names), must-match regex for the article text, icon
COMMODITIES = [
    ("GC=F", "Gold", "$/oz", "gold price today MCX", r"\bgold\b", "coin"),
    ("SI=F", "Silver", "$/oz", "silver price today MCX", r"\bsilver\b", "gem_stone"),
    ("CL=F", "Crude oil (WTI)", "$/bbl", "crude oil price today MCX", r"\bcrude\b", "oil_drum"),
    ("BZ=F", "Brent crude", "$/bbl", "Brent crude oil price today", r"\bbrent\b", "oil_drum"),
    ("NG=F", "Natural gas", "$/mmBtu", "natural gas price today MCX", r"natural gas", "fire"),
    ("HG=F", "Copper", "$/lb", "copper price today MCX", r"\bcopper\b", "brick"),
    ("ALI=F", "Aluminium", "$/t", "aluminium price today MCX", r"\balumin(i)?um\b", "brick"),
]
RUPEE = ("INR=X", "Rupee vs dollar", "₹/$")
GENERAL_QUERIES = ["commodity market today MCX", "OPEC oil output", "gold silver prices news India",
                   "base metals prices today", "agri commodity prices India NCDEX"]
TOP = 3                 # how many movers get their own candidate


def quote(sym):
    """-> (last, previous close, % change) from Yahoo's chart API; previous close = the last full daily close."""
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range=5d&interval=1d"
    r = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=15))
    res = r["chart"]["result"][0]
    last = res["meta"]["regularMarketPrice"]
    closes = [c for c in res["indicators"]["quote"][0]["close"] if c is not None]
    when = dt.datetime.fromtimestamp(res["meta"]["regularMarketTime"], IST)
    # today's (still open) bar is the last close entry when it is from today; the previous close is the one before it
    prev = closes[-2] if len(closes) >= 2 and when.date() == dt.datetime.fromtimestamp(res["timestamp"][-1], IST).date() else closes[-1]
    return last, prev, (last / prev - 1) * 100, when


def movers(log):
    out = []
    for sym, name, unit, q, rx, icon in COMMODITIES + [RUPEE + ("", "", "")]:
        try:
            last, prev, pct, when = quote(sym)
            out.append({"symbol": sym, "name": name, "unit": unit, "last": round(last, 3), "prev_close": round(prev, 3),
                        "pct": round(pct, 2), "as_of": f"{when:%d %b %H:%M} IST", "query": q, "must": rx, "icon": icon})
        except Exception as e:                       # one quote failing never blocks the slot
            log.append(f"price {sym} failed: {e}")
    return out


def find(now=None):
    now = now or dt.datetime.now(IST)
    log = []
    mv = movers(log)
    # 4 Dec 2026 dry run: the global gold price was +0.2% at night while Indian outlets led with "MCX gold down ₹3,500,
    # silver crashes 5.6%" from earlier in the day. So the rank = global % move + how many Indian publishers cover it.
    for m in mv:
        if m["symbol"] == RUPEE[0]:
            continue
        m["items"] = P.multi_search([m["query"], m["name"].split(" (")[0] + " prices news"], 18, now)   # +9 h Bing slack = ~27 h
        m["news_pubs"] = len({P.publisher(it["publisher"]) for it in m["items"] if re.search(m["must"], it["title"], re.I)})
        m["rank"] = round(abs(m["pct"]) + 0.5 * min(m["news_pubs"], 8), 2)
    ranked = sorted([m for m in mv if m["symbol"] != RUPEE[0]], key=lambda m: -m["rank"])
    cands, used = [], set()
    for m in ranked:
        if len(cands) >= TOP:
            break
        if m["name"] == "Brent crude" and "Crude oil (WTI)" in used:     # one oil story is enough
            continue
        if m["name"] == "Crude oil (WTI)" and "Brent crude" in used:
            continue
        items = m.pop("items")
        arts = P.open_many(items, must=m["must"], limit=5)
        pubs = sorted({P.publisher(a["publisher"]) for a in arts})
        used.add(m["name"])
        direction = "up" if m["pct"] > 0 else "down"
        cands.append({"n": f"C{len(cands) + 1}", "segment": "commodity", "score": m["rank"], "mark": "MOVER",
                      "headline": (f"{m['name']}: global benchmark {direction} {abs(m['pct']):.1f}% ({m['as_of']}), "
                                   f"{m['news_pubs']} Indian publishers covering it today"),
                      "brief": (f"Trigger only: {m['name']} {m['last']} {m['unit']} vs {m['prev_close']} previous close "
                                f"({m['pct']:+.2f}%). Say the MCX price/move in ₹ and the REASON exactly as 2+ publishers "
                                f"report it. Icon: {m['icon']}."),
                      "publishers": pubs, "articles": arts, "mover": m})
        if len(pubs) < 2:
            log.append(f"{m['name']}: only {len(pubs)} publisher(s) opened - not usable unless 2+")
    items = P.multi_search(GENERAL_QUERIES, 15, now)          # +9 h Bing slack = ~24 h
    items = [it for it in items if not any(re.search(c["mover"]["must"], it["title"], re.I) for c in cands)]
    arts = P.open_many(items, must=r"commodit|crude|gold|silver|metal|OPEC|MCX|NCDEX|wheat|sugar|cotton|edible oil", limit=6)
    cands.append({"n": f"C{len(cands) + 1}", "segment": "commodity news", "score": None, "mark": "NEWS",
                  "headline": "Other commodity news today (pick one with 2+ publishers if it is bigger than a mover)",
                  "brief": "OPEC, government duties, MCX/NCDEX rules, agri prices, metals - only what 2+ publishers report.",
                  "publishers": sorted({P.publisher(a["publisher"]) for a in arts}), "articles": arts})
    return cands, mv, log


def pack_md(movers_, log):
    md = ["## 🛢️ Commodity movers today (global benchmarks - a TRIGGER for which commodity leads, NOT facts to say)", "",
          "| Commodity | Last | Previous close | Global move | Indian publishers today |", "|---|---|---|---|---|"]
    for m in sorted(movers_, key=lambda m: -m.get("rank", 0)):
        md.append(f"| {m['name']} | {m['last']} {m['unit']} | {m['prev_close']} | {m['pct']:+.2f}% | {m.get('news_pubs', '-')} |")
    md += ["", "Lead with the commodity that moved most in India today (the MCX move the articles report) and has 2+ "
           "publishers' articles (candidates C1, C2...). The global move can differ from the MCX move (other time "
           "zone, rupee): say the MCX figures in ₹ from the articles. Every price, % move and reason you say must be "
           "in 2+ publishers' texts.", ""]
    if log:
        md += ["<details><summary>Commodity tracker</summary>", ""] + [f"- {x}" for x in log] + ["", "</details>", ""]
    return md


if __name__ == "__main__":
    c, m, lg = find()
    print("\n".join(pack_md(m, lg)))
    for x in c:
        print(f"{x['n']} {x['headline']} - publishers {x['publishers']}")
        for a in x["articles"]:
            print(f"   [{a['publisher']}] {a['title'][:90]}")
