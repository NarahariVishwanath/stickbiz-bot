"""Which AI does the writing: one switch for the whole bot.

config.json  "writer": "claude" (default) or "gemini"   (env STICKBIZ_WRITER overrides it for a single run)

- claude: Claude Code CLI in headless mode (uses the CLAUDE_CODE_OAUTH_TOKEN secret, i.e. your Claude subscription).
          It reads and writes the files itself.
- gemini: Google Gemini API (needs the GEMINI_API_KEY secret, billed per use by Google). The input files are pasted
          into the request, and the reply is saved as the output file. Web tasks use Gemini's Google Search tool.

The prompts in prompts/*.md and every code check stay the same whichever AI writes.

CLI (used by the workflows):
    python bot/ai.py --task prompts/add_quotes.md --in quotes.json --out run/new_quotes.json --web --json
"""
import argparse, json, os, re, subprocess, sys, time, urllib.error, urllib.request
from pathlib import Path

ROOT = Path(__file__).parent.parent
CONFIG = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))


def writer():
    return (os.environ.get("STICKBIZ_WRITER") or CONFIG.get("writer") or "claude").strip().lower()


# ---------------------------------------------------------------- Claude Code (headless)
def run_claude(task, web=False, max_turns=40):
    tools = "Read,Write,Edit,Glob,Grep" + (",WebSearch,WebFetch,Bash(curl:*),Bash(mkdir:*)" if web else "")
    cmd = ["claude", "-p", task, "--allowedTools", tools, "--permission-mode", "acceptEdits",
           "--max-turns", str(max_turns), "--output-format", "text"]
    model = os.environ.get("CLAUDE_MODEL", "").strip()
    if model:
        cmd += ["--model", model]
    print("claude: working…", flush=True)
    r = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True, encoding="utf-8", timeout=2400, shell=(os.name == "nt"))
    print((r.stdout or "")[-1500:], (r.stderr or "")[-800:], flush=True)
    if r.returncode != 0:
        raise SystemExit(f"claude exited with {r.returncode}")


# ---------------------------------------------------------------- Gemini API
def gemini_models(key):
    """Model IDs this key can use for generateContent (e.g. 'gemini-2.5-pro')."""
    req = urllib.request.Request("https://generativelanguage.googleapis.com/v1beta/models?pageSize=200", headers={"x-goog-api-key": key})
    ms = json.loads(urllib.request.urlopen(req, timeout=60).read()).get("models", [])
    return [m["name"].split("/", 1)[1] for m in ms if "generateContent" in m.get("supportedGenerationMethods", [])]


def resolve_model(name, key):
    """Accept the display name people copy from AI Studio ('Gemini 3.8 Flash') as well as the ID ('gemini-3.8-flash')."""
    want = re.sub(r"\s+", "-", name.strip().lower()).replace("models/", "")
    try:
        ids = gemini_models(key)
    except Exception as e:
        print(f"gemini: could not list models ({e}); trying {want!r}", flush=True)
        return want
    if want in ids:
        return want
    near = [i for i in ids if i.startswith(want)] or [i for i in ids if all(w in i for w in want.split("-"))]
    near = sorted(near, key=lambda i: (("preview" in i or "exp" in i), len(i)))   # stable first, then the shortest
    if near:
        print(f"gemini: model {name!r} -> {near[0]!r}", flush=True)
        return near[0]
    raise SystemExit(f"gemini model {name!r} not found. Models this key can use: {', '.join(i for i in ids if i.startswith('gemini'))}")


