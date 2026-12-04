"""Flat data pages for the Story Map look (1 Dec 2026): the explainer-trader half of the fusion.

Dotted cream paper, ink line-art, ONE blue + red accent, HUGE condensed caps (Anton) with small blue spaced-caps
labels, and simple physical metaphors that move: a seesaw that tips to the heavier number, a dot grid that fills,
two line-art buildings with a crate riding a red line between them, a calendar card that flips in, numbered step
cards ending in a red box. Our mascot stands beside the drawing as the presenter (mouth synced to the voice).
Studied (not copied) from the trader-explainer reels the owner shared; our own drawings, data and words.
"""
import math, re
from PIL import Image, ImageDraw, ImageOps
import editorial as E
from character import draw_presenter

X, R = E.X, E.R
FW, FH = E.FW, E.FH
RED, ease, pop = E.RED, E.ease, E.pop
BLUE = (46, 86, 214)
INK = (22, 20, 18)
GREY = (150, 146, 138)
CREAM = (250, 247, 240)
ANTON = lambda s: E.F("Anton-Regular", s)
MONO = E.MONO_F
BASE_Y = 1540                     # ground line of the drawings


def spaced(t):
    return " ".join(t.upper())


def num_of(v):
    m = re.search(r"[-+]?\d[\d,]*\.?\d*", v or "")
    return float(m.group().replace(",", "")) if m else None


def ground(d, x0, x1, k=1.0):
    d.line([(x0, BASE_Y), (x0 + (x1 - x0) * k, BASE_Y)], fill=INK + (255,), width=4)
    for x in range(int(x0) + 20, int(x0 + (x1 - x0) * k), 46):
        d.line([(x, BASE_Y + 8), (x, BASE_Y + 22)], fill=GREY + (200,), width=2)


# ---------------------------------------------------------------- presenter
def presenter(fr, t, x=150, k=1.0):
    if k <= 0:
        return
    segs = R.TL["segments"]
    speaking = any(s["start"] <= t <= s["end"] for s in segs)
    pose = {"mode": "stand", "sit": 0, "mouth": R.mouth_at(t, speaking), "blink": 1.0 if (t % 3.3) < 0.12 else 0.0,
            "gesture": 0.8, "wave": 4 * math.sin(t * 5), "bob": math.sin(t * 2.4) * 3, "look": 0.4, "case": False}
    im = draw_presenter(pose, 0.62)
    bb = im.getbbox()
    im = im.crop(bb)
    if k < 1:
        im.putalpha(im.getchannel("A").point(lambda a: int(a * k)))
    d = ImageDraw.Draw(fr, "RGBA")
    d.ellipse([x - 90, BASE_Y - 12, x + 90, BASE_Y + 12], fill=(0, 0, 0, 50))
    fr.alpha_composite(im, (int(x - im.width / 2), int(BASE_Y - im.height + 6 + 30 * (1 - k))))


