"""Daily 5 PM market wrap — from the approved script to everything the renderer and the uploader need.

    python bot/wrap/build.py voice   -> run/wrap/vo/<id>.wav + run/wrap/dur.json   (ElevenLabs Shyam; ELEVENLABS_API_KEY)
    python bot/wrap/build.py show    -> run/wrap/show.json (every shot + time, read by bot/wrap/page.js) + run/wrap/cues.json
    python bot/wrap/build.py kit     -> run/kit.json + run/description.txt (titles, tags, chapters, sources, disclaimer)

Input: run/wrap_draft.json (written by bot/wrap_write.py, checked by bot/wrap_checks.py, approved on the review issue).
"""
import hashlib, json, os, re, subprocess, sys, urllib.error, urllib.request, wave
from pathlib import Path
import numpy as np

HERE = Path(__file__).parent
ROOT = HERE.parent.parent
RUN = Path(os.environ.get("STICKBIZ_RUN", ROOT / "run"))
OUT = RUN / "wrap"
sys.path.insert(0, str(HERE.parent))
from hindi_numbers import speak_numbers
CONFIG = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
DISC = ("Yeh video sirf jaankari ke liye hai, investment advice nahi. Main SEBI-registered advisor nahi hoon.",
        "यह video सिर्फ़ जानकारी के लिए है, investment advice नहीं। मैं SEBI-registered advisor नहीं हूँ।")
FOLLOW = ("Aise aur market updates ke liye StickBiz Brief ko follow karo. Milte hain agle trading day, shaam 5 baje.",
          "ऐसे और market updates के लिए StickBiz Brief को follow करो। मिलते हैं अगले trading day, शाम पाँच बजे।")
SR = 48000
GAP, SGAP, LEAD = .38, 1.8, .25


def draft():
    return json.loads((RUN / "wrap_draft.json").read_text(encoding="utf-8"))


def all_lines(d):
    """Every spoken line in order, with the code's fixed lines (disclaimer, question + follow) at the end."""
    L = [dict(x, part="hook") for x in d["hook"]] + [dict(d["intro"], part="intro")]
    for s in d["sections"]:
        L += [dict(x, part="sec", sec=s["id"]) for x in s["lines"]]
    L.append(dict(d["outro"], part="outro"))
    L.append({"id": "zd", "cap": DISC[0], "voice": DISC[1], "part": "disc"})
    L.append({"id": "za", "cap": d["ask"]["cap"], "voice": d["ask"].get("voice") or d["ask"]["cap"], "part": "ask"})
    L.append({"id": "zf", "cap": FOLLOW[0], "voice": FOLLOW[1], "part": "follow"})
    for x in L:
        x["tts"] = re.sub(r"\bpts\b", "points", speak_numbers(x.get("voice") or x["cap"], lang="hi"))
    return L


# ---------------------------------------------------------------- voice
def ffmpeg():
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def read_wav(p):
    with wave.open(str(p)) as w:
        return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768


def write_wav(p, x):
    with wave.open(str(p), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())


def tighten(x):
    """Trim the ends and shorten pauses over 0.45 s to 0.3 s (owner: newsroom pace)."""
    fr = int(SR * .02); n = len(x) // fr
    if n < 3:
        return x
    db = 20 * np.log10(np.sqrt((x[:n * fr].reshape(n, fr) ** 2).mean(1)) + 1e-9)
    loud = db > -42
    if not loud.any():
        return x
    a, b = int(np.argmax(loud)), n - int(np.argmax(loud[::-1]))
    keep, i = [], a
    while i < b:
        if loud[i]:
            keep.append((i, i + 1)); i += 1; continue
        j = i
        while j < b and not loud[j]:
            j += 1
        keep += [(i, i + 8), (j - 7, j)] if (j - i) * .02 > .45 else [(i, j)]
        i = j
    y = np.concatenate([x[s * fr:e * fr] for s, e in keep])
    f = int(SR * .01); y[:f] *= np.linspace(0, 1, f); y[-f:] *= np.linspace(1, 0, f)
    return y


