"""Editorial look (sample, 30 Nov 2026): the cold open and the news told like a magazine poster that builds itself.

Studied (not copied) from editorial finance/tech reels the owner likes: black-and-white cut-out subjects on charcoal or
off-white paper, ONE red accent (a big red circle or a red box behind the key words), a thin script line over a bold
sans headline that builds word by word, and small technical marks around the subject (dotted orbits, constellation
lines with red dots, hand-drawn arrows that draw themselves, mono labels, a barcode), plus film grain.

Our own content and assets only: the beat's head/kicker/note/scene from script.json, Fluent 3D icons turned black and
white, our licensed photos in grey. The quote and the recap keep the explainer look for now.
Fonts (SIL OFL, media/fonts): Great Vibes (script), Poppins (headline/body), Space Mono (labels).
Run exactly like explainer.py:  python editorial.py preview 3 10 20 | part k n | full
"""
import math, random, zlib
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps
import explainer as X

R = X.R
FW, FH, FPS = R.FW, R.FH, R.FPS
FONTS = X.MEDIA / "fonts"
RED = (226, 35, 42)
THEMES = {
    "dark": {"bg": (17, 17, 19), "glow": (44, 44, 50), "ink": (242, 240, 236), "sub": (150, 150, 156), "line": (255, 255, 255)},
    "light": {"bg": (234, 232, 227), "glow": (246, 245, 241), "ink": (20, 20, 22), "sub": (110, 108, 104), "line": (0, 0, 0)},
}
ease, pop = X.ease, X.pop


@lru_cache(maxsize=64)
def F(name, size):
    return ImageFont.truetype(str(FONTS / f"{name}.ttf"), max(1, int(size)))   # pop-in scales can round to 0


SCRIPT_F = lambda s: F("GreatVibes-Regular", s)
HEAD_F = lambda s: F("Poppins-ExtraBold", s)
BODY_F = lambda s: F("Poppins-Medium", s)
BODYB_F = lambda s: F("Poppins-Bold", s)
BIG_F = lambda s: F("Poppins-SemiBold", s)
REG_F = lambda s: F("Poppins-Regular", s)
MONO_F = lambda s: F("SpaceMono-Regular", s)


def rnd_for(key):
    return random.Random(zlib.crc32(str(key).encode()))


# ---------------------------------------------------------------- backgrounds + grain
_BG = {}


def background(theme):
    """Paper/charcoal with a soft centre glow, a faint grid and (dark) a perspective floor; slightly larger than
    the frame so it can drift."""
    if theme in _BG:
        return _BG[theme]
    th = THEMES[theme]
    W, H = FW + 120, FH + 120
    yy, xx = np.mgrid[0:H, 0:W]
    r = np.sqrt(((xx - W / 2) / (W * 0.7)) ** 2 + ((yy - H * 0.48) / (H * 0.55)) ** 2)
    k = np.clip(1 - r, 0, 1)[..., None] ** 1.4
    arr = (np.array(th["bg"]) * (1 - k) + np.array(th["glow"]) * k).astype(np.uint8)
    im = Image.fromarray(arr, "RGB").convert("RGBA")
    d = ImageDraw.Draw(im, "RGBA")
    ln = th["line"] + (14 if theme == "dark" else 22,)
    for x in range(0, W, 90):
        d.line([(x, 0), (x, H)], fill=ln, width=1)
    for y in range(0, H, 90):
        d.line([(0, y), (W, y)], fill=ln, width=1)
    if theme == "dark":                                        # perspective floor under the subject
        hy, vx = 1180, W / 2
        for i in range(-12, 13):
            d.line([(vx + i * 30, hy), (vx + i * 260, H)], fill=th["line"] + (26,), width=1)
        for j in range(1, 9):
            y = hy + (H - hy) * (j / 8) ** 1.8
            d.line([(0, y), (W, y)], fill=th["line"] + (22,), width=1)
    _BG[theme] = im
    return im


_GRAIN = []


