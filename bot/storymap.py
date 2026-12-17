"""Story Map look (sample, 1 Dec 2026): built to keep viewers until the last story.

Mixes two styles the owner likes (studied, not copied) with our own retention devices:
- from the explainer-trader style: a roadmap up front ("5 STORIES - STAY TILL THE END"), numbered chapters,
  one red line that runs through every scene, dotted cream paper, huge condensed numbers, spoken-word captions
  in a white box at the bottom, and a payoff at the end;
- from the editorial-poster style: the narration as kinetic type (small words + a giant line, key words in a
  red box or with a red underline), black-and-white subjects, dark/paper pages swapping every beat;
- ours: a progress map that replaces the ticker (our CC0 3D man runs along it to the next story), chapter stamps,
  and an open loop at the end of every story ("NEXT > ...").

Run exactly like explainer.py:  python storymap.py preview 3 10 | part k n | full
"""
import math
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageOps
import editorial as E
import flatdata as F

X, R = E.X, E.R
FW, FH = E.FW, E.FH
RED, THEMES, ease, pop = E.RED, E.THEMES, E.ease, E.pop
ANTON = lambda s: E.F("Anton-Regular", s)
MAP_Y0, MAP_Y1 = 112, 214        # the progress map strip (replaces the ticker)
CAP_Y = 1606                     # spoken-word caption box
E.CY = 1236                      # subjects a little higher so the captions fit under them
# all on-screen text in Poppins (SIL OFL) - the top bar and the quote screen used Windows' Segoe UI before 1 Dec 2026
R.BLACK = lambda s: E.F("Poppins-ExtraBold", s)
R.BOLD = lambda s: E.F("Poppins-Bold", s)
R.SEMI = lambda s: E.F("Poppins-SemiBold", s)


def topbar(fr, t, theme="dark"):
    """The explainer top bar in Poppins; the date is dark on light pages (it was light grey on cream)."""
    d = ImageDraw.Draw(fr, "RGBA")
    d.rounded_rectangle([34, 40, 330, 104], radius=32, fill=(0, 0, 0, 170))
    f = R.BLACK(34)
    x = 58
    for word, col in (("Stick", (255, 255, 255)), ("Biz", (46, 211, 160)), ("Brief", (255, 255, 255))):
        d.text((x, 72), word, font=f, fill=col, anchor="lm")
        x += d.textlength(word, font=f) + (8 if word == "Biz" else 0)
    p = 1 + 0.05 * max(0.0, math.sin(t * 2 * math.pi / 2.6)) ** 6
    w, h = 250 * p, 64 * p
    cx, cy = FW - 34 - 125, 72
    d.rounded_rectangle([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], radius=int(h / 2), fill=(230, 33, 23))
    d.text((cx, cy), "SUBSCRIBE", font=R.BLACK(30 * p), fill=(255, 255, 255), anchor="mm")
    dl = R.SCRIPT.get("date_label", "")
    if dl:
        d.text((FW / 2 + 10, 72), dl, font=R.SEMI(26), fill=(48, 44, 38) if theme == "light" else (200, 214, 226), anchor="mm")


THEMES["light"] = {"bg": (236, 231, 220), "glow": (244, 240, 231), "ink": (22, 20, 18), "sub": (112, 106, 96), "line": (0, 0, 0)}


# ---------------------------------------------------------------- dotted cream paper for light pages
def paper():
    W, H = FW + 120, FH + 120
    yy, xx = np.mgrid[0:H, 0:W]
    r = np.sqrt(((xx - W / 2) / (W * 0.7)) ** 2 + ((yy - H * 0.48) / (H * 0.55)) ** 2)
    k = np.clip(1 - r, 0, 1)[..., None] ** 1.4
    th = THEMES["light"]
    arr = (np.array(th["bg"]) * (1 - k) + np.array(th["glow"]) * k).astype(np.uint8)
    im = Image.fromarray(arr, "RGB").convert("RGBA")
    d = ImageDraw.Draw(im, "RGBA")
    for y in range(30, H, 60):
        for x in range(30, W, 60):
            d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(180, 172, 158, 255))
    for y in range(30, H, 240):
        for x in range(30, W, 240):
            d.line([(x - 9, y), (x + 9, y)], fill=(150, 142, 128, 255), width=2)
            d.line([(x, y - 9), (x, y + 9)], fill=(150, 142, 128, 255), width=2)
    return im


