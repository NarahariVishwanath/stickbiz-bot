"""Review issue text + phone notification for the 5 PM market-wrap video.

    python bot/wrap_review.py <date>   -> run/review.md (issue body; review.yml reads slot=wrap) + run/notify.md
"""
import json, os, sys
from pathlib import Path

RUN = Path(os.environ.get("STICKBIZ_RUN", Path(__file__).parent.parent / "run"))


def main(date):
    d = json.loads((RUN / "wrap_draft.json").read_text(encoding="utf-8"))
    checks = (RUN / "checks.md").read_text(encoding="utf-8") if (RUN / "checks.md").exists() else ""
    ok = "✅ PASSED" in checks
    key = os.environ.get("KEY") or f"{date}-wrap"
    md = [f"<!-- stickbiz slot=wrap date={date} key={key} now=0 -->", f"## 5 PM Market Wrap video — {date}", "",
          "**Reply to this issue:** `OK` = approve; it is voiced, rendered and posted at 5:00 PM IST. `SKIP` = don't post today. "
          "`STOP` = cancel after the preview. Anything else = a change request in plain words (e.g. *drop the crude section*).", "",
          "16:9 video, about 4–5 min, with Shyam's voice. Music is silent under the voice. Every figure is checked in 2+ closing reports.", "",
          "### 🎬 Script (voice)", "", "**⚡ Hook**"] + [f"- {x['cap']}" for x in d["hook"]] + ["", f"**👋 Intro:** {d['intro']['cap']}", "",
          "**📋 Rundown**"] + [f"{i}. **{r['title']}** — {r.get('sub', '')}" for i, r in enumerate(d["rundown"], 1)] + [""]
    for s in d["sections"]:
        md += [f"#### {s['tab']} · {s['headline']}", f"_{s.get('src', '')}_ · photo: `{s.get('photo')}`", ""]
        for ln in s["lines"]:
            sh = ln.get("shot")
            md.append(f"- {ln['cap']}" + (f"  · 🖼️ *{sh.get('type')}*" if sh else ""))
        md.append("")
    md += [f"**🔚 Outro:** {d['outro']['cap']}", f"**🙋 Close:** disclaimer + {d['ask']['cap']} + follow line", "", "### 📺 Titles", ""] + \
          [f"{i}. {t}" for i, t in enumerate(d["titles"], 1)] + ["", f"**Pinned comment:** {d.get('pinned_comment', '')}", "", f"**Tags:** {d.get('tags', '')}", "", checks]
    (RUN / "review.md").write_text("\n".join(md), encoding="utf-8")
    n = [f"{'✅' if ok else '❌ CHECKS FAILED'} 5 PM Market Wrap ready to review", "", "HOOK: " + " ".join(x["cap"] for x in d["hook"]), ""] + \
        [f"▶ {s['tab']}: {s['headline']}" for s in d["sections"]] + ["", f"TITLE: {d['titles'][0]}", "", "Reply OK / SKIP / your changes on the review page."]
    (RUN / "notify.md").write_text("\n".join(n), encoding="utf-8")
    print("review.md + notify.md written;", "checks passed" if ok else "checks FAILED")


if __name__ == "__main__":
    main(sys.argv[1])