def grain(fr, t):
    """A fixed, soft paper grain (coarse, same every frame). Changing noise every frame looked nice but made the
    video ~10x bigger (421 MB for 97 s), so the grain stays still and only the content moves."""
    if not _GRAIN:
        g = np.random.default_rng(3).normal(0, 5, (FH // 2, FW // 2)).clip(-14, 14)
        img = Image.fromarray((g + 128).astype(np.uint8), "L").resize((FW, FH), Image.BILINEAR)
        _GRAIN.append((np.asarray(img).astype(np.int16) - 128)[..., None])
    a = np.asarray(fr.convert("RGB")).astype(np.int16) + _GRAIN[0]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")


# ---------------------------------------------------------------- the subject (black-and-white cut-out)
@lru_cache(maxsize=128)
def mono_icon(name, size):
    """The scene icon. Since 2 Dec 2026 (owner: "make the images colourful, don't turn them black and white") icons
    keep their full colour; set MONO = True to get the old black-and-white editorial look back."""
    im = X.icon(name, size)
    if not MONO:
        return im
    a = im.getchannel("A")
    g = ImageOps.autocontrast(ImageOps.grayscale(im.convert("RGB")), cutoff=2)
    g = ImageOps.colorize(g, (8, 8, 10), (250, 250, 246), mid=(128, 128, 128))
    out = g.convert("RGBA")
    out.putalpha(a)
    return out


MONO = False                 # black-and-white images (the old editorial look); False = full colour (owner, 2 Dec 2026)


def subject(fr, name, cx, cy, size, k, t, theme, seed=0):
    """Grey cut-out with a soft drop shadow, floating slowly."""
    if k <= 0:
        return
    s = int(size * (0.86 + 0.14 * min(1.0, k)))
    im = mono_icon(name, s)
    cy = cy + 8 * math.sin(t * 1.3 + seed)
    sh = Image.new("RGBA", (im.width + 80, im.height + 80), (0, 0, 0, 0))
    shadow_a = Image.new("L", sh.size, 0)
    shadow_a.paste(im.getchannel("A").point(lambda a: int(a * (0.6 if theme == "dark" else 0.35) * min(1.0, k))), (40, 60))
    sh = Image.new("RGBA", sh.size, (0, 0, 0, 0))
    sh.putalpha(shadow_a.filter(ImageFilter.GaussianBlur(18)))
    fr.alpha_composite(sh, (int(cx - im.width / 2 - 40), int(cy - im.height / 2 - 40)))
    if k < 1:
        im = im.copy()
        im.putalpha(im.getchannel("A").point(lambda a: int(a * min(1.0, k))))
    fr.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))


def red_circle(d, cx, cy, r, k):
    if k <= 0:
        return
    rr = r * ease(k)
    d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=RED + (255,))


def orbit(d, cx, cy, rx, ry, t, col, k=1.0, dots=True):
    """Dotted orbit ring with a red dot riding it."""
    if k <= 0:
        return
    n = 90
    for i in range(int(n * min(1.0, k))):
        a = i / n * 2 * math.pi
        x, y = cx + rx * math.cos(a), cy + ry * math.sin(a)
        d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=col + (170,))
    if dots and k >= 1:
        a = t * 0.9
        x, y = cx + rx * math.cos(a), cy + ry * math.sin(a)
        d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=RED + (255,))


def constellation(d, key, box, lt, col, n=9):
    """Thin lines joining points around the subject, drawn one after another, with blinking red nodes."""
    rnd = rnd_for(key)
    x0, y0, x1, y1 = box
    pts = [(rnd.uniform(x0, x1), rnd.uniform(y0, y1)) for _ in range(n)]
    pts.sort(key=lambda p: p[0])
    prog = (lt - 0.3) / 1.4
    for i in range(n - 1):
        q = min(1.0, max(0.0, prog * (n - 1) - i))
        if q <= 0:
            break
        (ax, ay), (bx, by) = pts[i], pts[i + 1]
        d.line([(ax, ay), (ax + (bx - ax) * q, ay + (by - ay) * q)], fill=col + (80,), width=2)
    for i, (x, y) in enumerate(pts):
        if prog * (n - 1) >= i:
            red = i % 3 == 1
            r = 7 if red else 4
            a = 255 if not red else int(160 + 95 * abs(math.sin(lt * 3 + i)))
            d.ellipse([x - r, y - r, x + r, y + r], fill=(RED if red else col) + (a,))


def hand_arrow(d, p0, p1, bend, lt, start, col, dur=0.6, w=5):
    """A hand-drawn curved arrow that draws itself, then gets its head."""
    q = (lt - start) / dur
    if q <= 0:
        return
    q = min(1.0, q)
    (x0, y0), (x1, y1) = p0, p1
    mx, my = (x0 + x1) / 2 - (y1 - y0) * bend, (y0 + y1) / 2 + (x1 - x0) * bend
    pts = []
    N = 40
    for i in range(int(N * q) + 1):
        u = i / N
        x = (1 - u) ** 2 * x0 + 2 * (1 - u) * u * mx + u * u * x1
        y = (1 - u) ** 2 * y0 + 2 * (1 - u) * u * my + u * u * y1
        x += 2.5 * math.sin(u * 17)
        pts.append((x, y))
    if len(pts) > 1:
        d.line(pts, fill=col + (235,), width=w, joint="curve")
    if q >= 1 and len(pts) > 2:
        (ax, ay), (bx, by) = pts[-3], pts[-1]
        ang = math.atan2(by - ay, bx - ax)
        for s in (2.6, -2.6):
            d.line([(bx, by), (bx + 30 * math.cos(ang + s), by + 30 * math.sin(ang + s))], fill=col + (235,), width=w)


def barcode(d, x, y, key, col, h=46):
    rnd = rnd_for(key)
    cx = x
    while cx < x + 150:
        w = rnd.choice((2, 2, 3, 5))
        d.rectangle([cx, y, cx + w - 1, y + h], fill=col + (220,))
        cx += w + rnd.choice((2, 3, 4))