E._BG["light"] = paper()


# ---------------------------------------------------------------- stories, progress
NEWS = [s for s in R.SEGS if s["id"] not in ("hook", "outro", "recap", "brief", "close")]
NEWS_IDX = {s["id"]: i for i, s in enumerate(NEWS)}


def short_tag(seg):
    tag = (seg.get("tag") or seg["id"]).upper().replace("·", " ").replace("×", " ").split()
    return tag[0] if tag else seg["id"].upper()


def seg_times(seg):
    i = [s["id"] for s in R.SEGS].index(seg["id"])
    return R.TL["segments"][i]["start"], R.TL["segments"][i]["end"]


def progress(t):
    """Position along the map in stops (0 .. N): runs from stop i to i+1 during story i+1's last second, so the
    man arrives at each stop as its story starts."""
    n = len(NEWS)
    for i, s in enumerate(NEWS):
        a, b = seg_times(s)
        if t < a:
            if i == 0:
                return 0.0
            pa, pb = seg_times(NEWS[i - 1])
            return i - 1 + min(1.0, max(0.0, (t - (a - 0.9)) / 0.9))
        if t < b:
            return float(i)
    a, b = seg_times(NEWS[-1])
    return n - 1 + min(1.0, max(0.0, (t - b) / 1.2))       # walks to the finish flag after the last story


RUN_N = 15


@lru_cache(maxsize=64)
def man(name, h, flip):
    p = X.MEDIA / "toons" / "runner3d" / f"{name}.png"
    im = Image.open(p).convert("RGBA")
    im = im.resize((max(1, int(im.width * h / im.height)), h), Image.LANCZOS)
    return im.transpose(Image.FLIP_LEFT_RIGHT) if flip else im


def map_strip(fr, t, cur_i, done_upto, finished=False):
    """Red line with a stop per story; the 3D man runs along it. Replaces the ticker."""
    d = ImageDraw.Draw(fr, "RGBA")
    d.rectangle([0, MAP_Y0, FW, MAP_Y1], fill=(12, 12, 14, 240))
    n = len(NEWS)
    x0, x1, y = 150, FW - 120, MAP_Y0 + 44
    xs = [x0 + (x1 - x0) * i / max(1, n - 1) for i in range(n)]
    d.text((26, y), f"{min(n, cur_i + 1):d}/{n}", font=ANTON(44), fill=(255, 255, 255), anchor="lm")
    d.line([(x0, y), (x1 + 60, y)], fill=(255, 255, 255, 60), width=4)
    p = progress(t)
    px = x0 + (x1 - x0) * min(p, n - 1) / max(1, n - 1) + (60 * (p - (n - 1)) if p > n - 1 else 0)
    d.line([(x0, y), (px, y)], fill=RED + (255,), width=6)
    fx = x1 + 60                                                 # finish flag
    d.line([(fx, y - 26), (fx, y + 10)], fill=(255, 255, 255), width=3)
    d.polygon([(fx, y - 26), (fx + 26, y - 18), (fx, y - 10)], fill=RED if finished else (255, 255, 255))
    for i, (x, s) in enumerate(zip(xs, NEWS)):
        done = i < done_upto
        cur = i == cur_i
        r = 13 if cur else 9
        if done or cur:
            d.ellipse([x - r, y - r, x + r, y + r], fill=(RED if cur else (255, 255, 255)) + (255,))
        else:
            d.ellipse([x - r, y - r, x + r, y + r], outline=(255, 255, 255, 170), width=3, fill=(12, 12, 14, 255))
        if done and not cur:
            d.line([(x - 5, y), (x - 1, y + 4), (x + 6, y - 5)], fill=(12, 12, 14), width=3)
        d.text((x, y + 24), short_tag(s), font=E.MONO_F(19 if not cur else 21),
               fill=(255, 255, 255, 255 if cur else 150), anchor="ma")
    moving = abs(p - round(p)) > 0.02
    fr_name = f"run_{int(t * 24 * 0.6) % RUN_N:02d}" if moving else f"idle_{int(t * 3) % 30:02d}"
    im = man(fr_name, 62, True)
    fr.alpha_composite(im, (int(px - im.width / 2), int(y - 4 - im.height)))


