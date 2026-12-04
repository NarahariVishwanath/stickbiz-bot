"""Offline test of the competitor dashboard (bot/competitors.py): fake YouTube API answers -> fetch, save 2 days, render.

    python tests/test_competitors.py
"""
import datetime as dt, json, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "bot"))
import competitors as C

IDS = [x["id"] for x in C.cfg()["channels"]]


def fake_api(path, auth, **p):
    if path == "channels":
        return {"items": [{"id": i, "snippet": {"title": f"Channel {k}"}, "contentDetails": {"relatedPlaylists": {"uploads": "UU" + i[2:]}},
                           "statistics": {"subscriberCount": str(1000 * (k + 1)), "viewCount": "5000", "videoCount": "10",
                                          "hiddenSubscriberCount": False}} for k, i in enumerate(p["id"].split(","))]}
    if path == "playlistItems":
        if p["playlistId"] == "UU" + IDS[2][2:]:
            raise OSError("playlist down")           # one channel failing must not lose the others
        return {"items": [{"contentDetails": {"videoId": f"v{n}"}} for n in range(3)]}
    if path == "videos":
        return {"items": [{"id": v, "snippet": {"title": "Short " + v, "publishedAt": "2026-12-04T10:00:00Z"},
                           "contentDetails": {"duration": "PT45S"},
                           "statistics": {"viewCount": "900", "commentCount": "2", **({"likeCount": "20"} if v != "v0" else {})}}
                          for v in p["id"].split(",")]}
    raise AssertionError(path)


def main():
    C.api, C.auth = fake_api, lambda: {"token": "x"}
    with tempfile.TemporaryDirectory() as tmp:
        stats = Path(tmp)
        for day in (3, 4):
            chans = C.fetch(IDS)
            C.save(stats, chans, dt.datetime(2026, 12, day, 23, 0, tzinfo=C.IST))
        C.render(stats)
        hist = json.loads((stats / "history.json").read_text(encoding="utf-8"))
        latest = json.loads((stats / "latest.json").read_text(encoding="utf-8"))
        assert sorted(hist["days"]) == ["2026-12-03", "2026-12-04"], hist["days"].keys()
        assert len(latest["channels"]) == len(IDS)
        assert latest["channels"][IDS[2]]["recent"] == [] and len(latest["channels"][IDS[0]]["recent"]) == 3
        v0 = latest["channels"][IDS[0]]["recent"][0]
        assert v0["seconds"] == 45 and v0["likes"] is None and v0["views"] == 900
        page = (stats / "index.html").read_text(encoding="utf-8")
        assert "/*__DATA__*/null" not in page and '"own":"UC-2Fw_IjceIB0hLv2XP8DAQ"' in page
        msg = C.summary(stats, dt.datetime(2026, 12, 4, 23, 0, tzinfo=C.IST))
        assert msg.startswith("You: 1,000 subscribers (0 since yesterday)") and "Tap to open" in msg, msg
        assert "Top Short today" in msg and "no subscriber change" in msg, msg
        assert C.page_url().endswith(".github.io/stickbiz-bot/")
    print("OK   competitors fetch/save/render")


def ideas_and_tags():
    import competitor_ideas as CI, trend_tags as TT
    now = dt.datetime(2026, 12, 4, 20, 0, tzinfo=C.IST)
    v = lambda i, title, views, tags, hours=10, sec=40: {"id": i, "title": title, "published": (now - dt.timedelta(hours=hours)).isoformat(),
                                                        "seconds": sec, "views": views, "likes": None, "comments": 1, "tags": tags,
                                                        "description": "\n\nMatangi Rubber allotment explained in 30 seconds.\nMore"}
    chans = {IDS[0]: {"title": "us", "recent": [v("own", "Our Short", 99999, ["own tag"])]},
             IDS[1]: {"title": "Vizu", "recent": [v("a", "Matangi Rubber IPO allotment status", 5000, ["matangi rubber ipo", "ipo allotment status", "cricket live"]),
                                                  v("b", "Old Short", 9000, ["old tag"], hours=24 * 9),
                                                  v("c", "Long video", 9000, ["long tag"], sec=600)]},
             IDS[2]: {"title": "StockBox", "recent": [v("d", "Matangi Rubber IPO review", 20000, ["matangi rubber ipo", "ipo review"])]}}
    d = CI.collect(now, chans)
    assert [x["id"] for x in d["top"]] == ["d", "a"], d["top"]                # own, old and long videos left out
    assert d["tags"][0]["tag"] == "matangi rubber ipo" and d["tags"][0]["views"] == 25000
    assert d["top"][1]["opening"] == "Matangi Rubber allotment explained in 30 seconds."
    md = "\n".join(CI.pack_md(d))
    assert "IDEAS ONLY" in md and "matangi rubber ipo (25,000)" in md
    src = {"trends": [], "news": [], "youtube": [], "competitors": [{"title": x["title"], "tags": x["tags"], "views": x["views"]} for x in d["top"]]}
    tags, why = TT.rank(["matangi rubber ipo allotment", "stickbiz brief"], "Matangi Rubber IPO allotment status out MATANGI RUBBER", src)
    assert "matangi rubber ipo" in tags and "ipo allotment status" in tags, tags
    assert "cricket live" not in tags and "ipo review" not in tags, tags        # not about our story -> never added
    assert "competitors" in why["matangi rubber ipo"] and tags[-1] == "stickbiz brief"
    src["competitors"].append({"title": "x", "tags": ["matangi rubber ipo apply or avoid", "matangi rubber ipo listing gain"], "views": 99999})
    tags, _ = TT.rank(["matangi rubber ipo allotment", "stickbiz brief"], "Matangi Rubber IPO allotment status out", src)
    assert not any("apply" in t or "listing gain" in t for t in tags), tags   # advice tags never added (SEBI)
    print("OK   competitor ideas + tags (60% rule)")


def title_copy_check():
    import subprocess, os
    d = json.loads((ROOT / "tests" / "sample_pack" / "draft.json").read_text(encoding="utf-8"))
    r = json.loads((ROOT / "tests" / "sample_pack" / "research.json").read_text(encoding="utf-8"))
    r["competitor_titles"] = ["Stock Market Holiday Tomorrow | NSE BSE closed",          # shared phrase: fine
                              "Acme Power IPO Allotment Status Out! How to Check"]        # near-copy of our title 1
    with tempfile.TemporaryDirectory() as tmp:
        Path(tmp, "draft.json").write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
        Path(tmp, "research.json").write_text(json.dumps(r, ensure_ascii=False), encoding="utf-8")
        subprocess.run([sys.executable, str(ROOT / "bot" / "checks.py")], cwd=ROOT, capture_output=True,
                       env=dict(os.environ, STICKBIZ_RUN=tmp, PYTHONIOENCODING="utf-8"))
        block = json.loads(Path(tmp, "checks.json").read_text(encoding="utf-8"))["blocking"]
    assert len([b for b in block if "near-copy of a competitor" in b]) == 1, block
    print("OK   competitor title near-copy blocked, shared search phrase allowed")


if __name__ == "__main__":
    main()
    ideas_and_tags()
    title_copy_check()
