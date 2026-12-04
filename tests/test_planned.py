"""Offline tests for planned stories (bot/planned.py) and their checks (bot/checks.py). No network.

    python tests/test_planned.py          # prints OK per test, exit 1 on the first failure

The news search and the article pages are replaced by fakes, and checks.py runs on a sample research pack
(tests/sample_pack/) with a sample draft, so the whole planned-story path is exercised without the internet.
"""
import copy, datetime as dt, json, os, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "bot"))
import planned as P

IST = P.IST
HOL = {dt.date(2026, 12, 25): "Christmas"}
SAMPLE = ROOT / "tests" / "sample_pack"


def at(day, hh=20):
    return dt.datetime(2026, 12, day, hh, 30, tzinfo=IST)


def fake_sources(results, pages):
    """results: {query substring: [items]}, pages: {link: text}"""
    def search(q, max_age_h=36, now=None):
        out = []
        for k, v in results.items():
            if k.lower() in q.lower():
                out += [it for it in v if 0 <= (now - dt.datetime.fromisoformat(it["date"])).total_seconds() <= max_age_h * 3600]
        return out
    P.search = search
    P.open_article = lambda url: pages[url]


def item(title, pub, day, hh=10, link=None):
    return {"title": title, "publisher": pub, "date": dt.datetime(2026, 12, day, hh, tzinfo=IST).isoformat(),
            "link": link or f"https://{pub.lower().replace(' ', '')}.example/{abs(hash(title)) % 99999}"}


# ------------------------------------------------------------------ unit tests

def test_names():
    assert P.ipo_names("Matangi Rubber IPO allotment: How to check status online") == ["Matangi Rubber"]
    assert P.ipo_names("Upcoming IPO: Integris Medtech IPO opens today") == ["Integris Medtech"]
    assert P.ipo_names("SEBI IPO rules change") == []
    assert P.name_key("Acme Power Ltd") == P.name_key("Acme Power") == "acme-power"


def test_dates():
    t = ("The Acme Power IPO opens for subscription on December 3 and closes on December 5. The basis of allotment is "
         "expected on 8 December, and shares will list on NSE and BSE on December 10, 2026.")
    d = P.ipo_dates(t, dt.date(2026, 12, 4))
    assert d == {"open": dt.date(2026, 12, 3), "close": dt.date(2026, 12, 5), "allotment": dt.date(2026, 12, 8),
                 "listing": dt.date(2026, 12, 10)}, d
    t2 = "Bidding for the issue runs between Dec 30 and Jan 1. Listing is likely on Jan 6."
    d2 = P.ipo_dates(t2, dt.date(2026, 12, 29))
    assert d2["open"] == dt.date(2026, 12, 30) and d2["close"] == dt.date(2027, 1, 1) and d2["listing"] == dt.date(2027, 1, 6), d2


def test_page_stamps_not_ipo_dates():
    # 4 Dec 2026: Upstox / IndiaInfoline page stamps made Matangi Rubber 'list today (4 Dec)'; the articles said 8 Dec
    T = dt.date(2026, 12, 4)
    assert P.ipo_dates("listing date, time revealed Market News 3 min read | Updated on December 04, 2026", T) == {}
    assert P.ipo_dates("Allotment Status Check Online: Steps, GMP, Listing Expectations 4 Dec 2026", T) == {}
    assert P.ipo_dates("Listing Expectations Copy Link 4 Dec 2026 | 02:24 PM", T) == {}
    arts = [{"publisher": "Upstox", "text": "Allotment is due on December 4. Listing on December 4."},
            {"publisher": "Mint", "text": "It closed on December 3. Shares will list on December 8."}]
    dates, _ = P.vote_dates(arts, T, HOL)
    assert dates["allotment"] == T and dates["listing"] == dt.date(2026, 12, 8), dates   # never listing on allotment day


def test_vote_and_infer():
    arts = [{"publisher": "Mint", "text": "The issue opens on 3 December and closes on 5 December."},
            {"publisher": "Moneycontrol", "text": "Subscription opens on December 3 and closes on December 5."},
            {"publisher": "Blog", "text": "It closes on December 6."}]
    dates, inferred = P.vote_dates(arts, dt.date(2026, 12, 2), HOL)
    assert dates["close"] == dt.date(2026, 12, 5)                    # 2 publishers beat 1
    assert dates["allotment"] == dt.date(2026, 12, 7) and dates["listing"] == dt.date(2026, 12, 9)   # Fri close: Mon/Wed
    assert set(inferred) == {"allotment", "listing"}


