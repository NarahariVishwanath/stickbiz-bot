"""Claude writes (or revises) run/wrap_draft.json for the 5 PM market wrap, then bot/wrap_checks.py runs.
If the checks block, Claude gets one automatic fix round with the exact problems (like bot/write.py).

    python bot/wrap_write.py [--feedback "reviewer's request"]     exit 0 = passes, 1 = still blocked
"""
import json, os, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
RUN = Path(os.environ.get("STICKBIZ_RUN", ROOT / "run"))
PROMPT = (ROOT / "prompts" / "write_wrap.md").read_text(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).parent))
import ai


def claude(task):
    ins = [RUN / "wrap_research.md", RUN / "media.md", RUN / "feedback.md"]
    ai.run_task(task, [str(p) for p in ins if p.exists()], str(RUN / "wrap_draft.json"), json_out=True, max_turns=50)


def run_checks():
    r = subprocess.run([sys.executable, str(ROOT / "bot" / "wrap_checks.py")], cwd=ROOT, text=True, capture_output=True, encoding="utf-8")
    print(r.stdout[-3000:], r.stderr[-1500:], flush=True)
    return r.returncode == 0


def main():
    fb = RUN / "feedback.md"
    feedback = sys.argv[sys.argv.index("--feedback") + 1] if "--feedback" in sys.argv else ""
    if feedback:
        fb.write_text(f"# Reviewer's request\n\n{feedback}\n\n# Current draft\n\n```json\n" + (RUN / "wrap_draft.json").read_text(encoding="utf-8") + "\n```\n", encoding="utf-8")
        claude(PROMPT + "\n\n---\nA reviewer asked for changes: read run/feedback.md and revise run/wrap_draft.json.")
    else:
        fb.unlink(missing_ok=True)
        claude(PROMPT + "\n\n---\nWrite run/wrap_draft.json for today's close now.")
    json.loads((RUN / "wrap_draft.json").read_text(encoding="utf-8"))
    if run_checks():
        return 0
    problems = json.loads((RUN / "checks.json").read_text(encoding="utf-8"))["blocking"]
    fb.write_text("# Automatic checks failed — fix ONLY these problems, keep everything else\n\n" + "\n".join(f"- {p}" for p in problems)
                  + "\n\n# Current draft\n\n```json\n" + (RUN / "wrap_draft.json").read_text(encoding="utf-8") + "\n```\n", encoding="utf-8")
    claude(PROMPT + "\n\n---\nThe automatic checks blocked the draft: read run/feedback.md and fix run/wrap_draft.json.")
    ok = run_checks()
    fb.unlink(missing_ok=True)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
