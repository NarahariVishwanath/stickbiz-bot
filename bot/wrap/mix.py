"""Market-wrap audio: bright synth news theme (120 BPM, major) that is FULLY SILENT while the voice speaks (owner,
19 Dec 2026) + package foley from show.json events + Shyam's lines -> run/wrap/mix.wav (48 kHz stereo).
    python bot/wrap/mix.py
"""
import json, os, sys, wave
from pathlib import Path
import numpy as np

HERE = Path(__file__).parent
RUN = Path(os.environ.get("STICKBIZ_RUN", HERE.parent.parent / "run")); OUT = RUN / "wrap"
sys.path.insert(0, str(HERE))
import sfx as X
SR = X.SR
S = json.loads((OUT / "show.json").read_text(encoding="utf-8")); DUR, EV = S["DUR"], S["ev"]
N = int(DUR * SR) + SR; tt = np.arange(N) / SR
music = np.zeros((N, 2), np.float32); fx = np.zeros((N, 2), np.float32); vo = np.zeros((N, 2), np.float32)
mtof = lambda m: 440 * 2 ** ((m - 69) / 12)
def env(d, a=.01, r=.1):
    n = int(d * SR); e = np.ones(n, np.float32); na, nr = max(1, int(a * SR)), max(1, int(r * SR)); e[:na] = np.linspace(0, 1, na); e[-nr:] *= np.linspace(1, 0, nr); return e
def saw(m, d, cut=3000, a=.005, r=.06):
    t = X.t_(d); f = mtof(m); return (X.lp(2 * ((t * f) % 1) - 1, cut) * env(d, a, r)).astype(np.float32)
def bell(m, d=.6): t = X.t_(d); f = mtof(m); return ((np.sin(2 * np.pi * f * t) + .3 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t / .1)) * np.exp(-t / .3)).astype(np.float32)
def kick(v=1): t = X.t_(.3); f = 110 * np.exp(-t / .04) + 45; return (v * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / .12)).astype(np.float32)
def snare(v=1): t = X.t_(.18); return (v * (X.bp(X.noise(.18), 1500, 7000) * .7 + np.sin(2 * np.pi * 190 * t) * .4) * np.exp(-t / .05)).astype(np.float32)
B = .5; prog = [[60, 64, 67], [67, 71, 74], [69, 72, 76], [65, 69, 72]]; t, k = 0.0, 0
while t < DUR:
    ch = prog[(k // 8) % 4]
    X.add(music, saw(ch[k % 3] + 12, .2, 3400), t, .07, .25)
    if k % 2 == 0: X.add(music, kick(.9), t, .45); X.add(music, saw(ch[0] - 12, .4, 900, .005, .2), t, .14)
    else: X.add(music, snare(.7), t, .2, .1)
    if k % 8 == 0: [X.add(music, saw(m + 12, 4 * B * 2, 1200, .3, .5), t, .025, (i - 1) * .3) for i, m in enumerate(ch)]
    if k % 4 == 0: X.add(music, bell(ch[2] + 24, .5), t, .06, .3)
    t += B; k += 1
for e in EV:
    t, ty = e["t"], e["type"]
    if ty == "swish": X.add(fx, X.whoosh(.32, .7), t, .5, -.4)
    elif ty == "whoosh": X.add(fx, X.whoosh(.38, .8), t - .05, .45, .3)
    elif ty == "glint": X.add(fx, X.ding(.4), t, .2, .4)
    elif ty == "stab": [X.add(music, saw(m, .6, 3200, .004, .3), t, .2, 0) for m in (48, 52, 55, 60)]; X.add(music, kick(1), t, .8)
    elif ty == "hit": X.add(fx, X.thump(.8, 60), t, .45)
    elif ty == "card": X.add(fx, X.thump(.6, 70), t, .35); X.add(fx, X.whoosh(.18, .4), t - .06, .2)
    elif ty == "row": X.add(fx, X.click(.8, .9), t, .3, .3); X.add(music, bell(76, .5), t, .2)
    elif ty == "tick_ok": X.add(fx, X.pop(.6), t, .3); X.add(music, bell(79, .5), t, .2)
    elif ty == "flap": X.add(fx, X.click(1.2, .7), t, .18, .2)
    elif ty == "paper": X.add(fx, (X.bp(X.noise(.35), 1200, 6000) * X.env_exp(.35, .12)).astype(np.float32), t, .2, .4); X.add(fx, X.whoosh(.3, .6), t, .22, .4)
    elif ty == "pop": X.add(fx, X.pop(.7), t, .3, .2)
    elif ty == "stamp": X.add(fx, X.thump(.9, 90), t, .5); X.add(fx, X.lp(X.clack(.7, .8), 3000), t, .25)
    elif ty == "end": [X.add(music, saw(m, 2.2, 3600, .02, 1.0), t, .12, 0) for m in (48, 52, 55, 60, 64, 67)]; X.add(music, kick(1), t, .8)
spans = []
for e in EV:
    if e["type"] != "vo": continue
    with wave.open(str(OUT / "vo" / f"{e['id']}.wav")) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    x = X.hp(x, 90).astype(np.float32); x = X.compress(x / (np.abs(x).max() + 1e-9) * .8, .3, 3)
    X.add(vo, x.astype(np.float32), e["t"], 1.0, 0); spans.append((e["t"], e["t"] + len(x) / SR))
spans.sort(); merged = []
for a, b in spans:
    if merged and a - merged[-1][1] < 1.0: merged[-1][1] = max(merged[-1][1], b)
    else: merged.append([a, b])
duck = np.ones(N, np.float32)
for a, b in merged:
    kk = np.clip(np.minimum((tt - (a - .2)) / .15, ((b + .25) - tt) / .15), 0, 1); duck = np.minimum(duck, 1 - kk)
music *= duck[:, None]; fx *= (1 - .35 * (1 - duck))[:, None]
rms = lambda x: float(np.sqrt(np.mean(x ** 2)) + 1e-9)
vm = vo[:, 0] != 0; gm = (rms(vo[vm]) / rms(music[duck > .99])) / (10 ** (4 / 20)) if (duck > .99).any() else 1
mix = music * gm + fx * .7 + vo
mix *= np.clip((DUR - tt) / 1.2, 0, 1)[:, None]; mix = mix[:int(DUR * SR)]
mix = np.stack([X.limit(mix[:, 0], .95), X.limit(mix[:, 1], .95)], 1)
with wave.open(str(OUT / "mix.wav"), "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype(np.int16).tobytes())
print(f"mix {len(mix) / SR:.1f} s")