def spaced(t):
    return " ".join(t.upper())


def mono(d, x, y, text, col, size=24, anchor="la"):
    d.text((x, y), text, font=MONO_F(size), fill=col + (230,), anchor=anchor)


# ---------------------------------------------------------------- kinetic headline
def headline(fr, beat, seg, lt, theme, y0=212):
    th = THEMES[theme]
    d = ImageDraw.Draw(fr, "RGBA")
    kick = beat.get("kicker") or seg.get("tag", "")
    head = beat.get("head") or [seg.get("headline", "").upper(), ""]
    k = ease(lt / 0.4)
    if kick and k > 0:                                         # script line
        f = SCRIPT_F(92)
        while d.textlength(kick, font=f) > FW - 160 and f.size > 50:
            f = SCRIPT_F(f.size - 4)
        d.text((FW / 2, y0 + 70 + 20 * (1 - k)), kick, font=f, fill=th["ink"] + (int(255 * k),), anchor="ms")
    y = y0 + 96
    t0 = 0.25
    for li, ln in enumerate(head[:2]):
        if not ln:
            continue
        words = ln.split()
        f = HEAD_F(104)
        while d.textlength(ln, font=f) > FW - 150 and f.size > 56:
            f = HEAD_F(f.size - 4)
        sp = d.textlength(" ", font=f)
        tw = d.textlength(ln, font=f)
        x = FW / 2 - tw / 2
        asc, desc = f.getmetrics()
        lh = asc + desc
        if li == 1:                                            # the red box wipes in, then the words
            q = ease((lt - t0) / 0.3)
            if q > 0:
                d.rectangle([x - 22, y + 6, x - 22 + (tw + 44) * q, y + lh - 8], fill=RED + (255,))
            t0 += 0.2
        for wi, w in enumerate(words):
            q = ease((lt - t0 - 0.11 * wi) / 0.28)
            if q > 0:
                col = (255, 255, 255) if li == 1 else th["ink"]
                d.text((x, y + 34 * (1 - q)), w, font=f, fill=col + (int(255 * q),))
            x += d.textlength(w, font=f) + sp
        t0 += 0.11 * len(words) + 0.1
        y += lh - 6


# ---------------------------------------------------------------- note (the explanation, built word by word)
def note(fr, text, lt, dur, theme, label, y=1452):
    if not text:
        return
    th = THEMES[theme]
    d = ImageDraw.Draw(fr, "RGBA")
    k = ease((lt - 0.5) / 0.4)
    if k <= 0:
        return
    f, fb = BODY_F(40), BODYB_F(40)
    toks, inkey = [], False
    for w in text.split():
        if w.startswith("*"):
            inkey = True
        toks.append((w.replace("*", ""), inkey))
        if w.rstrip(".,;:!?").endswith("*"):
            inkey = False
    x0, maxw = 110, FW - 200
    lines, cur, cw = [], [], 0
    sp = d.textlength(" ", font=f)
    for wd, key in toks:
        tw = d.textlength(wd, font=fb if key else f)
        if cur and cw + sp + tw > maxw:
            lines.append(cur); cur, cw = [], 0
        cur.append((wd, key, tw)); cw += (sp if len(cur) > 1 else 0) + tw
    if cur:
        lines.append(cur)
    lines = lines[:3]
    mono(d, x0, y - 44, label, th["sub"], 24)
    d.rectangle([x0 - 34, y + 4, x0 - 28, y + 4 + 58 * len(lines) * k], fill=RED + (255,))
    n_words = sum(len(l) for l in lines)
    span = max(1.0, min(dur - 1.2, 0.09 * n_words + 0.6))
    i = 0
    for li, ln in enumerate(lines):
        x = x0
        ty = y + 58 * li
        for wd, key, tw in ln:
            q = ease((lt - 0.6 - span * i / max(1, n_words)) / 0.25)
            if q > 0:
                a = int(255 * q)
                if key:
                    d.text((x, ty + 10 * (1 - q)), wd, font=fb, fill=RED + (a,))
                    d.line([(x, ty + 52), (x + tw * q, ty + 52)], fill=RED + (a,), width=4)
                else:
                    d.text((x, ty + 10 * (1 - q)), wd, font=f, fill=th["ink"] + (a,))
            x += tw + sp
            i += 1


# ---------------------------------------------------------------- scenes (subject area ~ y 600..1350)
CY = 1290                    # news subjects sit low; the story text owns the upper half
CYH = 960                    # cold open centre


def label_under(d, cx, y, text, th, k, maxw=420):
    if k > 0.6 and text:
        s = spaced(text) if len(text) <= 8 else text.upper()
        f = MONO_F(26)
        while d.textlength(s, font=f) > maxw and f.size > 18:
            f = MONO_F(f.size - 1)
        d.text((cx, y), s, font=f, fill=th["ink"] + (int(255 * min(1.0, (k - 0.6) / 0.4)),), anchor="ma")