# ---------------------------------------------------------------- scenes
def seesaw(fr, d, sc, lt, t):
    """compare: the heavier number sinks."""
    L, Rr = sc.get("left", {}), sc.get("right", {})
    a, b = num_of(L.get("value")), num_of(Rr.get("value"))
    tilt = 0.0
    if a is not None and b is not None and a != b:
        tilt = 7 if a > b else -7                                  # degrees, left side down when a is bigger
    ang = math.radians(tilt * ease((lt - 0.9) / 0.8) + 2.5 * math.sin(lt * 3) * max(0.0, 1 - lt / 2.5) * 0.3)
    cx, cy, half = 690, BASE_Y - 150, 255
    ground(d, 300, 1030, ease(lt / 0.4))
    d.polygon([(cx, cy + 6), (cx - 70, BASE_Y), (cx + 70, BASE_Y)], outline=INK + (255,), fill=CREAM + (255,), width=5)
    ex, ey = half * math.cos(ang), half * math.sin(ang)
    p0, p1 = (cx - ex, cy + ey), (cx + ex, cy - ey)
    d.line([p0, p1], fill=INK + (255,), width=8)
    for (px, py), it, delay in ((p0, L, 0.3), (p1, Rr, 0.55)):
        k = pop(lt, delay)
        if k <= 0:
            continue
        w, h = 150 * min(1.0, k), 90 * min(1.0, k)
        col = RED if it.get("tone") == "down" else BLUE
        d.rectangle([px - w / 2, py - h - 6, px + w / 2, py - 6], fill=CREAM + (255,), outline=INK + (255,), width=4)
        if w > 40 and h > 40:                                     # inner frame only once the pan has grown
            d.rectangle([px - w / 2 + 10, py - h + 4, px + w / 2 - 10, py - 16], outline=col + (255,), width=3)
        val = it.get("value", "")
        f = ANTON(100)
        while d.textlength(val, font=f) > 230 and f.size > 44:
            f = ANTON(f.size - 6)
        d.text((px, py - h - 30), val, font=f, fill=INK + (255,), anchor="ms")
        d.text((px, py - h - 30 - f.size - 6), spaced(it.get("label", ""))[:28], font=MONO(22), fill=BLUE + (255,), anchor="ms")
        if it.get("tone") in ("up", "down"):
            ax, ay = px - w / 2 - 30, py - h / 2
            up = it["tone"] == "up"
            colr = (34, 160, 90) if up else RED
            d.line([(ax, ay + 30), (ax, ay - 30)], fill=colr + (255,), width=10)
            tip = ay - 50 if up else ay + 50
            d.polygon([(ax, tip), (ax - 20, ay - 26 if up else ay + 26), (ax + 20, ay - 26 if up else ay + 26)], fill=colr + (255,))


