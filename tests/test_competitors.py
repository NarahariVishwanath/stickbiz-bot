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
    print("OK   competitors fetch/save/render")


if __name__ == "__main__":
    main()