def ed_icons(fr, d, sc, lt, t, theme, key):
    th = THEMES[theme]
    items = sc.get("items", [])[:3]
    n = max(1, len(items))
    xs = {1: [540], 2: [300, 780], 3: [190, 540, 890]}[n]
    size = {1: 420, 2: 330, 3: 250}[n]
    constellation(d, key, (60, 1000, FW - 60, 1620), lt, th["line"])
    if n == 1:
        if theme == "light":
            red_circle(d, 540, CY, 250, (lt - 0.05) / 0.5)
        orbit(d, 540, CY, 300, 110, t, th["ink"], ease(lt / 0.8))
    for i, (it, x) in enumerate(zip(items, xs)):
        k = pop(lt, 0.25 + 0.3 * i)
        subject(fr, it.get("icon", "red_question_mark"), x, CY, size, k, t, theme, i)
        label_under(d, x, CY + size / 2 + 26, it.get("label", ""), th, k, {1: 700, 2: 420, 3: 300}[n])
        if sc.get("arrows") and i < n - 1:
            hand_arrow(d, (x + size * 0.32, CY - size * 0.55), (xs[i + 1] - size * 0.32, CY - size * 0.55), 0.35,
                       lt, 0.55 + 0.3 * i, th["ink"])


def ed_flow(fr, d, sc, lt, t, theme, key):
    th = THEMES[theme]
    a, b = sc.get("from", {}), sc.get("to", {})
    constellation(d, key, (60, 1000, FW - 60, 1640), lt, th["line"], 7)
    ka, kb = pop(lt, 0.2), pop(lt, 0.65)
    subject(fr, a.get("icon", "office_building"), 250, CY + 130, 290, ka, t, theme, 1)
    subject(fr, b.get("icon", "office_building"), 830, CY + 130, 290, kb, t, theme, 2)
    label_under(d, 250, CY + 300, a.get("label", ""), th, ka)
    label_under(d, 830, CY + 300, b.get("label", ""), th, kb)
    prog = ease((lt - 0.45) / 0.9)                              # red dashed arc A -> B
    if prog > 0:
        pts = [(250 + 580 * u, CY - 50 - math.sin(math.pi * u) * 170) for u in (i / 100 for i in range(101))]
        m = int(100 * prog)
        for i in range(0, m - 1, 5):
            d.line([pts[i], pts[min(i + 3, m)]], fill=RED + (255,), width=7)
        if m > 3:
            (ax, ay), (bx, by) = pts[m - 3], pts[m]
            ang = math.atan2(by - ay, bx - ax)
            d.polygon([(bx + 26 * math.cos(ang), by + 26 * math.sin(ang)), (bx + 20 * math.cos(ang + 2.4), by + 20 * math.sin(ang + 2.4)),
                       (bx + 20 * math.cos(ang - 2.4), by + 20 * math.sin(ang - 2.4))], fill=RED + (255,))
    if sc.get("chip"):
        q = pop(lt, 1.1, 0.35)
        if q > 0:
            f = HEAD_F(90 * min(1.0, 0.5 + 0.5 * q))
            tw = d.textlength(sc["chip"], font=f)
            y = CY - 330
            d.rectangle([540 - tw / 2 - 26, y, 540 + tw / 2 + 26, y + f.size * 1.18], fill=RED + (255,))
            d.text((540, y + f.size * 0.08), sc["chip"], font=f, fill=(255, 255, 255), anchor="ma")


def ed_compare(fr, d, sc, lt, t, theme, key):
    th = THEMES[theme]
    if sc.get("icon"):
        subject(fr, sc["icon"], 540, CY - 170, 230, pop(lt, 0.15), t, theme, 3)
        orbit(d, 540, CY - 170, 190, 64, t, th["ink"], ease((lt - 0.2) / 0.8))
    for side, x, delay in (("left", 280, 0.4), ("right", 800, 0.7)):
        it = sc.get(side, {})
        k = pop(lt, delay)
        if k <= 0:
            continue
        a = int(255 * min(1.0, k))
        mono(d, x, CY + 20, spaced(it.get("label", "")), th["sub"], 26, "ma")
        val = it.get("value", "")
        f = HEAD_F(130)
        while d.textlength(val, font=f) > 360 and f.size > 60:
            f = HEAD_F(f.size - 6)
        col = RED if it.get("tone") == "down" else th["ink"]
        d.text((x, CY + 70 + 30 * (1 - min(1.0, k))), val, font=f, fill=col + (a,), anchor="ma")
        if it.get("tone") in ("up", "down"):
            ty, s = CY + 262, 20
            pts = [(x, ty - s), (x - s, ty + s * 0.7), (x + s, ty + s * 0.7)] if it["tone"] == "up" else                   [(x, ty + s), (x - s, ty - s * 0.7), (x + s, ty - s * 0.7)]
            d.polygon(pts, fill=RED + (a,))
        if it.get("note"):
            mono(d, x, CY + 300, it["note"].upper(), th["sub"], 22, "ma")
    if lt > 0.6:
        d.text((540, CY + 170), "vs", font=SCRIPT_F(90), fill=RED + (255,), anchor="mm")
    d.line([(540, CY + 10), (540, CY + 90)], fill=th["sub"] + (160,), width=2)