def test_stage():
    d = {"open": dt.date(2026, 12, 3), "close": dt.date(2026, 12, 5), "allotment": dt.date(2026, 12, 8),
         "listing": dt.date(2026, 12, 10)}
    assert P.ipo_stage(d, dt.date(2026, 12, 3), "am", HOL) == "opens"
    assert P.ipo_stage(d, dt.date(2026, 12, 8), "am", HOL) is None          # allotment comes in the evening
    assert P.ipo_stage(d, dt.date(2026, 12, 8), "night", HOL) == "allotment"
    assert P.ipo_stage(d, dt.date(2026, 12, 10), "am", HOL) == "listing"
    assert P.ipo_stage(d, dt.date(2026, 12, 11), "pm", HOL) == "after_listing"
    assert P.ipo_stage(d, dt.date(2026, 12, 12), "pm", HOL) is None          # Saturday
    assert P.ipo_stage(d, dt.date(2026, 12, 15), "pm", HOL) is None          # 3rd trading day: done


def test_holiday():
    pages = {"https://mint.example/h": "Stock market holiday: NSE and BSE will remain closed on 25 December for Christmas. " * 8,
             "https://et.example/h": "The stock market is closed on Friday, 25 December, for Christmas; trading resumes Monday. " * 8}
    fake_sources({"holiday": [item("Stock market holiday tomorrow: NSE, BSE closed for Christmas", "Mint", 24, link="https://mint.example/h"),
                              item("Is the stock market closed tomorrow? BSE, NSE shut on Christmas", "Economic Times", 24, link="https://et.example/h")]},
                 pages)
    plans = P.holiday_plans(dt.date(2026, 12, 24), "night", at(24), [], HOL, [])
    assert len(plans) == 1 and plans[0]["key"] == "holiday:2026-12-25" and len(plans[0]["articles"]) == 2, plans
    assert "Tomorrow" in plans[0]["title_hint"] and "28 December" in plans[0]["headline"]   # resumes Monday
    assert P.holiday_plans(dt.date(2026, 12, 24), "am", at(24, 8), [], HOL, []) == []        # pm/night only
    assert P.holiday_plans(dt.date(2026, 12, 24), "night", at(24), ["Stock Market Holiday Tomorrow? 📅"], HOL, []) == []
    assert P.holiday_plans(dt.date(2026, 12, 22), "night", at(22), [], HOL, []) == []        # 23rd is a trading day


def test_fno():
    pages = {"https://a.example/f": "NSE will add 5 stocks to the F&O segment from 30 December. " * 10,
             "https://b.example/f": "Five stocks join futures and options trading on NSE from 30 December. " * 10,
             "https://c.example/f": "F&O ban list today: 3 stocks under ban. " * 10}
    fake_sources({"F&O": [item("NSE adds 5 new stocks to F&O segment", "Business Standard", 4, link="https://a.example/f"),
                          item("5 stocks enter F&O segment from Dec 30", "Mint", 4, link="https://b.example/f"),
                          item("F&O ban list: 3 stocks under ban today", "Moneycontrol", 4, link="https://c.example/f")]}, pages)
    plans = P.fno_plans(dt.date(2026, 12, 4), "pm", at(4, 15), [], HOL, [])
    assert len(plans) == 1 and {a["publisher"] for a in plans[0]["articles"]} == {"Business Standard", "Mint"}, plans