def voice():
    cfg = CONFIG["elevenlabs"]; key = os.environ["ELEVENLABS_API_KEY"].strip()
    settings = dict(cfg["settings"], speed=1.12)          # long video: a touch calmer than the Shorts' 1.2
    vo = OUT / "vo"; vo.mkdir(parents=True, exist_ok=True)
    L = all_lines(draft()); dur = {}
    for k, ln in enumerate(L):
        h = hashlib.sha1((ln["tts"] + json.dumps(settings, sort_keys=True)).encode()).hexdigest()[:12]
        wav, tag = vo / f"{ln['id']}.wav", vo / f"{ln['id']}.hash"
        if not (wav.exists() and tag.exists() and tag.read_text() == h):
            body = {"text": ln["tts"], "model_id": cfg["model"], "voice_settings": settings}
            if cfg.get("language_code"):
                body["language_code"] = cfg["language_code"]
            if k:
                body["previous_text"] = L[k - 1]["tts"]
            if k + 1 < len(L):
                body["next_text"] = L[k + 1]["tts"]
            req = urllib.request.Request(f"https://api.elevenlabs.io/v1/text-to-speech/{cfg['voice_id']}?output_format=mp3_44100_128",
                                         data=json.dumps(body).encode(), headers={"xi-api-key": key, "Content-Type": "application/json"})
            mp3 = urllib.request.urlopen(req, timeout=180).read()
            (vo / f"{ln['id']}.mp3").write_bytes(mp3)
            subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-i", str(vo / f"{ln['id']}.mp3"), "-ar", str(SR), "-ac", "1", str(vo / "_raw.wav")], check=True)
            write_wav(wav, tighten(read_wav(vo / "_raw.wav")))
            tag.write_text(h); print("voiced", ln["id"], len(ln["tts"]), flush=True)
        with wave.open(str(wav)) as w:
            dur[ln["id"]] = round(w.getnframes() / SR, 3)
    (OUT / "dur.json").write_text(json.dumps(dur, indent=1), encoding="utf-8")
    print(f"voice: {len(L)} lines, {sum(dur.values()):.1f} s")


# ---------------------------------------------------------------- show
def credit(slug):
    c = json.loads((ROOT / "media" / "credits.json").read_text(encoding="utf-8")).get(slug or "", {})
    who = (c.get("artist") or c.get("author") or "").split("(")[0].strip()[:28]
    return f"{who} · {c.get('license', '')}".strip(" ·") if c else ""


