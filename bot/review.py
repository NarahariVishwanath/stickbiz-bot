"""Text for the review issue and the phone notification.

    python bot/review.py <slot> <date>  -> run/review.md (GitHub issue body) and run/notify.md (ntfy message)
"""
import json, sys
from pathlib import Path

RUN = Path(__import__("os").environ.get("STICKBIZ_RUN", Path(__file__).parent.parent / "run"))
CONFIG = json.loads((Path(__file__).parent.parent / "config.json").read_text(encoding="utf-8"))
LABEL = {"am": "8 AM", "ipo": "12:30 PM IPO & calendar", "pm": "4 PM", "movers": "4:30 PM Top Gainers & Losers", "commodity": "5:30 PM Commodities", "explain": "9 PM Explainer", "night": "9 PM"}


def main(slot, date):
    d = json.loads((RUN / "draft.json").read_text(encoding="utf-8"))
    script = RUN / "script.json"      # no (or an old) script = the build crashed: fail here, so the phone alert goes out
    if not script.exists() or script.stat().st_mtime < (RUN / "draft.json").stat().st_mtime:     # and no OK is asked for
        sys.exit("script.json was not built from this draft - see the build error above (21 Dec 2026, 4 PM Short)")
    kit = json.loads((RUN / "kit.json").read_text(encoding="utf-8")) if (RUN / "kit.json").exists() else {}
    checks = (RUN / "checks.md").read_text(encoding="utf-8") if (RUN / "checks.md").exists() else ""
    ok = "✅ PASSED" in checks
    import os
    key = os.environ.get("KEY") or f"{date}-{slot}"
    now = os.environ.get("POST_NOW") == "true"
    md = [f"<!-- stickbiz slot={slot} date={date} key={key} now={1 if now else 0} -->",
          f"## {LABEL[slot]} Short — {date}", "",
          "**Reply to this issue:** `OK` = approve and post · `SKIP` = don't post this slot · `STOP` = cancel after the preview · "
          "anything else = a change request in plain words (e.g. *make the hook punchier*, *drop the Wipro story*).", "",
          ("⚡ Manual run: posts as soon as it is ready after your OK (about 5 minutes)." if now else
           f"⏰ Posts at {CONFIG['slots'][slot]['post']} IST after your OK (up to {CONFIG['max_late_minutes']} min late is allowed)."), "",
          "### 🎬 Script (voice)", "",
          *([f"**🔁 Opening recap:** {(d.get('recap') or {}).get('cap', '')}", ""] if (d.get("recap") or {}).get("cap") else [])] + \
         [f"- {it.get('text', '')}" for it in (d.get("recap") or {}).get("items") or []] + ["",
          f"**⚡ Hook:** {d['hook']['cap']}  ·  slam: **{(d['hook'].get('scene') or {}).get('value', '')}**", ""]
    for s in d["stories"]:
        pubs = sorted({r["publisher"] for r in s["sources"]})
        md += [f"**{s['tag']} — {s['headline']}** · _{len(pubs)} sources: {', '.join(pubs)}_", "", s["cap"], ""]
        for b in s["beats"]:
            head = " / ".join(b.get("head", []))
            sc = (b.get("scene") or {}).get("type", "")
            note = b.get("note", "").replace("*", "**")
            md.append(f"- 🖼️ *{sc}* · **{head}** — {note}")
        md.append("")
    rc = d.get("recap") or {}
    md += [f"**🙋 Close:** disclaimer + {(d.get('ask') or {}).get('cap', '')} + follow line", "", "### 📺 Titles", ""] + [f"{i}. {t}" for i, t in enumerate(d["titles"], 1)]
    md += ["", f"**Pinned comment:** {d['pinned_comment']}", "", f"**Tags:** {d['tags']}", "", checks]
    if kit.get("description"):
        md += ["", "<details><summary>Full description</summary>", "", "```", kit["description"], "```", "", "</details>"]
    (RUN / "review.md").write_text("\n".join(md), encoding="utf-8")

    n = [f"{'✅' if ok else '❌ CHECKS FAILED'} {LABEL[slot]} Short ready to review", "",
         f"HOOK: {d['hook']['cap']}", ""]
    for s in d["stories"]:
        n += [f"▶ {s['headline']} ({len({r['publisher'] for r in s['sources']})} sources)", s["cap"], ""]
    n += [f"TITLE: {d['titles'][0]}", "", "Reply OK / SKIP / your changes on the review page."]
    (RUN / "notify.md").write_text("\n".join(n), encoding="utf-8")
    print("review.md + notify.md written;", "checks passed" if ok else "checks FAILED")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