def test_ipo_end_to_end():
    txt = ("Acme Power IPO: the issue opened on 1 December and closed on 3 December. It was subscribed 42.5 times. "
           "The basis of allotment will be finalised on 4 December and the shares will list on 8 December. ") * 4
    sme = "Tiny Foods IPO on the NSE SME platform opens on 4 December and closes on 8 December. " * 8
    pages = {"https://mint.example/a": txt, "https://mc.example/a": txt.replace("Acme Power IPO:", "In the Acme Power IPO,"),
             "https://x.example/s": sme, "https://y.example/s": sme}
    fake_sources({"IPO allotment status": [item("Acme Power IPO allotment status today", "Mint", 4, 9, "https://mint.example/a"),
                                           item("Acme Power IPO: how to check allotment", "Moneycontrol", 4, 11, "https://mc.example/a")],
                  "IPO opens": [item("Tiny Foods IPO opens today", "X News", 4, link="https://x.example/s"),
                                item("Tiny Foods SME IPO opens", "Y News", 4, link="https://y.example/s")]}, pages)
    plans, log = P.find("night", at(4), recent=[])
    keys = [p["key"] for p in plans]
    assert keys == ["ipo:acme-power:allotment"], (keys, log)
    assert plans[0]["ready"] and plans[0]["dates"]["listing"] == "2026-12-08"
    assert any("Tiny Foods" in x and "SME" in x for x in log), log
    plans, log = P.find("night", at(4), recent=["Acme Power IPO Allotment Status Out? ✅"])   # already covered
    assert plans == [] and any("already covered" in x for x in log), log
    for i, p in enumerate(P.find("night", at(4))[0]):
        p["n"] = f"P{i + 1}"
        md = "\n".join(P.pack_md([p], []))
        assert "PLANNED story" in md
        assert "Kya aapko Acme Power IPO ka allotment mila?" in md


def test_advice_pages_skipped():
    fake_sources({}, {"https://g.example/p": "Acme Power IPO " * 100})
    got = P.open_many([item("Acme Power IPO prediction: should investors apply?", "GaneshaSpeaks", 4, link="https://g.example/p")])
    assert got == []


# ------------------------------------------------------------------ checks.py on the sample research pack

def run_checks(draft, research):
    with tempfile.TemporaryDirectory() as tmp:
        Path(tmp, "draft.json").write_text(json.dumps(draft, ensure_ascii=False), encoding="utf-8")
        Path(tmp, "research.json").write_text(json.dumps(research, ensure_ascii=False), encoding="utf-8")
        env = dict(os.environ, STICKBIZ_RUN=tmp, PYTHONIOENCODING="utf-8")
        r = subprocess.run([sys.executable, str(ROOT / "bot" / "checks.py")], cwd=ROOT, env=env, capture_output=True,
                           text=True, encoding="utf-8")
        res = json.loads(Path(tmp, "checks.json").read_text(encoding="utf-8"))
        return r.returncode, res["blocking"], res["warnings"]


def sample():
    return (json.loads((SAMPLE / "draft.json").read_text(encoding="utf-8")),
            json.loads((SAMPLE / "research.json").read_text(encoding="utf-8")))


def test_checks_pass():
    d, r = sample()
    code, block, warn = run_checks(d, r)
    assert code == 0 and not block, block


def test_checks_gmp_needs_caution():
    d, r = sample()
    s = d["stories"][0]
    s["cap"] = s["cap"].replace("Dhyan rahe, GMP ek unofficial number hai aur SEBI ise regulate nahi karta.", "GMP par bhi sabki nazar hai.")
    s["voice"] = s["voice"].replace("ध्यान रहे, GMP एक unofficial number है और SEBI इसे regulate नहीं करता.", "GMP पर भी सबकी नज़र है.")
    s["beats"][2]["note"] = "Traders also watch the *grey market* price."
    s["beats"][2]["head"] = ["GREY MARKET", "BUZZ"]
    s["beats"][2]["scene"]["items"][0]["label"] = "GMP"
    s["beats"][2]["at"] = "GMP par"
    code, block, _ = run_checks(d, r)
    assert code == 1 and any("without SEBI's caution" in b for b in block), block


def test_checks_apply_advice_blocked():
    d, r = sample()
    d["ask"] = {"cap": "Kya aapko IPO mein apply karna chahiye? Comment mein batao!",
                "voice": "क्या आपको IPO में apply करना चाहिए? Comment में बताओ!"}
    code, block, _ = run_checks(d, r)
    assert any("SEBI" in b and "apply" in b for b in block), block