def dotgrid(fr, d, sc, lt, t):
    """bignum: a huge number + a grid of dots that fills, framed in red."""
    val = sc.get("value", "")
    k = pop(lt, 0.2)
    if k > 0:
        f = ANTON(170)
        while d.textlength(val, font=f) > 700 and f.size > 90:
            f = ANTON(f.size - 10)
        d.text((310, 1070 + 30 * (1 - min(1.0, k))), val, font=f, fill=INK + (int(255 * min(1.0, k)),), anchor="ls")
        d.text((314, 1090), spaced(sc.get("label", ""))[:40], font=MONO(24), fill=BLUE + (255,), anchor="la")
    cols, rows, gap = 12, 5, 56
    gx, gy = 340, 1180
    n = cols * rows
    fill_n = int(n * min(1.0, max(0.0, (lt - 0.6) / 1.2)))
    hi = int(n * 0.65)
    for i in range(n):
        r, c = divmod(i, cols)
        x, y = gx + c * gap, gy + r * gap
        if i < fill_n:
            d.ellipse([x - 15, y - 15, x + 15, y + 15], outline=BLUE + (255,), width=3, fill=(BLUE if i < hi else CREAM) + (255,))
            d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=(CREAM if i < hi else BLUE) + (255,))
        else:
            d.ellipse([x - 15, y - 15, x + 15, y + 15], outline=GREY + (120,), width=2)
    q = ease((lt - 1.9) / 0.5)
    if q > 0:
        x0, y0 = gx - 28, gy - 28
        x1, y1 = gx + (cols - 1) * gap + 28, gy + ((hi - 1) // cols) * gap + 28
        d.line([(x0, y0), (x0 + (x1 - x0) * q, y0)], fill=RED + (255,), width=5)
        if q > 0.5:
            d.rectangle([x0, y0, x1, y1], outline=RED + (int(255 * (q - 0.5) * 2),), width=5)


def tower(d, x, w, h, k, label, shade=(214, 210, 202)):
    hh = h * ease(k)
    if hh <= 2:
        return BASE_Y
    top = BASE_Y - hh
    d.rectangle([x - w / 2, top, x + w / 2, BASE_Y], fill=shade + (255,), outline=INK + (255,), width=4)
    for yy in range(int(top) + 18, BASE_Y - 20, 30):
        for xx in range(int(x - w / 2) + 16, int(x + w / 2) - 14, 22):
            d.rectangle([xx, yy, xx + 10, yy + 14], fill=(80, 78, 74, 255))
    if k > 0.8 and label:
        d.text((x, BASE_Y + 34), spaced(label)[:30] if len(label) < 14 else label.upper()[:30], font=MONO(22),
               fill=INK + (255,), anchor="ma")
    return top


def buildings_flow(fr, d, sc, lt, t):
    """flow: two line-art towers; a crate with the amount rides a right-angle red line from A to B."""
    a, b = sc.get("from", {}), sc.get("to", {})
    ground(d, 240, 1030, ease(lt / 0.4))
    ta = tower(d, 420, 190, 330, (lt - 0.2) / 0.5, a.get("label", ""))
    tb = tower(d, 860, 230, 430, (lt - 0.45) / 0.5, b.get("label", ""), (196, 192, 184))
    if lt < 0.9:
        return
    path = [(420, ta - 10), (420, 960), (860, 960), (860, tb - 10)]
    seglen = [math.dist(path[i], path[i + 1]) for i in range(3)]
    tot = sum(seglen)
    L = tot * ease((lt - 0.9) / 1.0)
    pts, rem = [path[0]], L
    for i in range(3):
        if rem <= 0:
            break
        f = min(1.0, rem / seglen[i])
        pts.append((path[i][0] + (path[i + 1][0] - path[i][0]) * f, path[i][1] + (path[i + 1][1] - path[i][1]) * f))
        rem -= seglen[i]
    d.line(pts, fill=RED + (255,), width=6)
    cx, cy = pts[-1]
    chip = sc.get("chip", "")
    if chip:                                                      # the crate rides the line
        f = ANTON(54)
        w = d.textlength(chip, font=f) + 40
        d.rectangle([cx - w / 2, cy - 92, cx + w / 2, cy - 12], fill=(222, 190, 120, 255), outline=INK + (255,), width=4)
        d.line([(cx - w / 2, cy - 52), (cx + w / 2, cy - 52)], fill=INK + (120,), width=2)
        d.text((cx, cy - 52), chip, font=f, fill=INK + (255,), anchor="mm")


def calendar_card(d, cx, cy, top, big, k, w=240):
    if k <= 0.15:
        return
    s = min(1.0, k)
    w, h = w * s, w * 1.08 * s
    x0, y0 = cx - w / 2, cy - h / 2
    d.rectangle([x0 + 8, y0 + 10, x0 + w + 8, y0 + h + 10], fill=(0, 0, 0, 40))
    d.rectangle([x0, y0, x0 + w, y0 + h], fill=CREAM + (255,), outline=INK + (255,), width=4)
    d.rectangle([x0, y0, x0 + w, y0 + h * 0.26], fill=BLUE + (255,), outline=INK + (255,), width=4)
    for rx in (x0 + w * 0.28, x0 + w * 0.72):
        d.line([(rx, y0 - 16), (rx, y0 + 14)], fill=INK + (255,), width=6)
    d.text((cx, y0 + h * 0.13), top.upper()[:9], font=E.BODYB_F(int(34 * s)), fill=(255, 255, 255), anchor="mm")
    f = ANTON(int(130 * s))
    while d.textlength(big, font=f) > w - 30 and f.size > 30:
        f = ANTON(f.size - 6)
    d.text((cx, y0 + h * 0.63), big, font=f, fill=INK + (255,), anchor="mm")


MONTHS = "JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split()


def date_parts(label):
    u = (label or "").upper()
    mon = next((m for m in MONTHS if m in u), None)
    nums = re.findall(r"\d+", u)
    if mon and nums:
        return mon, nums[0]
    if nums:
        return u.replace(nums[0], "").strip().split()[0] if u.replace(nums[0], "").strip() else "YEAR", nums[0]
    return None


def steps(fr, d, sc, lt, t, with_presenter):
    """icons with arrows: numbered step cards; dates become calendar cards; the last card is the red one."""
    items = sc.get("items", [])[:3]
    n = len(items)
    xs = {1: [540], 2: [330, 750], 3: [200, 540, 880]}[max(1, n)]
    w = 270 if n < 3 else 250
    cy = 1300
    ground(d, 60, 1020, ease(lt / 0.4))
    for i, (it, x) in enumerate(zip(items, xs)):
        k = pop(lt, 0.25 + 0.35 * i)
        if k <= 0.15:                                             # too small to draw yet
            continue
        dp = date_parts(it.get("label")) if it.get("icon") == "calendar" else None
        if dp:
            calendar_card(d, x, cy, dp[0], dp[1], k, w)
            continue
        last = i == n - 1 and sc.get("arrows")
        s = min(1.0, k)
        ww, hh = w * s, w * 1.08 * s
        x0, y0 = x - ww / 2, cy - hh / 2
        d.rectangle([x0 + 8, y0 + 10, x0 + ww + 8, y0 + hh + 10], fill=(0, 0, 0, 40))
        d.rectangle([x0, y0, x0 + ww, y0 + hh], fill=(RED if last else CREAM) + (255,), outline=INK + (255,), width=4)
        d.text((x0 + 18, y0 + 6), str(i + 1), font=ANTON(int(70 * s)), fill=((255, 255, 255) if last else BLUE) + (255,))
        ic = E.mono_icon(it.get("icon", "red_question_mark"), int(120 * s))
        fr.alpha_composite(ic, (int(x - ic.width / 2), int(cy - ic.height / 2 + 4)))
        lab = it.get("label", "").upper()
        f = E.BODYB_F(int(30 * s))
        while d.textlength(lab, font=f) > ww - 24 and f.size > 16:
            f = E.BODYB_F(f.size - 1)
        d.text((x, y0 + hh - 22), lab, font=f, fill=((255, 255, 255) if last else INK) + (255,), anchor="ms")
    if sc.get("arrows"):
        for i in range(n - 1):
            q = ease((lt - 0.55 - 0.35 * i) / 0.3)
            if q > 0:
                ax0, ax1 = xs[i] + w / 2 + 10, xs[i + 1] - w / 2 - 10
                d.line([(ax0, cy), (ax0 + (ax1 - ax0) * q, cy)], fill=INK + (255,), width=6)
                if q >= 1:
                    d.polygon([(ax1 + 4, cy), (ax1 - 16, cy - 14), (ax1 - 16, cy + 14)], fill=INK + (255,))


GREEN = (34, 160, 90)


def movers_board(fr, d, sc, lt, t):
    """movers (4 PM Short, 4 Dec 2026): the day's top Nifty 50 gainers and losers as a two-part board.
    sc = {"type": "movers", "label": "NIFTY 50", "gainers": [{"name", "pct"}...], "losers": [...]} (max 3 each)."""
    x0, x1 = 300, 1030
    ground(d, x0, x1, ease(lt / 0.4))
    gains, losses = sc.get("gainers", [])[:3], sc.get("losers", [])[:3]
    d.text(((x0 + x1) / 2, 905), spaced(sc.get("label") or "NIFTY 50"), font=MONO(26), fill=BLUE + (255,), anchor="ma")
    y = 945          # the board ends above the caption box (storymap CAP_Y = 1606)
    for side, rows, col, up, delay in (("TOP GAINERS", gains, GREEN, True, 0.2),
                                       ("TOP LOSERS", losses, RED, False, 0.45 + 0.25 * len(gains))):
        k = pop(lt, delay)
        if k > 0:
            a = int(255 * min(1.0, k))
            d.rectangle([x0, y, x0 + 16, y + 38], fill=col + (a,))
            d.text((x0 + 30, y - 4), side, font=ANTON(38), fill=INK + (a,))
        y += 54
        for i, r in enumerate(rows):
            k = pop(lt, delay + 0.25 * (i + 1))
            if k > 0:
                a = int(255 * min(1.0, k))
                dx = int(40 * (1 - min(1.0, k)))
                d.rectangle([x0 + dx, y, x1 + dx, y + 68], fill=CREAM + (a,), outline=INK + (a,), width=3)
                name = str(r.get("name", "")).upper()
                f = ANTON(44)
                while d.textlength(name, font=f) > 440 and f.size > 28:
                    f = ANTON(f.size - 2)
                d.text((x0 + 24 + dx, y + 34), name, font=f, fill=INK + (a,), anchor="lm")
                pct = str(r.get("pct", "")).strip().lstrip("+-−")
                pct = ("+" if up else "-") + (pct if pct.endswith("%") else pct + "%")
                d.text((x1 - 66 + dx, y + 34), pct, font=ANTON(44), fill=col + (a,), anchor="rm")
                ax, ay = x1 - 36 + dx, y + 34                     # small arrow at the row's end
                d.polygon([(ax, ay - 18), (ax - 15, ay + 12), (ax + 15, ay + 12)] if up else
                          [(ax, ay + 18), (ax - 15, ay - 12), (ax + 15, ay - 12)], fill=col + (a,))
            y += 80
        y += 14


# ---------------------------------------------------------------- routing + text style
def is_data(sc):
    ty = sc.get("type")
    if ty in ("compare", "bignum", "flow", "movers"):
        return True
    if ty == "icons":
        its = sc.get("items", [])
        return bool(sc.get("arrows")) or any(i.get("icon") == "calendar" for i in its)
    return False


def data_scene(fr, d, sc, lt, t):
    ty = sc.get("type")
    n = len(sc.get("items", []))
    if ty == "compare":
        seesaw(fr, d, sc, lt, t)
        presenter(fr, t, 140, ease((lt - 0.3) / 0.4))
    elif ty == "bignum":
        dotgrid(fr, d, sc, lt, t)
        presenter(fr, t, 140, ease((lt - 0.3) / 0.4))
    elif ty == "flow":
        buildings_flow(fr, d, sc, lt, t)
        presenter(fr, t, 140, ease((lt - 0.3) / 0.4))
    elif ty == "movers":
        movers_board(fr, d, sc, lt, t)
        presenter(fr, t, 140, ease((lt - 0.3) / 0.4))
    else:
        steps(fr, d, sc, lt, t, False)


def flat_text(fr, phs, lt, dur, y0=430):
    """Same phrase timing as the poster text, in the flat style: blue spaced caps over huge Anton caps."""
    d = ImageDraw.Draw(fr, "RGBA")
    i, ph, pt = E.phrase_at(phs, lt, dur)
    x0, y = 70, y0
    if ph["small"]:
        small = ph["small"].upper()
        f = MONO(30)
        while d.textlength(spaced(small), font=f) > FW - 140 and f.size > 18:
            f = MONO(f.size - 1)
        q = ease(pt / 0.25)
        d.text((x0, y + 12 * (1 - q)), spaced(small), font=f, fill=BLUE + (int(255 * q),))
        y += 58
    words = ph["big"].upper().split()
    t_big = 0.15
    f = ANTON(170)
    lines = E.wrap_words(d, words, f, FW - 2 * x0)
    while (len(lines) > 2 or any(d.textlength(w, font=f) > FW - 2 * x0 for w in words)) and f.size > 80:
        f = ANTON(f.size - 8)
        lines = E.wrap_words(d, words, f, FW - 2 * x0)
    lh = int(f.size * 1.12)
    k_all = 0
    for li, ln in enumerate(lines):
        tw = d.textlength(" ".join(ln), font=f)
        if ph["box"]:
            q = ease((pt - t_big) / 0.22)
            if q > 0:
                d.rectangle([x0 - 14, y + int(f.size * 0.12), x0 - 14 + (tw + 28) * q, y + int(f.size * 1.18)], fill=RED + (255,))
        x = x0
        for w in ln:
            q = ease((pt - t_big - 0.08 * k_all) / 0.2)
            if q > 0:
                s = 1 + 0.25 * (1 - q)                            # each word stamps in
                fw = ANTON(int(f.size * s))
                col = (255, 255, 255) if ph["box"] else INK
                d.text((x, y - (fw.size - f.size) * 0.5), w, font=fw, fill=col + (int(255 * q),))
            x += d.textlength(w + " ", font=f)
            k_all += 1
        if ph["underline"] and li == len(lines) - 1:
            q = min(1.0, max(0.0, (pt - t_big - 0.08 * k_all) / 0.35))
            if q > 0:
                d.line([(x0, y + f.size * 1.2), (x0 + tw * q, y + f.size * 1.2)], fill=BLUE + (255,), width=8)
        y += lh