# ---------------------------------------------------------------- captions (spoken Hinglish, white box)
def caption(fr, si, t):
    chunks = R.caption_chunks(si)
    ch = next((c for c in chunks if c["start"] <= t < c["end"] + 0.05), None)
    if not ch:
        return
    d = ImageDraw.Draw(fr, "RGBA")
    words = ch["text"].upper().split()
    f = E.BODYB_F(46)
    while d.textlength(" ".join(words), font=f) > FW - 160 and f.size > 30:
        f = E.BODYB_F(f.size - 2)
    tw = d.textlength(" ".join(words), font=f)
    k = ease((t - ch["start"]) / 0.12)
    x = FW / 2 - tw / 2
    h = f.size + 30
    d.rectangle([x - 22, CAP_Y, x + tw + 22, CAP_Y + h], fill=(250, 248, 242, int(245 * k)))
    q = (t - ch["start"]) / max(0.2, ch["end"] - ch["start"])
    wi = min(len(words) - 1, int(q * len(words)))              # the word being said now
    for i, w in enumerate(words):
        ww = d.textlength(w, font=f)
        d.text((x, CAP_Y + 10), w, font=f, fill=(16, 16, 18, int(255 * k)))
        if i == wi:
            d.line([(x, CAP_Y + h - 12), (x + ww, CAP_Y + h - 12)], fill=RED + (255,), width=5)
        x += ww + d.textlength(" ", font=f)


# ---------------------------------------------------------------- red thread, chapter stamp, open loop
def red_thread(fr, lt, key):
    """One red line from the beat counter down into the scene, with right-angle turns."""
    d = ImageDraw.Draw(fr, "RGBA")
    rnd = E.rnd_for(key)
    tx = rnd.choice((200, 540, 880))
    pts = [(FW - 110, 322), (FW - 110, 870), (tx, 870), (tx, 960)]
    seg = [math.dist(pts[i], pts[i + 1]) for i in range(3)]
    total = sum(seg)
    L = total * ease((lt - 0.15) / 0.8)
    out = [pts[0]]
    for i in range(3):
        if L <= 0:
            break
        f = min(1.0, L / seg[i])
        out.append((pts[i][0] + (pts[i + 1][0] - pts[i][0]) * f, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * f))
        L -= seg[i]
    if len(out) > 1:
        d.line(out, fill=RED + (255,), width=4)
        ex, ey = out[-1]
        d.ellipse([ex - 7, ey - 7, ex + 7, ey + 7], fill=RED + (255,))


def chapter(fr, seg, lt, theme):
    """Stamp at the start of each story: STORY 02 / TITLE in huge condensed type."""
    if lt > 0.9:
        return
    th = THEMES[theme]
    a = 1.0 if lt < 0.65 else 1 - (lt - 0.65) / 0.25
    lay = Image.new("RGBA", (FW, FH), th["bg"] + (int(255 * a),))
    d = ImageDraw.Draw(lay, "RGBA")
    i = NEWS_IDX[seg["id"]]
    s = 1 + 0.35 * (1 - ease(min(1.0, lt / 0.25)))
    d.text((FW / 2, 640), " ".join(f"STORY {i + 1:02d} OF {len(NEWS):02d}"), font=E.MONO_F(30), fill=RED + (int(255 * a),), anchor="mm")
    title = (seg.get("tag") or seg.get("headline", "")).upper()
    f = ANTON(int(190 * s))
    while d.textlength(title, font=f) > FW - 120 and f.size > 70:
        f = ANTON(f.size - 6)
    d.text((FW / 2, 820), title, font=f, fill=th["ink"] + (int(255 * a),), anchor="mm")
    hl = seg.get("headline", "")
    if hl:
        d.text((FW / 2, 960), hl, font=E.REG_F(44), fill=th["sub"] + (int(255 * a),), anchor="mm")
    d.line([(FW / 2 - 200 * ease(lt / 0.5), 1040), (FW / 2 + 200 * ease(lt / 0.5), 1040)], fill=RED + (int(255 * a),), width=5)
    fr.alpha_composite(lay)