def test_news_short_max_one_ipo():
    # 4 Dec 2026, owner: a 9 PM Short with two IPO stories had "no news" - IPO stages have their own 12:30 Short
    d, r = sample()
    d["stories"][0]["tag"], d["stories"][1]["tag"] = "ACME POWER IPO", "BETA LABS IPO"
    code, block, _ = run_checks(d, r)                          # the 12:30 "ipo" slot may have several IPO stories
    assert not any("IPO stories" in b for b in block), block
    r["slot"] = "night"
    code, block, _ = run_checks(d, r)
    assert any("News Short with 2 IPO stories" in b for b in block), block


def test_checks_planned_stage_may_repeat():
    d, r = sample()
    r["recent"] = [{"title": "Acme Power IPO Opens Today: Price Band and Dates 📅", "published": "2026-12-04T02:30"},
                   {"title": "Acme Power IPO Day 3: Subscribed 42.5 Times 🔥", "published": "2026-12-03T15:30"},
                   {"title": "Sensex News Today 📈", "published": "2026-12-03T10:30"}]
    d["stories"][0]["tag"] = "ACME POWER IPO"
    code, block, _ = run_checks(d, r)
    assert not any("[repeat]" in b for b in block), block                  # planned stage = new fact
    d2 = copy.deepcopy(d)
    d2["stories"][0].pop("planned")
    code, block, warn = run_checks(d2, r)
    assert any("[repeat]" in b for b in block), block
    assert any("[planned]" in w for w in warn), warn                       # pack had a planned lead, draft ignored it
    d3 = copy.deepcopy(d)
    d3["stories"][0]["planned"] = "ipo:made-up:listing"
    code, block, _ = run_checks(d3, r)
    assert any("not a ready planned story" in b for b in block), block


def test_movers_board():
    # 4 Dec 2026, owner: top gainers/losers at the close, own 4:30 PM "movers" Short; each row = name + % in 2+ publishers
    d, r = sample()
    r["slot"] = "movers"
    code, block, warn = run_checks(d, r)
    assert any("needs the gainers/losers board" in x for x in block), block
    text = ("Sensex and Nifty closed higher on Friday, December 4. Among the top gainers, Axis Bank rose 3.50% and HCL "
            "Technologies gained 2.96%, Kotak Mahindra Bank added 2.10%. UltraTech Cement was the top loser, down 2.90 per "
            "cent, while Bajaj Finance fell 2.80% and Trent slipped 1.15%.")
    r["stories"].append({"n": "M1", "segment": "market close movers", "headline": "x", "brief": "", "publishers": ["Mint", "Moneycontrol"],
                         "articles": [{"publisher": "Mint", "title": "Closing bell", "link": "https://mint.example/close", "text": text},
                                      {"publisher": "Moneycontrol", "title": "Closing bell", "link": "https://mc.example/close", "text": text}]})
    board = {"type": "movers", "label": "NIFTY 50 TODAY",
             "gainers": [{"name": "Axis Bank", "pct": "3.50"}, {"name": "HCL Technologies", "pct": "2.96"}, {"name": "Kotak Mahindra Bank", "pct": "2.10"}],
             "losers": [{"name": "UltraTech Cement", "pct": "2.90"}, {"name": "Bajaj Finance", "pct": "2.80"}, {"name": "Trent", "pct": "1.15"}]}
    s0 = d["stories"][0]
    b = copy.deepcopy(s0["beats"][-1]); b["scene"] = board
    s0["beats"].append(b)
    s0["sources"] = list(s0.get("sources", [])) + [{"publisher": "Mint", "link": "https://mint.example/close"}, {"publisher": "Moneycontrol", "link": "https://mc.example/close"}]
    code, block, warn = run_checks(d, r)
    assert not [x for x in block if "board" in x], block
    board["gainers"][0]["pct"] = "3.60"
    code, block, warn = run_checks(d, r)
    assert any("Axis Bank 3.6%" in x for x in block), block
    for other in ("pm", "night"):
        r["slot"] = other
        code, block, warn = run_checks(d, r)
        assert any("only for the 4:30 PM movers" in x for x in block), block


if __name__ == "__main__":
    fails = 0
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print("OK  ", name)
            except Exception as e:
                fails += 1
                print("FAIL", name, "-", repr(e)[:1500])
    sys.exit(1 if fails else 0)
