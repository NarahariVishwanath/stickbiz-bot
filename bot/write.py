"""Run Claude (see ai.py) to write or revise run/draft.json, then the code checks.
If the checks block, the AI gets one automatic fix round with the exact problems.

    python bot/write.py <slot> [--feedback "reviewer's request"]
Needs the `claude` CLI (npm i -g @anthropic-ai/claude-code) and CLAUDE_CODE_OAUTH_TOKEN.
Exit 0 = draft passes the checks, 1 = still blocked (the reviewer sees the problems).
"""
import json, os, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
RUN = Path(os.environ.get("STICKBIZ_RUN", ROOT / "run"))
PROMPT = (ROOT / "prompts" / "write_script.md").read_text(encoding="utf-8")


sys.path.insert(0, str(Path(__file__).parent))
import ai


def claude(task):
    """Claude writes run/draft.json from the research pack (see ai.py)."""
    ins = [RUN / "research.md", RUN / "media.md", RUN / "feedback.md"]
    ai.run_task(task, [str(p) for p in ins if p.exists()], str(RUN / "draft.json"), json_out=True, max_turns=40)


def tidy():
    """The explainer's recap rows must be {"icon", "text"} objects; Claude sometimes writes plain strings, which
    crashed the checks and the review page (20 Dec 2026, 9 PM Short)."""
    p = RUN / "draft.json"
    d = json.loads(p.read_text(encoding="utf-8"))   # must be valid JSON
    rc = d.get("recap")
    if isinstance(rc, dict) and any(not isinstance(it, dict) for it in rc.get("items") or []):
        rc["items"] = [it if isinstance(it, dict) else {"icon": "check_mark_button", "text": str(it)} for it in rc["items"]]
        p.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")


def run_checks():
    (RUN / "checks.json").unlink(missing_ok=True)
    r = subprocess.run([sys.executable, str(ROOT / "bot" / "checks.py")], cwd=ROOT, text=True, capture_output=True, encoding="utf-8")
    print(r.stdout[-3000:], r.stderr[-1500:], flush=True)
    return r.returncode == 0


def main():
    slot = sys.argv[1]
    feedback = sys.argv[sys.argv.index("--feedback") + 1] if "--feedback" in sys.argv else ""
    fb = RUN / "feedback.md"
    if feedback:
        fb.write_text(f"# Reviewer's request\n\n{feedback}\n\n# Current draft\n\n```json\n"
                      + (RUN / "draft.json").read_text(encoding="utf-8") + "\n```\n", encoding="utf-8")
        claude(PROMPT + "\n\n---\nA reviewer asked for changes: read run/feedback.md and revise run/draft.json.")
    else:
        fb.unlink(missing_ok=True)
        claude(PROMPT + f"\n\n---\nToday's slot: {slot}. Write run/draft.json now.")
    tidy()
    if run_checks():
        return 0
    problems = json.loads((RUN / "checks.json").read_text(encoding="utf-8"))["blocking"]
    fb.write_text("# Automatic checks failed — fix ONLY these problems, keep everything else\n\n"
                  + "\n".join(f"- {p}" for p in problems) + "\n\n# Current draft\n\n```json\n"
                  + (RUN / "draft.json").read_text(encoding="utf-8") + "\n```\n", encoding="utf-8")
    claude(PROMPT + "\n\n---\nThe automatic checks blocked the draft: read run/feedback.md and fix run/draft.json.")
    tidy()
    ok = run_checks()
    fb.unlink(missing_ok=True)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