def show():
    d = draft(); dur = json.loads((OUT / "dur.json").read_text(encoding="utf-8")); L = all_lines(d)
    T, shots, ev, t = {}, [], [], .25
    day = d["date"]; import datetime as dt
    D = dt.date.fromisoformat(day)
    def place(ln, pre=0.0):
        nonlocal t
        t += pre; T[ln["id"]] = (round(t, 3), dur[ln["id"]]); t += dur[ln["id"]] + GAP
    def shot(kind, t0, **kw):
        shots.append(dict(kind=kind, t0=round(t0, 3), **kw))
    # hook
    for ln in d["hook"]:
        if ln.get("shot") or not shots:
            st = ln.get("shot") or {"type": "title", "title": "", "kicker": ""}
            if st.get("type") == "stamp" and shots:
                shots[-1].setdefault("stamps", []).append({"t": round(t + .4, 3), "text": st.get("text", ""), "tone": st.get("tone")})
            else:
                shot("graphic", 0 if not shots else t - .1, data=st, tag="TODAY'S BIG MOVE")
        place(ln)
    sting = t - GAP + .6; shot("sting", sting); t = sting + 1.6
    shot("rundown", t); place(dict(d["intro"]), LEAD)
    for si, s in enumerate(d["sections"]):
        t += .7 if si == 0 else SGAP; first = True     # straight from the rundown into the first fact (owner, 20 Dec 2026)
        for ln in s["lines"]:
            st = ln.get("shot")
            if st and st.get("type") == "stamp" and not first:
                shots[-1].setdefault("stamps", []).append({"t": round(t + .4, 3), "text": st.get("text", ""), "tone": st.get("tone")})
            elif st or first:
                shot("graphic", t - (0 if first else .12), wipe=first, data=st or {"type": "title", "title": s["headline"]},
                     strap=[s["tab"], s["headline"], s.get("sub", "")], src=s.get("src", ""), photo=s.get("photo"),
                     photo_credit=credit(s.get("photo")), tag="SCHEMATIC" if (st or {}).get("type") in ("chain",) else None)
                ev.append({"t": round(t, 3), "type": "hit" if first else "card"})
                if first:
                    ev.append({"t": round(t - .3, 3), "type": "whoosh"})
            first = False
            place(ln, LEAD if ln is s["lines"][0] else 0)
    t += SGAP; shot("recap", t, wipe=True); ev.append({"t": round(t - .3, 3), "type": "whoosh"})
    place(dict(d["outro"]), LEAD)
    t += .8; shot("disc", t); place(L[-3])
    t += .6; end_t = t; shot("end", t); place(L[-2]); follow_t = t; place(L[-1])
    DUR = t + 2.4
    for i, s in enumerate(shots):
        s["t1"] = shots[i + 1]["t0"] if i + 1 < len(shots) else DUR
        s.setdefault("wipe", False)
        if s["kind"] == "end":
            s["follow_t"] = round(follow_t, 3)
        if s["kind"] == "graphic":
            ty = (s.get("data") or {}).get("type")
            if ty == "board":
                for i2 in range(len(s["data"].get("rows", []))):
                    for j in range(6):
                        ev.append({"t": round(s["t0"] + .5 + i2 * .7 + j * .05, 3), "type": "flap"})
            elif ty in ("doc", "dates"):
                ev.append({"t": round(s["t0"] + .3, 3), "type": "paper"})
            elif ty in ("bignum", "title", "chain"):
                ev.append({"t": round(s["t0"] + .2, 3), "type": "pop"})
            for st in s.get("stamps", []):
                ev.append({"t": st["t"], "type": "stamp"})
    ev += [{"t": round(sting + .04, 3), "type": "swish"}, {"t": round(sting + .4, 3), "type": "stab"}, {"t": round(sting + .9, 3), "type": "glint"}]
    for i in range(len(d["rundown"])):
        ev.append({"t": round(shots[1]["t0"] if False else T[d["intro"]["id"]][0] - .2 + 1.2 + i * .35, 3), "type": "row"})
    rec = next(s for s in shots if s["kind"] == "recap")
    for i in range(len(d["rundown"])):
        ev.append({"t": round(rec["t0"] + .5 + i * .45, 3), "type": "tick_ok"})
    ev.append({"t": round(end_t, 3), "type": "end"})
    for k, (a, b) in T.items():
        ev.append({"t": a, "type": "vo", "id": k})
    out = {"DUR": round(DUR, 3), "date": day, "date_label": d.get("date_label") or f"{D:%a %d %b %Y}".upper(), "weekday": f"{D:%A}",
           "day": str(D.day), "mon_year": f"{D:%b %Y}".upper(), "sting": round(sting, 3), "end_t": round(end_t, 3),
           "rundown": d["rundown"], "ask": d["ask"]["cap"], "sources": ", ".join(sorted({x["publisher"] for x in d.get("sources", [])})),
           "shots": shots, "ev": sorted(ev, key=lambda e: e["t"])}
    (OUT / "show.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    cues = [{"t0": T[x["id"]][0], "t1": round(T[x["id"]][0] + T[x["id"]][1] + .15, 2), "text": x["cap"]} for x in L if x["id"] in T]
    (OUT / "cues.json").write_text(json.dumps(cues, ensure_ascii=False), encoding="utf-8")
    (OUT / "chapters.json").write_text(json.dumps(
        [[0, "The big move"], [shots[1]["t0"] + 1.6, "Today's rundown"]] +
        [[s["t0"], s["strap"][1]] for s in shots if s["kind"] == "graphic" and s.get("wipe")] + [[rec["t0"], "Recap"]], ensure_ascii=False), encoding="utf-8")
    print(f"show: {len(shots)} shots, {DUR / 60:.2f} min")


def kit():
    d = draft(); ch = json.loads((OUT / "chapters.json").read_text(encoding="utf-8"))
    mmss = lambda s: f"{int(s // 60)}:{int(s % 60):02d}"
    chap = ["⏱️ Chapters"] + [f"{mmss(t)} {name}" for t, name in ch]
    src = sorted({x["publisher"] for x in d.get("sources", [])})
    desc = "\n".join([d.get("description_intro", ""), "", "📌 Today's close"] + [f"• {x}" for x in d.get("summary", [])] + ["", *chap, "",
                      "📚 Sources (closing reports): " + ", ".join(src), "",
                      "⚠️ For educational purposes only. Not investment advice. I am not a SEBI-registered advisor. "
                      "Do your own research or consult a SEBI-registered investment adviser.", "",
                      "#StockMarketToday #Sensex #Nifty #MarketWrap #StickBizBrief"])
    k = {"slot": "wrap", "titles": d["titles"][:3], "thumbnail_texts": d.get("thumbnail_texts", [])[:3], "pinned_comment": d.get("pinned_comment", ""),
         "tags": d["tags"], "description": desc[:4900], "long": True}
    (RUN / "kit.json").write_text(json.dumps(k, ensure_ascii=False, indent=1), encoding="utf-8")
    head = ["TITLE (pick one):"] + [f"{i}. {x}" for i, x in enumerate(k["titles"], 1)] + ["", "TAGS:", k["tags"], "", "PINNED COMMENT:", k["pinned_comment"], "", "=" * 40, "DESCRIPTION:", ""]
    (RUN / "description.txt").write_text("\n".join(head) + desc, encoding="utf-8")
    print("kit.json written")


if __name__ == "__main__":
    {"voice": voice, "show": show, "kit": kit}[sys.argv[1]]()