def open_loop(fr, si, t):
    """Last 1.4 s of a story: 'NEXT >' tease of the following story slides in."""
    seg = R.SEGS[si]
    if seg["id"] not in NEWS_IDX or NEWS_IDX[seg["id"]] == len(NEWS) - 1:
        return
    a, b = seg_times(seg)
    q = (t - (b - 1.4)) / 0.3
    if q <= 0:
        return
    nxt = NEWS[NEWS_IDX[seg["id"]] + 1]
    d = ImageDraw.Draw(fr, "RGBA")
    txt = (nxt.get("headline") or nxt.get("tag", "")).upper()
    f = E.BODYB_F(34)
    while d.textlength(txt, font=f) > 700 and f.size > 22:
        f = E.BODYB_F(f.size - 2)
    w = d.textlength(txt, font=f) + 190
    x1 = FW - 40 + (1 - ease(min(1.0, q))) * (w + 60)
    y = 1500
    d.rectangle([x1 - w, y, x1, y + 72], fill=(12, 12, 14, 240))
    d.rectangle([x1 - w, y, x1 - w + 150, y + 72], fill=RED + (255,))
    d.text((x1 - w + 75, y + 36), "NEXT ▸" if False else "NEXT >", font=ANTON(38), fill=(255, 255, 255), anchor="mm")
    d.text((x1 - w + 170, y + 36), txt, font=f, fill=(255, 255, 255), anchor="lm")


# ---------------------------------------------------------------- cold open roadmap + recap payoff
def roadmap(fr, lt):
    """Cold open, after the slam: every stop of today's map, the man at stop 1."""
    if lt < 1.3:
        return
    d = ImageDraw.Draw(fr, "RGBA")
    k = ease((lt - 1.3) / 0.5)
    n = len(NEWS)
    y = 1640
    x0, x1 = 110, FW - 110
    d.text((FW / 2, y - 118), f"{n} STORIES · STAY TILL THE END", font=ANTON(54), fill=(255, 255, 255, int(255 * k)), anchor="mm")
    d.line([(x0, y), (x0 + (x1 - x0) * k, y)], fill=RED + (255,), width=6)
    for i, s in enumerate(NEWS):
        x = x0 + (x1 - x0) * i / max(1, n - 1)
        q = pop(lt, 1.5 + 0.12 * i, 0.3)
        if q > 0:
            r = 12 * min(1.2, q)
            d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, 255))
            d.text((x, y + 26), short_tag(s), font=E.MONO_F(22), fill=(255, 255, 255, int(220 * min(1, q))), anchor="ma")
    im = man(f"idle_{int(lt * 3) % 30:02d}", 120, True)
    if k > 0.5:
        fr.alpha_composite(im, (int(x0 - im.width / 2), int(y - 8 - im.height)))


def recap_frame(t, si, seg):
    """Payoff: the map completes; each story gets ticked as it is read."""
    theme = "dark"
    th = THEMES[theme]
    fr = E.base(theme, t)
    a, b = seg_times(seg)
    lt = t - a
    d = ImageDraw.Draw(fr, "RGBA")
    d.text((70, 330), "That's the news", font=E.SCRIPT_F(96), fill=th["ink"] + (int(255 * ease(lt / 0.4)),))
    d.text((70, 420), "map complete", font=E.BIG_F(130), fill=th["ink"] + (int(255 * ease((lt - 0.2) / 0.4)),))
    items = ((seg.get("beats") or [{}])[0].get("scene") or {}).get("items", [])[:len(NEWS)]
    n = max(1, len(items))
    dur = max(2.0, (b - a) - 1.0)
    for i, it in enumerate(items):
        t0 = 0.6 + i * dur / n
        q = pop(lt, t0, 0.35)
        if q <= 0:
            continue
        y = 640 + i * 170
        dx = int(60 * (1 - min(1.0, q)))
        d.text((70 + dx, y + 8), f"{i + 1:02d}", font=ANTON(90), fill=RED + (255,))
        txt = it.get("text", "")
        f = E.BIG_F(44)
        lines = E.wrap_words(d, txt.split(), f, FW - 330)
        for li, ln in enumerate(lines[:2]):
            d.text((200 + dx, y + 14 + 54 * li), " ".join(ln), font=f, fill=th["ink"] + (255,))
        if lt > t0 + 0.5:
            cx, cy = FW - 80, y + 50
            d.ellipse([cx - 26, cy - 26, cx + 26, cy + 26], fill=RED + (255,))
            d.line([(cx - 11, cy), (cx - 3, cy + 9), (cx + 12, cy - 9)], fill=(255, 255, 255), width=5)
    if lt > dur + 0.4:
        d.text((FW / 2, 1520), "FOLLOW · 8 AM · 4 PM · 9 PM", font=ANTON(58), fill=th["ink"] + (255,), anchor="mm")
    topbar(fr, t, theme)
    map_strip(fr, t, len(NEWS) - 1, len(NEWS), finished=lt > 1.2)
    caption(fr, si, t)
    return E.grain(fr, t)


