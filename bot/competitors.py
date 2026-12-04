"""Competitor dashboard: daily public stats for the channels in data/competitors.json, straight from YouTube.

    python bot/competitors.py fetch  <stats_dir>    # YouTube Data API -> <dir>/history.json, latest.json, index.html
    python bot/competitors.py render <stats_dir>    # rebuild index.html from the saved json (no network)
    python bot/competitors.py sample <stats_dir>    # 30 days of made-up data, to check the page offline
    python bot/competitors.py notify <stats_dir>    # ntfy message: your subscribers, today's movers, top Short + page link

Free: uses the bot's own YouTube login (YT_CLIENT_ID / YT_CLIENT_SECRET / YT_REFRESH_TOKEN; its youtube.force-ssl scope
can read public data) or a YT_API_KEY if one is set. About 3 API units per channel a day, out of 10,000 free units
(each Short upload uses ~1,600). No vidIQ credits. competitors.yml runs it every night and pushes the files to the
"stats" branch, which GitHub Pages serves as the dashboard.

What YouTube gives for any public channel: subscribers (rounded by YouTube to 3 significant figures, e.g. 60,300),
total views, video count, and per video: views, likes (unless the creator hides them) and comments.
"""
import datetime as dt, json, os, random, sys, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).parent.parent
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
API = "https://www.googleapis.com/youtube/v3/"
RECENT = 20                     # latest uploads read per channel


def cfg():
    return json.loads((ROOT / "data" / "competitors.json").read_text(encoding="utf-8"))


def api(path, auth, **params):
    if auth.get("key"):
        params["key"] = auth["key"]
    req = urllib.request.Request(API + path + "?" + urllib.parse.urlencode(params))
    if auth.get("token"):
        req.add_header("Authorization", "Bearer " + auth["token"])
    return json.loads(urllib.request.urlopen(req, timeout=30).read())


def auth():
    if os.environ.get("YT_API_KEY"):
        return {"key": os.environ["YT_API_KEY"].strip()}
    from upload_youtube import token
    return {"token": token()}


def seconds(iso):
    """ISO 8601 duration (PT1M4S) -> seconds."""
    import re
    m = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    if not m:
        return None
    d, h, mi, s = (int(x or 0) for x in m.groups())
    return d * 86400 + h * 3600 + mi * 60 + s


def fetch(ids):
    a = auth()
    chans = {}
    for c in api("channels", a, part="snippet,statistics,contentDetails", id=",".join(ids), maxResults=50).get("items", []):
        st = c["statistics"]
        chans[c["id"]] = {"title": c["snippet"]["title"], "handle": c["snippet"].get("customUrl", ""),
                          "subs": None if st.get("hiddenSubscriberCount") else int(st.get("subscriberCount", 0)),
                          "views": int(st.get("viewCount", 0)), "videos": int(st.get("videoCount", 0)),
                          "uploads": c["contentDetails"]["relatedPlaylists"]["uploads"], "recent": []}
    for cid, c in chans.items():
        try:
            items = api("playlistItems", a, part="contentDetails", playlistId=c.pop("uploads"), maxResults=RECENT).get("items", [])
            vids = [i["contentDetails"]["videoId"] for i in items]
            if not vids:
                continue
            for v in api("videos", a, part="snippet,statistics,contentDetails", id=",".join(vids)).get("items", []):
                st = v.get("statistics", {})
                c["recent"].append({"id": v["id"], "title": v["snippet"]["title"], "published": v["snippet"]["publishedAt"],
                                    "tags": v["snippet"].get("tags", [])[:30],
                                    "description": (v["snippet"].get("description") or "")[:400],
                                    "seconds": seconds(v["contentDetails"].get("duration")),
                                    "views": int(st.get("viewCount", 0)),
                                    "likes": int(st["likeCount"]) if "likeCount" in st else None,
                                    "comments": int(st["commentCount"]) if "commentCount" in st else None})
        except Exception as e:                     # one channel failing never loses the others
            print(f"{cid}: recent videos skipped: {e}", flush=True)
            c.pop("uploads", None)
    return chans


