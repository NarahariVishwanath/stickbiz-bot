"""The writer AI: Claude Code in headless mode (uses the CLAUDE_CODE_OAUTH_TOKEN secret, i.e. your Claude subscription).
Claude reads the input files and writes the output file itself; the prompts in prompts/*.md name the paths.

CLI (used by the workflows):
    python bot/ai.py --task prompts/add_quotes.md --in quotes.json --out run/new_quotes.json --web --json
"""
import argparse, os, subprocess
from pathlib import Path

ROOT = Path(__file__).parent.parent


def run_claude(task, web=False, max_turns=40):
    tools = "Read,Write,Edit,Glob,Grep" + (",WebSearch,WebFetch,Bash(curl:*),Bash(mkdir:*)" if web else "")
    cmd = ["claude", "-p", "--allowedTools", tools, "--permission-mode", "acceptEdits",
           "--max-turns", str(max_turns), "--output-format", "text"]
    model = os.environ.get("CLAUDE_MODEL", "").strip()
    if model:
        cmd += ["--model", model]
    print("claude: working…", flush=True)
    # the prompt goes in on stdin: long prompts break the Windows command-line limit
    r = subprocess.run(cmd, cwd=ROOT, input=task, text=True, capture_output=True, encoding="utf-8",
                       timeout=2400, shell=(os.name == "nt"))
    print((r.stdout or "")[-1500:], (r.stderr or "")[-800:], flush=True)
    if r.returncode != 0:
        raise SystemExit(f"claude exited with {r.returncode}")


def run_task(task, inputs, out_path, web=False, json_out=False, max_turns=40):
    """Do one writing task. Claude opens `inputs` and writes `out_path` itself, so they are listed in the prompt."""
    files = "\n".join(f"- {f}" for f in inputs)
    task += f"\n\n---\nInput files:\n{files or '- (none)'}\nWrite the result to: {out_path}" + (" (valid JSON only)" if json_out else "")
    run_claude(task, web, max_turns)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", required=True, help="prompt file")
    ap.add_argument("--extra", default="", help="text added after the prompt")
    ap.add_argument("--in", dest="inputs", action="append", default=[])
    ap.add_argument("--out", required=True)
    ap.add_argument("--web", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--max-turns", type=int, default=60)
    a = ap.parse_args()
    task = (ROOT / a.task).read_text(encoding="utf-8") + (f"\n\n{a.extra}" if a.extra.strip() else "")
    run_task(task, a.inputs, a.out, a.web, a.json, a.max_turns)