# ---------------------------------------------------------------- frame
def page_theme(seg, bi):
    """Data beats get the flat cream page, story beats the dark poster page."""
    beats = seg.get("beats") or [{}]
    sc = beats[min(bi, len(beats) - 1)].get("scene") or {}
    return "light" if F.is_data(sc) else "dark"


def story_frame(t):
    si = R.seg_at(t)
    seg = R.SEGS[si]
    if seg["id"] == "recap":
        return recap_frame(t, si, seg)
    if seg["id"] == "outro":
        return X.explainer_frame(t)
    bi, beat, bstart = R.beat_at(si, t)
    lt = t - bstart
    cold = X.COLD and seg["id"] == "hook"
    if cold:
        lt = t
    theme = "dark" if cold else page_theme(seg, bi)
    fr = E.base(theme, t)
    if not cold and lt < 0.35 and not (bi == 0):                 # page wipe between beats of a story
        prev_theme = page_theme(seg, bi - 1)
        if prev_theme != theme:
            q = ease(lt / 0.35)
            old = E.base(prev_theme, t)
            old.alpha_composite(fr.crop((0, 0, max(1, int(FW * q)), FH)), (0, 0))
            fr = old
    d = ImageDraw.Draw(fr, "RGBA")
    sc = beat.get("scene") or {"type": "icons", "items": [{"icon": "red_question_mark", "label": ""}]}
    key = f"{seg['id']}-{bi}"
    if cold:
        E.ed_hook(fr, d, sc, lt, t, theme, key)
        roadmap(fr, lt)
        E.headline(fr, beat, seg, max(0.0, lt - 0.9), theme)
        cur, done = 0, 0
    else:
        starts = R.beat_starts(si) if seg.get("beats") else [bstart]
        bend = starts[bi + 1] if bi + 1 < len(starts) else R.TL["segments"][si]["end"]
        nb = len(seg.get("beats") or [1])
        seg0 = R.TL["segments"][si]["start"]
        ch_lt = t - seg0                                          # chapter stamp is timed from the story's real start
        wait = (0.75 + max(0.0, seg0 - bstart)) if bi == 0 else 0.0
        tl = lt - wait                                            # story text waits for the chapter stamp
        data = F.is_data(sc)                                      # data beat -> flat explainer page, else poster page
        if not data:
            E.ghost_word(fr, ((beat.get("head") or [""])[0].split() or [""])[0], theme, lt)
        red_thread(fr, tl, key)
        if data:
            F.data_scene(fr, d, sc, max(0.0, tl), t)
        else:
            E.SCENES.get(sc.get("type"), E.ed_icons)(fr, d, sc, max(0.0, tl), t, theme, key)
        E.corner(fr, seg, bi, nb, theme, lt)
        if tl > 0:
            (F.flat_text if data else (lambda f_, p_, l_, d_, th_: E.story_text(f_, p_, l_, d_, th_)))(
                *((fr, E.phrases_for(beat, seg), tl, bend - bstart - wait) + (() if data else (theme,))))
        if bi == 0 and ch_lt >= 0:
            chapter(fr, seg, ch_lt, theme)
        open_loop(fr, si, t)
        cur = NEWS_IDX[seg["id"]]
        done = cur
        caption(fr, si, t)
    topbar(fr, t, theme)
    map_strip(fr, t, cur, done)
    if cold and lt < 0.25:
        fr.alpha_composite(Image.new("RGBA", (FW, FH), (255, 255, 255, int(230 * (1 - lt / 0.25)))))
    return E.grain(fr, t)


R.render_frame = story_frame

if __name__ == "__main__":
    R.main()