def ed_bignum(fr, d, sc, lt, t, theme, key):
    th = THEMES[theme]
    red_circle(d, 540, CY - 60, 270, (lt - 0.05) / 0.55)
    orbit(d, 540, CY - 60, 360, 120, t, th["ink"], ease((lt - 0.4) / 0.8))
    subject(fr, sc.get("icon", "chart_increasing"), 540, CY - 60, 380, pop(lt, 0.2), t, theme, 4)
    k = pop(lt, 0.55)
    if k > 0:
        val = sc.get("value", "")
        f = HEAD_F(120 * min(1.0, 0.6 + 0.4 * k))
        while d.textlength(val, font=f) > FW - 200 and f.size > 70:
            f = HEAD_F(f.size - 6)
        tw = d.textlength(val, font=f)
        y = CY + 180
        d.rectangle([540 - tw / 2 - 28, y, 540 + tw / 2 + 28, y + f.size * 1.12], fill=th["ink"] + (255,))
        d.text((540, y + f.size * 0.06), val, font=f, fill=th["bg"] + (255,), anchor="ma")
        if sc.get("label") and k > 0.8:
            mono(d, 540, y + f.size * 1.12 + 20, spaced(sc["label"]) if len(sc["label"]) < 16 else sc["label"].upper(), th["sub"], 26, "ma")