def gemini_generate(text, web=False, json_out=False):
    g = CONFIG.get("gemini", {})
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not key:
        raise SystemExit("writer is 'gemini' but the GEMINI_API_KEY secret is not set")
    model = resolve_model(os.environ.get("GEMINI_MODEL") or g.get("model", "gemini-2.5-pro"), key)
    body = {"contents": [{"role": "user", "parts": [{"text": text}]}],
            "generationConfig": {"temperature": g.get("temperature", 0.7), "maxOutputTokens": g.get("max_output_tokens", 32768)}}
    if web:
        body["tools"] = [{"google_search": {}}]          # JSON mode can't be combined with tools; the reply is parsed instead
    elif json_out:
        body["generationConfig"]["responseMimeType"] = "application/json"
    req = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                                 json.dumps(body).encode(), {"Content-Type": "application/json", "x-goog-api-key": key})
    print(f"gemini ({model}): working…", flush=True)
    waits = g.get("retry_waits", [20, 60, 120, 180])     # Google's "busy" errors (429/500/503/504) usually clear in a minute or two
    for n in range(len(waits) + 1):
        try:
            r = json.loads(urllib.request.urlopen(req, timeout=900).read())
            break
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504) or n == len(waits):
                raise
            print(f"gemini: HTTP {e.code} (Google busy) - retry {n + 1}/{len(waits)} in {waits[n]}s", flush=True)
            time.sleep(waits[n])
        except (urllib.error.URLError, TimeoutError) as e:
            if n == len(waits):
                raise
            print(f"gemini: network error ({e}) - retry {n + 1}/{len(waits)} in {waits[n]}s", flush=True)
            time.sleep(waits[n])
    cands = r.get("candidates") or []
    if not cands:
        raise SystemExit(f"gemini returned no answer: {json.dumps(r)[:600]}")
    out = "".join(p.get("text", "") for p in cands[0].get("content", {}).get("parts", []))
    u = r.get("usageMetadata", {})
    print(f"gemini: {u.get('promptTokenCount')} tokens in, {u.get('candidatesTokenCount')} out", flush=True)
    return out


def clean(out, json_out):
    out = out.strip()
    m = re.search(r"```(?:json|markdown|md)?\s*\n(.*?)\n```", out, re.S)
    if json_out:
        cand = m.group(1) if m else out
        i = min([x for x in (cand.find("{"), cand.find("[")) if x >= 0] or [0])
        j = max(cand.rfind("}"), cand.rfind("]"))
        cand = cand[i:j + 1]
        json.loads(cand)                                   # must be valid JSON
        return cand
    return m.group(1) if (m and out.startswith("```")) else out


def run_gemini(task, inputs, out_path, web=False, json_out=False):
    parts = [task, "", "---", "The files you need are pasted below (you cannot open files yourself)."]
    for f in inputs:
        p = ROOT / f if not Path(f).is_absolute() else Path(f)
        if p.exists() and p.suffix.lower() not in (".jpg", ".png", ".mp4"):
            parts += ["", f"### File: {f}", "```", p.read_text(encoding="utf-8"), "```"]
    parts += ["", f"Reply with ONLY the complete new contents of `{out_path}` — "
                  + ("valid JSON, no comments, no extra text." if json_out else "nothing before or after it.")]
    text = "\n".join(parts)
    for attempt in (1, 2):
        try:
            res = clean(gemini_generate(text, web, json_out), json_out)
            break
        except (ValueError, json.JSONDecodeError) as e:
            if attempt == 2:
                raise SystemExit(f"gemini reply was not valid JSON: {e}")
            text += "\n\nYour last reply was not valid JSON. Reply with ONLY the JSON."
    o = ROOT / out_path if not Path(out_path).is_absolute() else Path(out_path)
    o.parent.mkdir(parents=True, exist_ok=True)
    o.write_text(res, encoding="utf-8")
    print(f"gemini: wrote {out_path} ({len(res)} chars)", flush=True)


# ---------------------------------------------------------------- one entry point
def run_task(task, inputs, out_path, web=False, json_out=False, max_turns=40):
    """Do one writing task with the configured AI. Claude reads/writes files itself; Gemini gets them pasted in."""
    if writer() == "gemini":
        try:
            run_gemini(task, inputs, out_path, web, json_out)
            return
        except (SystemExit, Exception) as e:
            print(f"::warning::Gemini failed ({e}) — Claude writes this run instead", flush=True)
            try:                                    # tell the owner on the phone (best effort)
                subprocess.run([sys.executable, str(ROOT / "bot" / "notify.py"), "StickBiz: Gemini down - Claude is writing this Short (still on time)",
                                str(e)[:300], "--tags", "warning"], cwd=ROOT, timeout=30)
            except Exception:
                pass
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
    print("writer:", writer())
    run_task(task, a.inputs, a.out, a.web, a.json, a.max_turns)
