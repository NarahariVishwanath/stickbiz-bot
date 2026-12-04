"""Competitor ideas for each slot (owner, 4 Dec 2026: "take a few ideas and tags from these channels").

    python bot/competitor_ideas.py            # prints the research-pack section (needs the YouTube login or YT_API_KEY)

research.py calls collect() and writes run/competitors.json:
  - top: the tracked competitors' most-viewed Shorts of the last 7 days (title, views, likes, comments, tags,
    description opening) - what topics and title phrasing win this week;
  - tags: the tags those Shorts use, ranked by the views of the Shorts that carry them.
The writer sees them as IDEAS (topics, search phrasing), never as facts or text to copy; checks.py blocks a title that
is a near-copy of a competitor title. trend_tags.py adds at most a few of their tags, and only ones that are about our
own stories (the same 60% rule as every other hot term), so no unrelated tags (YouTube spam policy).
YouTube's API does not give another channel's spoken hook or captions, so the title + first description line is what
we can see of their hook. Channels: data/competitors.json (same list as the dashboard). ~3 API units per channel.
"""
import datetime as dt, json, os, re, sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import competitors as C

IST = C.IST


def collect(now=None, chans=None):
    """-> {"generated", "top": [...], "tags": [...]} or None when no login is available."""
    now = now or dt.datetime.now(IST)
    cfg = C.cfg()
    ids = [x["id"] for x in cfg["channels"] if x["id"] != cfg["own"]]
    names = {x["id"]: x["name"] for x in cfg["channels"]}
    if chans is None:
        if not (os.environ.get("YT_API_KEY") or os.environ.get("YT_REFRESH_TOKEN")):
            return None
        chans = C.fetch(ids)
    shorts = []
    for cid, c in chans.items():
        if cid == cfg["own"]:
            continue
        for v in c.get("recent", []):
            age = (now - dt.datetime.fromisoformat(v["published"].replace("Z", "+00:00"))).total_seconds() / 86400
            if v.get("seconds") is not None and v["seconds"] <= 180 and 0 <= age <= 7:
                first = next((l.strip() for l in (v.get("description") or "").splitlines() if l.strip()), "")
                shorts.append({"channel": names.get(cid, c.get("title", cid)), "title": v["title"], "views": v["views"],
                               "likes": v.get("likes"), "comments": v.get("comments"), "age_days": round(age, 1),
                               "tags": v.get("tags", []), "opening": first[:160], "id": v["id"]})
    shorts.sort(key=lambda v: -v["views"])
    agg = {}
    for v in shorts:
        for t in {t.lower().strip() for t in v["tags"] if t.strip()}:
            a = agg.setdefault(t, {"tag": t, "views": 0, "shorts": 0, "channels": set()})
            a["views"] += v["views"]; a["shorts"] += 1; a["channels"].add(v["channel"])
    tags = sorted(agg.values(), key=lambda a: -a["views"])[:40]
    for a in tags:
        a["channels"] = sorted(a["channels"])
    return {"generated": now.isoformat(timespec="minutes"), "top": shorts[:12], "all_titles": [v["title"] for v in shorts],
            "tags": tags}


def pack_md(data):
    if not data or not data["top"]:
        return []
    md = ["## Competitors' best Shorts this week — IDEAS ONLY (YouTube titles, not facts; never copy)", "",
          "What is winning on channels like ours (views in the last 7 days). Use it to choose which of TODAY's verified "
          "stories people want and how they search for it (e.g. '<IPO> allotment status', 'share price news today'). "
          "Never copy a title or a line, never take a number from here (facts only from the articles below), and never "
          "use their advice styles ('apply or avoid', 'best stocks to buy', listing-gain guesses) - SEBI rules.", ""]
    for v in data["top"][:10]:
        likes = "likes hidden" if v["likes"] is None else f"{v['likes']:,} likes"
        md.append(f"- {v['views']:,} views · {likes} · {v['channel']} · {v['age_days']} d — \"{v['title']}\""
                  + (f" — opens: \"{v['opening']}\"" if v["opening"] else "")
                  + (f" — tags: {', '.join(v['tags'][:8])}" if v["tags"] else ""))
    if data["tags"]:
        md += ["", "Their most-used tags (by views of the Shorts using them). In `tags` you may use up to 3 of these, "
                   "ONLY if the tag describes one of our own stories today:", "",
               ", ".join(f"{a['tag']} ({a['views']:,})" for a in data["tags"][:25])]
    return md + [""]


if __name__ == "__main__":
    d = collect()
    print("\n".join(pack_md(d)) if d else "no YouTube login (set YT_REFRESH_TOKEN + YT_CLIENT_ID/SECRET or YT_API_KEY)")