def ed_clip(fr, d, sc, lt, t, theme, key):
    th = THEMES[theme]
    k = ease(lt / 0.45)
    W, H = 900, 600
    x0, y0 = (FW - W) // 2, 930 + int(30 * (1 - k))
    if sc.get("video"):
        fdir, n = R.video_frames(f"../media/videos/{sc['video']}.mp4")
        i = (int(sc.get("start", 0) * FPS) + int(lt * FPS)) % max(1, n)
        im = Image.open(fdir / f"{i + 1:04d}.jpg").convert("RGB")
    else:
        im = Image.open(X.MEDIA / "images" / f"{sc.get('image')}.jpg").convert("RGB")
    s = max(W / im.width, H / im.height) * (1.04 + 0.03 * lt / 6)
    im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
    im = im.crop(((im.width - W) // 2, (im.height - H) // 2, (im.width - W) // 2 + W, (im.height - H) // 2 + H))
    im = (ImageOps.grayscale(im) if MONO else im)                       # full colour unless MONO
    im = ImageOps.autocontrast(im, cutoff=1).convert("RGBA")
    im.putalpha(int(255 * k))
    fr.alpha_composite(im, (x0, y0))
    d.rectangle([x0 - 1, y0 - 1, x0 + W, y0 + H], outline=th["ink"] + (int(200 * k),), width=2)
    for cx, cy in ((x0 - 16, y0 - 16), (x0 + W + 16, y0 - 16), (x0 - 16, y0 + H + 16), (x0 + W + 16, y0 + H + 16)):
        d.line([(cx - 12, cy), (cx + 12, cy)], fill=th["ink"] + (200,), width=2)
        d.line([(cx, cy - 12), (cx, cy + 12)], fill=th["ink"] + (200,), width=2)
    if sc.get("label") and k > 0.9:
        f = BODYB_F(34)
        tw = d.textlength(sc["label"].upper(), font=f)
        d.rectangle([x0, y0 + H - 70, x0 + tw + 40, y0 + H], fill=RED + (255,))
        d.text((x0 + 20, y0 + H - 62), sc["label"].upper(), font=f, fill=(255, 255, 255))
    if sc.get("credit"):
        mono(d, x0 + W, y0 + H + 12, sc["credit"], th["sub"], 18, "ra")
    hand_arrow(d, (x0 + W - 40, y0 - 90), (x0 + W - 150, y0 + 60), -0.3, lt, 0.7, (RED if theme == "light" else th["ink"]))


SCENES = {"icons": ed_icons, "flow": ed_flow, "compare": ed_compare, "bignum": ed_bignum, "clip": ed_clip}


# ---------------------------------------------------------------- cold open
def ed_hook(fr, d, sc, lt, t, theme, key):
    th = THEMES[theme]
    red_circle(d, 540, CYH - 40, 330, (lt - 0.1) / 0.5)
    orbit(d, 540, CYH - 40, 430, 140, t, th["ink"], ease((lt - 0.5) / 0.8))
    subject(fr, sc.get("icon", "chart_increasing"), 540, CYH - 60, 400, pop(lt, 0.3), t, theme, 5)
    T0, TI = 0.6, 0.82
    if lt > T0:
        q = min(1.0, (lt - T0) / (TI - T0))
        s = 1 + 1.4 * (1 - ease(q))
        val = sc.get("value", "")
        f = HEAD_F(200 * s)
        while d.textlength(val, font=f) > (FW - 140) * s and f.size > 80:
            f = HEAD_F(f.size - 8)
        tw = d.textlength(val, font=f)
        y = CYH + 230
        a = int(255 * min(1.0, q * 1.5))
        if q >= 1:
            d.rectangle([540 - tw / 2 - 30, y, 540 + tw / 2 + 30, y + f.size * 1.1], fill=th["ink"] + (255,))
            d.text((540, y + f.size * 0.05), val, font=f, fill=RED + (255,), anchor="ma")
        else:
            d.text((540, y + f.size * 0.05), val, font=f, fill=th["ink"] + (a,), anchor="ma")
    if sc.get("label") and lt > 1.1:
        mono(d, 540, CYH + 490, spaced(sc["label"]) if len(sc["label"]) < 18 else sc["label"].upper(), th["sub"], 26, "ma")


def teaser(fr, lt, theme):
    th = THEMES[theme]
    others = [s for s in R.SEGS if s["id"] not in ("hook", "outro", "recap")][1:]
    if not others or lt < 1.4:
        return
    d = ImageDraw.Draw(fr, "RGBA")
    k = ease((lt - 1.4) / 0.4)
    y = 1600 + 20 * (1 - k)
    mono(d, 540, y, f"+{len(others)} MORE STORIES  ·  STAY TILL THE END", th["ink"], 26, "ma")
    xs = [540 + (i - (len(others) - 1) / 2) * 120 for i in range(len(others))]
    for i, (s, x) in enumerate(zip(others, xs)):
        name = "red_question_mark"
        for b in s.get("beats") or []:
            ic = b.get("scene") or {}
            nm = ic.get("icon") or (ic.get("items") or [{}])[0].get("icon") or (ic.get("from") or {}).get("icon")
            if nm:
                name = nm
                break
        q = pop(lt, 1.6 + 0.12 * i, 0.3)
        if q > 0:
            im = mono_icon(name, int(70 * min(1.15, q)))
            fr.alpha_composite(im, (int(x - im.width / 2), int(y + 50)))


# ---------------------------------------------------------------- decor + frame
def decor(fr, seg, bi, nb, theme, lt):
    th = THEMES[theme]
    d = ImageDraw.Draw(fr, "RGBA")
    a = ease(lt / 0.5)
    if a <= 0:
        return
    mono(d, 60, 600, f"FIG.{bi + 1:02d}/{nb:02d}", th["sub"], 22)
    mono(d, 60, 628, (seg.get("tag") or "").upper()[:22], th["sub"], 22)
    barcode(d, FW - 220, 596, seg["id"], th["ink"])
    mono(d, FW - 220, 650, R.SCRIPT.get("date_label", "")[:16].upper(), th["sub"], 18)
    for x, y in ((40, 580), (FW - 40, 580), (40, 1380), (FW - 40, 1380)):
        d.line([(x - 10, y), (x + 10, y)], fill=th["sub"] + (180,), width=2)
        d.line([(x, y - 10), (x, y + 10)], fill=th["sub"] + (180,), width=2)
    mono(d, FW / 2, 1860, "STICKBIZ BRIEF  ·  FOR INFORMATION ONLY", th["sub"], 20, "ma")


NEWS_IDS = None

# ---------------------------------------------------------------- v2: the narration IS the design
def phrases_for(beat, seg):
    """Head phrase (script kicker + bold head), then the note split into (small connector, giant key phrase) pairs:
    'Both indices ended *more than 2% higher* to close *November* ...' -> ('both indices ended', 'more than 2% higher'),
    ('to close', 'november'), ('', 'on a strong note.')."""
    out = [{"small": beat.get("kicker") or seg.get("tag", ""), "big": " ".join(h for h in (beat.get("head") or []) if h).lower(),
            "script": True, "w": 4}]
    cur, keyw, inkey = [], [], False
    for w in (beat.get("note") or "").split():
        if w.startswith("*"):
            inkey = True
        (keyw if inkey else cur).append(w.replace("*", ""))
        if inkey and w.rstrip(".,;:!?").endswith("*"):
            inkey = False
            out.append({"small": " ".join(cur), "big": " ".join(keyw), "script": False, "w": len(cur) + len(keyw)})
            cur, keyw = [], []
    if cur:
        out.append({"small": "", "big": " ".join(cur), "script": False, "w": len(cur)})
    for i, ph in enumerate(out):
        ph["big"] = ph["big"].lower().rstrip(",;:")
        if not ph["script"]:
            ph["small"] = ph["small"].lower()
        ph["box"] = any(c.isdigit() for c in ph["big"]) or i == 0       # numbers + the head get the red box
        ph["underline"] = not ph["box"] and i % 2 == 1
    return out


def phrase_at(phs, lt, dur):
    head_d = min(max(1.4, dur * 0.3), 2.4)
    rest = max(0.5, dur - head_d)
    tot = sum(p["w"] for p in phs[1:]) or 1
    t0 = 0.0
    for i, p in enumerate(phs):
        dd = head_d if i == 0 else rest * p["w"] / tot
        if lt < t0 + dd or i == len(phs) - 1:
            return i, p, lt - t0
        t0 += dd


def wrap_words(d, words, f, maxw):
    lines, cur = [], []
    for w in words:
        if cur and d.textlength(" ".join(cur + [w]), font=f) > maxw:
            lines.append(cur)
            cur = []
        cur.append(w)
    if cur:
        lines.append(cur)
    return lines


def story_text(fr, phs, lt, dur, theme, y0=430):
    th = THEMES[theme]
    d = ImageDraw.Draw(fr, "RGBA")
    i, ph, pt = phrase_at(phs, lt, dur)
    x0 = 70
    y = y0
    if ph["small"]:                                            # small line, word by word
        f = SCRIPT_F(88) if ph["script"] else REG_F(52)
        col = th["ink"] if ph["script"] else th["sub"]
        x = x0
        for wi, w in enumerate(ph["small"].split()):
            q = ease((pt - 0.07 * wi) / 0.22)
            if q > 0:
                d.text((x, y + 18 * (1 - q)), w, font=f, fill=col + (int(255 * q),))
            x += d.textlength(w + " ", font=f)
        y += (96 if ph["script"] else 74)
    words = ph["big"].split()
    t_big = 0.07 * len(ph["small"].split()) + 0.08
    f = BIG_F(150)
    lines = wrap_words(d, words, f, FW - 2 * x0)
    while (len(lines) > 2 or any(d.textlength(w, font=f) > FW - 2 * x0 for w in words)) and f.size > 80:
        f = BIG_F(f.size - 8)
        lines = wrap_words(d, words, f, FW - 2 * x0)
    lh = int(f.size * 1.08)
    drift = -6 * pt                                             # the line keeps easing left while it is read
    k_all = 0
    for li, ln in enumerate(lines):
        tw = d.textlength(" ".join(ln), font=f)
        if ph["box"]:
            q = ease((pt - t_big) / 0.25)
            if q > 0:
                d.rectangle([x0 - 16 + drift, y + int(f.size * 0.16), x0 - 16 + drift + (tw + 32) * q, y + int(f.size * 1.16)],
                            fill=RED + (255,))
        x = x0 + drift
        for w in ln:
            q = ease((pt - t_big - 0.09 * k_all) / 0.26)
            if q > 0:
                col = (255, 255, 255) if ph["box"] else th["ink"]
                d.text((x + 60 * (1 - q), y), w, font=f, fill=col + (int(255 * q),))
            x += d.textlength(w + " ", font=f)
            k_all += 1
        if ph["underline"] and li == len(lines) - 1:              # hand-drawn red underline under the last line
            q = min(1.0, max(0.0, (pt - t_big - 0.09 * k_all) / 0.4))
            if q > 0:
                pts = [(x0 + drift + tw * u * q, y + f.size * 1.14 + 6 * math.sin(u * 9 + 1)) for u in (s / 30 for s in range(31))]
                d.line(pts, fill=RED + (255,), width=7, joint="curve")
        y += lh


def corner(fr, seg, bi, nb, theme, lt):
    """Small editorial label block top-left + a circled beat number top-right."""
    th = THEMES[theme]
    d = ImageDraw.Draw(fr, "RGBA")
    a = int(255 * ease(lt / 0.4))
    if a <= 0:
        return
    tag = (seg.get("tag") or "").upper().replace("\u00b7", " ").split()
    mono(d, 70, 222, "STICKBIZ BRIEF / " + R.SCRIPT.get("date_label", "").upper()[:14], th["sub"], 18)
    lines = [" ".join(tag[:2]), " ".join(tag[2:4])] if len(tag) > 2 else [" ".join(tag)]
    for i, ln in enumerate(l for l in lines if l):
        d.text((70, 250 + 46 * i), ln, font=BODYB_F(40), fill=th["ink"] + (a,))
    cx, cy, r = FW - 110, 280, 42
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=th["ink"] + (a,), width=3)
    d.text((cx, cy), f"{bi + 1:02d}", font=MONO_F(30), fill=th["ink"] + (a,), anchor="mm")
    mono(d, cx, cy + r + 10, f"OF {nb:02d}", th["sub"], 16, "ma")
    mono(d, FW / 2, 1860, "FOR INFORMATION ONLY / NOT INVESTMENT ADVICE", th["sub"], 18, "ma")


def ghost_word(fr, text, theme, lt):
    """Dark pages: one huge, barely-there word behind the subject."""
    if theme != "dark" or not text:
        return
    lay = Image.new("RGBA", (FW, FH), (0, 0, 0, 0))
    ImageDraw.Draw(lay).text((FW / 2 - 40 * lt, 1180), text.upper()[:6], font=HEAD_F(560), fill=(255, 255, 255, 255), anchor="mm")
    lay.putalpha(lay.getchannel("A").point(lambda a: int(a * 0.07 * ease(lt / 0.6))))
    fr.alpha_composite(lay)


IDLE_N = 30


def tiny_person(fr, x, t, theme, k):
    """Our CC0 man, small, looking up at the big subject (scale contrast)."""
    if k <= 0:
        return
    p = X.MEDIA / "toons" / "runner3d" / f"idle_{int(t * 3) % IDLE_N:02d}.png"
    if not p.exists():
        return
    im = Image.open(p).convert("RGBA")
    h = 190
    im = im.resize((int(im.width * h / im.height), h), Image.LANCZOS)
    g = (ImageOps.grayscale(im.convert("RGB")).convert("RGBA") if MONO else im.copy())
    g.putalpha(im.getchannel("A").point(lambda a: int(a * min(1.0, k))))
    ImageDraw.Draw(fr, "RGBA").ellipse([x - 40, 1688, x + 40, 1702], fill=(0, 0, 0, 70))
    fr.alpha_composite(g, (int(x - g.width / 2), 1700 - g.height))


def beat_theme(seg, bi):
    global NEWS_IDS
    if NEWS_IDS is None:
        NEWS_IDS = [s["id"] for s in R.SEGS if s["id"] not in ("hook", "outro", "recap")]
    return "dark" if (NEWS_IDS.index(seg["id"]) + bi) % 2 == 0 else "light"



def theme_for(seg):
    global NEWS_IDS
    if NEWS_IDS is None:
        NEWS_IDS = [s["id"] for s in R.SEGS if s["id"] not in ("hook", "outro", "recap")]
    if seg["id"] == "hook":
        return "dark"
    return "dark" if NEWS_IDS.index(seg["id"]) % 2 == 0 else "light"


def base(theme, t):
    big = background(theme)
    ox = 60 + 50 * math.sin(t * 0.13)
    oy = 60 + 50 * math.cos(t * 0.11)
    return big.crop((int(ox), int(oy), int(ox) + FW, int(oy) + FH)).copy()


def editorial_frame(t):
    si = R.seg_at(t)
    seg = R.SEGS[si]
    if seg["id"] in ("outro", "recap"):
        return X.explainer_frame(t)
    bi, beat, bstart = R.beat_at(si, t)
    lt = t - bstart
    cold = X.COLD and seg["id"] == "hook"
    if cold:
        lt = t
    theme = "dark" if cold else beat_theme(seg, bi)
    fr = base(theme, t)
    if not cold and lt < 0.35:                                   # every beat: the new page wipes over the old one
        if bi > 0:
            prev_theme = beat_theme(seg, bi - 1)
        elif si > 0 and R.SEGS[si - 1]["id"] not in ("outro", "recap"):
            pseg = R.SEGS[si - 1]
            prev_theme = "dark" if pseg["id"] == "hook" else beat_theme(pseg, len(pseg.get("beats") or [1]) - 1)
        else:
            prev_theme = theme
        if prev_theme != theme:
            q = ease(lt / 0.35)
            old = base(prev_theme, t)
            old.alpha_composite(fr.crop((0, 0, max(1, int(FW * q)), FH)), (0, 0))
            fr = old
    d = ImageDraw.Draw(fr, "RGBA")
    sc = beat.get("scene") or {"type": "icons", "items": [{"icon": "red_question_mark", "label": ""}]}
    key = f"{seg['id']}-{bi}"
    if cold:
        ed_hook(fr, d, sc, lt, t, theme, key)
        teaser(fr, lt, theme)
        headline(fr, beat, seg, max(0.0, lt - 0.9), theme)
    else:
        starts = R.beat_starts(si) if seg.get("beats") else [bstart]
        bend = starts[bi + 1] if bi + 1 < len(starts) else R.TL["segments"][si]["end"]
        nb = len(seg.get("beats") or [1])
        ghost_word(fr, ((beat.get("head") or [""])[0].split() or [""])[0], theme, lt)
        SCENES.get(sc.get("type"), ed_icons)(fr, d, sc, lt, t, theme, key)
        single = sc.get("type") in ("bignum", "compare") or (sc.get("type") == "icons" and len(sc.get("items", [])) == 1)
        if theme == "light" and single:
            tiny_person(fr, 960, t, theme, ease((lt - 0.6) / 0.4))
        corner(fr, seg, bi, nb, theme, lt)
        story_text(fr, phrases_for(beat, seg), lt, bend - bstart, theme)
    X.topbar(fr, t)
    X.scroller(fr, t)
    if cold and lt < 0.25:
        fr.alpha_composite(Image.new("RGBA", (FW, FH), (255, 255, 255, int(230 * (1 - lt / 0.25)))))
    return grain(fr, t)


R.render_frame = editorial_frame

if __name__ == "__main__":
    R.main()