def save(stats, chans, now):
    stats.mkdir(parents=True, exist_ok=True)
    hp = stats / "history.json"
    hist = json.loads(hp.read_text(encoding="utf-8")) if hp.exists() else {"days": {}}
    hist["days"][now.date().isoformat()] = {cid: {k: c[k] for k in ("subs", "views", "videos")} for cid, c in chans.items()}
    hp.write_text(json.dumps(hist, separators=(",", ":")), encoding="utf-8")
    (stats / "latest.json").write_text(json.dumps({"updated": now.isoformat(timespec="minutes"), "channels": chans},
                                                  ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def render(stats):
    c = cfg()
    hist = json.loads((stats / "history.json").read_text(encoding="utf-8"))
    latest = json.loads((stats / "latest.json").read_text(encoding="utf-8"))
    data = {"own": c["own"], "order": [x["id"] for x in c["channels"]], "names": {x["id"]: x["name"] for x in c["channels"]},
            "history": hist["days"], "latest": latest}
    page = (ROOT / "bot" / "competitors_page.html").read_text(encoding="utf-8")
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    (stats / "index.html").write_text(page.replace("/*__DATA__*/null", payload), encoding="utf-8")
    print(f"dashboard: {stats / 'index.html'} ({len(hist['days'])} days, {len(latest['channels'])} channels)")


def sample(stats):
    """30 days of made-up numbers (shaped like the 4 Dec vidIQ figures) to check the page without the API."""
    rnd = random.Random(7)
    base = {"UC-2Fw_IjceIB0hLv2XP8DAQ": (121, 9014, 46, 200), "UCGd0RyKuRDKjPr9uuCeNNZw": (9170, 4137933, 2286, 1100),
            "UCzFcmsnTenuIb1gjQzZcuzA": (60300, 7756962, 1993, 30000), "UCDcczYyyxZmGn-6GOQo5QRA": (3110, 998105, 1161, 900),
            "UCbbN5YRyp67tnhMnuSpvz9A": (26500, 6915261, 1125, 8000), "UCZ0foMJ0Tscr-iFVSHRy9Og": (22900, 12174586, 2477, 2500),
            "UCxkC6BPNhzk3kA3UoUmeKgA": (802, 710406, 138, 5000), "UCVZPjaBx2O4gOwT6d5_nXew": (58900, 2796197, 234, 6000)}
    now = dt.datetime(2026, 12, 4, 23, 0, tzinfo=IST)
    hist = {"days": {}}
    for k in range(30, -1, -1):
        day = (now - dt.timedelta(days=k)).date().isoformat()
        hist["days"][day] = {cid: {"subs": int(s * (1 - k * g)), "views": int(v * (1 - k * 0.004)), "videos": n - k // 3}
                             for (cid, (s, v, n, _)), g in zip(base.items(), [0.02, 0.006, 0.001, 0.0015, 0.0003, 0, 0.0025, 0.0001])}
    stats.mkdir(parents=True, exist_ok=True)
    (stats / "history.json").write_text(json.dumps(hist), encoding="utf-8")
    chans = {}
    for cid, (s, v, n, avg) in base.items():
        rec = []
        for i in range(RECENT):
            pub = now - dt.timedelta(hours=8 * i + rnd.randint(0, 6))
            views = int(avg * rnd.uniform(0.2, 2.5))
            rec.append({"id": f"sample{cid[-4:]}{i}", "title": f"Sample Short {i + 1} of {cid[-4:]}", "published": pub.isoformat(),
                        "tags": rnd.sample(["ipo gmp today", "ipo allotment status", "share market news", "stock market",
                                            "nifty today", "sensex today", "ipo review", "upcoming ipo", "sebi"], 4),
                        "description": f"Sample description line for Short {i + 1}. Not investment advice.",
                        "seconds": rnd.choice([20, 35, 45, 58, 150, 600]), "views": views,
                        "likes": None if cid in ("UCGd0RyKuRDKjPr9uuCeNNZw", "UCDcczYyyxZmGn-6GOQo5QRA") else int(views * 0.022),
                        "comments": int(views * 0.002)})
        chans[cid] = {"title": cfg()["channels"][list(base).index(cid)]["name"], "handle": "", "subs": s, "views": v, "videos": n, "recent": rec}
    (stats / "latest.json").write_text(json.dumps({"updated": now.isoformat(timespec="minutes"), "channels": chans}), encoding="utf-8")


def page_url():
    """GitHub Pages address of the dashboard, from the repo the workflow runs in (owner/repo)."""
    repo = os.environ.get("GITHUB_REPOSITORY", "naraharivishwanath/stickbiz-bot")
    owner, name = repo.split("/", 1)
    return f"https://{owner.lower()}.github.io/{name}/"


def summary(stats, now=None):
    """Short phone message after the nightly refresh: your subscribers, today's biggest gainers, the top Short."""
    c = cfg()
    names = {x["id"]: x["name"] for x in c["channels"]}
    hist = json.loads((stats / "history.json").read_text(encoding="utf-8"))["days"]
    latest = json.loads((stats / "latest.json").read_text(encoding="utf-8"))
    chans = latest["channels"]
    now = now or dt.datetime.fromisoformat(latest["updated"])
    days = sorted(hist)
    today, prev = hist[days[-1]], (hist[days[-2]] if len(days) > 1 else None)
    def delta(cid):
        a, b = (prev or {}).get(cid, {}).get("subs"), today.get(cid, {}).get("subs")
        return b - a if a is not None and b is not None else None
    sign = lambda n: f"+{n:,}" if n > 0 else f"{n:,}"
    own = c["own"]
    lines = []
    if own in today:
        d = delta(own)
        lines.append(f"You: {today[own]['subs']:,} subscribers" + (f" ({sign(d)} since yesterday)" if d is not None else " (first day tracked)"))
    gains = sorted(((delta(cid), cid) for cid in today if cid != own and delta(cid)), reverse=True)
    if gains:
        lines.append("Moves: " + " · ".join(f"{names.get(cid, cid)} {sign(d)}" for d, cid in gains[:3]))
    elif prev:
        lines.append("Competitors: no subscriber change today (YouTube rounds big counts)")

    def shorts(cid, hours):
        out = []
        for v in chans.get(cid, {}).get("recent", []):
            age = (now - dt.datetime.fromisoformat(v["published"].replace("Z", "+00:00"))).total_seconds() / 3600
            if v.get("seconds") is not None and v["seconds"] <= 180 and 0 <= age <= hours:
                out.append((v["views"], v, cid))
        return out
    for hours, label in ((24, "today"), (24 * 7, "this week")):
        pool = sorted([x for cid in chans if cid != own for x in shorts(cid, hours)], key=lambda x: -x[0])
        if pool:
            views, v, cid = pool[0]
            lines.append(f"Top Short {label}: \"{v['title'][:70]}\" ({names.get(cid, cid)}, {views:,} views)")
            break
    mine = sorted(shorts(own, 24), key=lambda x: -x[0])
    if mine:
        lines.append(f"Your best Short today: {mine[0][0]:,} views")
    lines.append("Tap to open the dashboard")
    return "\n".join(lines)


def main():
    cmd, stats = sys.argv[1], Path(sys.argv[2] if len(sys.argv) > 2 else ROOT / "stats")
    sys.path.insert(0, str(Path(__file__).parent))
    if cmd == "fetch":
        ids = [x["id"] for x in cfg()["channels"]]
        chans = fetch(ids)
        missing = [i for i in ids if i not in chans]
        if missing:
            print("not found on YouTube:", missing, flush=True)
        save(stats, chans, dt.datetime.now(IST))
    elif cmd == "notify":
        import notify
        msg = summary(stats)
        print(msg)
        notify.send("📊 Competitor Tracker updated", msg, click=page_url(), tags="bar_chart")
        return
    elif cmd == "sample":
        sample(stats)
    render(stats)


if __name__ == "__main__":
    main()
