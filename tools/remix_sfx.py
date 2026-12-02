r"""Rebuild the StickBiz SFX pack (media/sfx/*.wav). Run on a PC, once; the wavs are committed.
1) Render takes with earshot (MIT, github.com/Leonxlnx/earshot; pip install "earshot @ git+https://github.com/Leonxlnx/earshot"):
     cd E:\Claude\sfx_tools\render
     earshot make --sound whoosh/fast --n 3 --seed 7 --lufs -16 -o whoosh_fast.wav   (same for swoosh/in, riser/air,
     slam/title, boom/deep, mallet/flourish, pop/soft)
2) CC0 uisfx cinematic sounds (check, complete) in E:\Claude\sfx_tools\uisfx\cinematic (from Clipwing/skills real-sfx,
   vendor/node_modules/uisfx; audio CC0 1.0, code MIT).
3) python tools/remix_sfx.py   -> layers, filters and levels them into media/sfx/
"""
import subprocess
from pathlib import Path
import numpy as np
import imageio_ffmpeg

FF = imageio_ffmpeg.get_ffmpeg_exe()
SR = 44100
RND = Path(r"E:\Claude\sfx_tools\render")
UI = Path(r"E:\Claude\sfx_tools\uisfx\cinematic")
OUT = Path(r"E:\Claude\stickbiz-bot\media\sfx")
OUT.mkdir(parents=True, exist_ok=True)


def load(p, af=None):
    cmd = [FF, "-v", "error", "-i", str(p)] + (["-af", af] if af else []) + ["-f", "f32le", "-ac", "1", "-ar", str(SR), "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32).copy()


def mix(*parts):
    """parts: (signal, offset_seconds, gain)"""
    n = max(int(o * SR) + len(s) for s, o, g in parts)
    y = np.zeros(n, np.float32)
    for s, o, g in parts:
        i = int(o * SR)
        y[i:i + len(s)] += s * g
    return y


def fade(y, fin=0.005, fout=0.05):
    a, b = int(fin * SR), int(fout * SR)
    if a:
        y[:a] *= np.linspace(0, 1, a)
    if b:
        y[-b:] *= np.linspace(1, 0, b)
    return y


def save(name, y, peak_db=-3.0):
    y = fade(y.copy())
    y = y / (np.max(np.abs(y)) + 1e-9) * 10 ** (peak_db / 20)
    raw = OUT / f"_{name}.f32"
    y.astype(np.float32).tofile(raw)
    subprocess.run([FF, "-y", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", str(raw),
                    "-c:a", "pcm_s16le", str(OUT / f"{name}.wav")], check=True)
    raw.unlink()
    print(f"{name}.wav  {len(y) / SR:.2f}s")


air = load(RND / "swoosh_in_2.wav", "highpass=f=1200,lowpass=f=9000")          # soft airy tail for layering
for k in (1, 2, 3):                                                                # light beat transitions
    w = load(RND / f"whoosh_fast_{k}.wav", "highpass=f=180")
    save(f"whoosh_{k}", mix((w, 0, 1.0), (air[: int(0.5 * SR)], 0.04, 0.25)), -6)
for k, (s, m) in enumerate((("swoosh_in_1", "mallet_1"), ("swoosh_in_3", "mallet_2")), 1):   # story change
    sw = load(RND / f"{s}.wav", "highpass=f=150")
    ch = load(RND / f"{m}.wav", "highpass=f=400,aecho=0.8:0.6:60:0.25")
    save(f"story_{k}", mix((sw, 0, 1.0), (ch, 0.28, 0.55)), -4)
r = load(RND / "riser_air_1.wav")
save("riser", r[-int(1.3 * SR):] * np.linspace(0.2, 1, int(1.3 * SR)), -4)        # last 1.3 s, into the slam
for k in (1, 2):                                                                    # number slam / ending hit
    sl = load(RND / f"slam_title_{k}.wav")
    bo = load(RND / f"boom_deep_{k}.wav", "lowpass=f=260")
    save(f"impact_{k}", mix((bo, 0, 1.0), (sl, 0.01, 0.8)), -1.5)
pop = load(RND / "pop_soft_1.wav")
thud = load(RND / "boom_deep_3.wav", "lowpass=f=180")
save("stamp", mix((thud, 0, 0.7), (pop, 0.0, 1.0)), -5)                             # chapter stamp
save("tick", load(UI / "check.mp3"), -7)                                            # recap rows (CC0 uisfx)
save("finish", load(UI / "complete.mp3"), -5)                                       # map complete (CC0 uisfx)
(OUT / "LICENSE.md").write_text(
    "# StickBiz SFX pack (made 2 Dec 2026)\n\n"
    "- `whoosh_*`, `story_*`, `riser`, `impact_*`, `stamp`: rendered with **earshot** (github.com/Leonxlnx/earshot, MIT;\n"
    "  sounds are rendered by its code, no recordings shipped - output is ours to use, including commercially), then\n"
    "  layered/filtered/levelled by us.\n"
    "- `tick`, `finish`: from **uisfx** (bundled with Clipwing's real-sfx skill), audio **CC0 1.0** (public domain,\n"
    "  commercial use allowed, no credit required), levelled by us.\n"
    "- Remade by `E:\\Claude\\sfx_tools` scripts; no credit line is needed in video descriptions.\n", encoding="utf-8")
print("done ->", OUT)
