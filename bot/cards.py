"""Look "cards" (C, owner's pick on 4 Dec 2026 for the 12:30 PM IPO Short; also the 4:30 PM movers and 5:30 PM commodity Shorts).

A light blue-grey page with a navy top pill (brand + slot), one big white card per beat (kicker, two-line navy
headline, the beat's data as rounded bars / a huge number / icon tiles / the photo inset / movers rows), word-by-word
captions in a white pill, and the mascot in the bottom-right corner. The quote and recap become cards too, with a
blue "your turn" card and SUBSCRIBE. Run:  python cards.py preview 1 8 20 | part k n | full
"""
import math
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFilter
import looks_common as L
from looks_common import (R, FW, FH, ease, pop, PXB, PB, PSB, PM, RED, GREEN, WHITE, NAVY, BLUE)

PAGE = (238, 242, 248)
GREY = (90, 98, 120)
LIGHT = (230, 235, 245)
CARD = (60, 200, 1020, 1110)
CAP_Y = 1180
CAP_X, CAP_W = 430, 700
SUB_Y = 1450                             # small glowing SUBSCRIBE under the caption, above the Shorts title overlay                  # caption pill sits left of the mascot


def base(t):
    fr = Image.new("RGBA", (FW, FH), PAGE + (255,))
    d = ImageDraw.Draw(fr, "RGBA")
    d.rounded_rectangle([40, 50, FW - 40, 130], 40, fill=NAVY)
    d.text((80, 90), "StickBiz Brief", font=PB(32), fill=WHITE, anchor="lm")
    lab = f"{L.SLOT_TAG.get(L.slot(), 'NEWS')} · {L.time_label()}".strip(" ·")
    f = PSB(24)
    w = d.textlength(lab, font=f) + 50
    d.rounded_rectangle([FW - 56 - w, 64, FW - 56, 116], 26, fill=BLUE)
    d.text((FW - 56 - w / 2, 90), lab, font=f, fill=WHITE, anchor="mm")
    # story dots: one per story, filled as we go
    n = len(L.NEWS)
    for i, s in enumerate(L.NEWS):
        a, b = L.seg_times(s)
        x = FW / 2 - (n - 1) * 22 + i * 44
        on = t >= a
        d.ellipse([x - 9, 152, x + 9, 170], fill=(BLUE if on else (200, 208, 224)))
    return fr


def corner_mascot(fr, t, gesture=0.9, scale=0.5):
    m = L.mascot(t, scale, gesture)
    fr.alpha_composite(m, (FW - m.width - 40, FH - 40 - m.height))


def kicker_head(fr, kicker, head, lt, x=110, y=250, maxw=860):
    d = ImageDraw.Draw(fr, "RGBA")
    k = ease(lt / 0.3)
    if kicker:
        d.text((x, y), kicker.upper(), font=PSB(36), fill=BLUE + (int(255 * k),))
    yy = y + 56
    for i, line in enumerate((head or [])[:2]):
        ki = ease((lt - 0.1 * i) / 0.3)
        f = L.fit(d, line, PXB, 80, maxw, 44)
        d.text((x, yy + 20 * (1 - ki)), line, font=f, fill=(NAVY if i == 0 else BLUE) + (int(255 * ki),))
        yy += f.size * 1.2
    return yy


# ---------------------------------------------------------------- data panels
def bars(fr, rows, lt, y):
    """rows = [(label, value text)]: rounded bars on a light track, scaled to the biggest number."""
    d = ImageDraw.Draw(fr, "RGBA")
    nums = [L.num_of(v) or 0 for _, v in rows]
    top = max(nums) or 1
    cols = [RED, NAVY, BLUE]
    order = sorted(range(len(rows)), key=lambda i: -nums[i])
    for i, (lab, val) in enumerate(rows):
        k = ease((lt - 0.35 - 0.2 * i) / 0.6)
        col = cols[order.index(i) % 3]
        yy = y + i * 230
        d.text((110, yy), lab, font=L.fit(d, lab, PSB, 44, 560, 24), fill=GREY)
        d.rounded_rectangle([110, yy + 80, 970, yy + 180], 50, fill=LIGHT)
        if k > 0:
            d.rounded_rectangle([110, yy + 80, 110 + max(100, 860 * nums[i] / top * k), yy + 180], 50, fill=col)
        d.text((970, yy + 60), str(val), font=PXB(64), fill=col + (int(255 * min(1, k * 2)),), anchor="rs")


def bignum(fr, sc, lt, y):
    d = ImageDraw.Draw(fr, "RGBA")
    k = pop(lt, 0.3)
    if k <= 0:
        return
    v = str(sc.get("value", ""))
    f = L.fit(d, v, PXB, int(220 * min(1.0, 0.7 + 0.3 * k)), 860, 90)
    d.text((110, y), v, font=f, fill=NAVY)
    if sc.get("label") and k > 0.6:
        lines = L.wrap(d, sc["label"], PM(44), 860)[:2]
        for i, ln in enumerate(lines):
            d.text((114, y + f.size * 1.15 + i * 58), ln, font=PM(44), fill=GREY)


def tiles(fr, items, lt, y, arrows):
    d = ImageDraw.Draw(fr, "RGBA")
    items = items[:3]
    n = max(1, len(items))
    w = 270 if n == 3 else 360
    gap = (860 - n * w) / max(1, n - 1) if n > 1 else 0
    for i, it in enumerate(items):
        k = pop(lt, 0.3 + 0.2 * i)
        if k <= 0:
            continue
        x = 110 + i * (w + gap) if n > 1 else (FW - w) / 2
        d.rounded_rectangle([x, y, x + w, y + w + 100], 30, fill=(232, 238, 252))
        ic = L.icon(it.get("icon", "red_question_mark"), int((w - 80) * min(1.0, k)))
        fr.alpha_composite(ic, (int(x + (w - ic.width) / 2), int(y + 30 + (w - 80 - ic.width) / 2)))
        lab = it.get("label", "")
        lines = L.wrap(d, lab, PB(32), w - 30)[:2]
        for li, ln in enumerate(lines):
            d.text((x + w / 2, y + w + 10 + li * 40), ln, font=PB(32), fill=NAVY, anchor="mm")
        if arrows and i < n - 1 and k > 0.8:
            ax = x + w + gap / 2
            d.polygon([(ax - 16, y + w / 2 - 22), (ax + 16, y + w / 2), (ax - 16, y + w / 2 + 22)], fill=BLUE)


def flow(fr, sc, lt, y):
    d = ImageDraw.Draw(fr, "RGBA")
    if sc.get("chip") and lt > 0.6:
        f = PXB(54)
        tw = d.textlength(sc["chip"], font=f)
        d.rounded_rectangle([FW / 2 - tw / 2 - 34, y, FW / 2 + tw / 2 + 34, y + 84], 42, fill=RED)
        d.text((FW / 2, y + 42), sc["chip"], font=f, fill=WHITE, anchor="mm")
    tiles(fr, [sc.get("from") or {}, sc.get("to") or {}], lt, y + 130, True)


def movers(fr, sc, lt, y):
    d = ImageDraw.Draw(fr, "RGBA")
    i = 0
    n = len(sc.get("gainers", [])[:3]) + len(sc.get("losers", [])[:3])
    pitch = min(82, (CARD[3] - 80 - y - 2 * 54 - 32) / max(1, n))    # 3 + 3 rows still end above the sources line
    rh = pitch - 12
    for title, items, col, up in (("Top gainers", sc.get("gainers", [])[:3], GREEN, True),
                                  ("Top losers", sc.get("losers", [])[:3], RED, False)):
        d.text((110, y), title.upper(), font=PSB(34), fill=col)
        y += 54
        for r in items:
            k = pop(lt, 0.25 + 0.18 * i)
            i += 1
            if k > 0:
                d.rounded_rectangle([110, y, 970, y + rh], rh / 2, fill=LIGHT)
                name = str(r.get("name", ""))
                d.text((140, y + rh / 2), name, font=L.fit(d, name, PB, int(min(38, rh * 0.55)), 560, 22), fill=NAVY, anchor="lm")
                pct = str(r.get("pct", "")).strip().lstrip("+-−")
                pct = ("+" if up else "-") + (pct if pct.endswith("%") else pct + "%")
                d.text((940, y + rh / 2), pct, font=PXB(int(min(42, rh * 0.62))), fill=col, anchor="rm")
            y += pitch
        y += 16


def media_inset(fr, sc, lt, box):
    """The beat's photo/clip inside the card with rounded corners."""
    x0, y0, x1, y1 = box
    bg = {"video": sc["video"]} if sc.get("video") else {"image": sc.get("image")}
    full = L.bg_frame(bg, lt, 0.0)
    w, h = x1 - x0, y1 - y0
    s = max(w / FW, h / FH)
    im = full.resize((int(FW * s) + 1, int(FH * s) + 1))
    im = im.crop(((im.width - w) // 2, (im.height - h) // 2, (im.width - w) // 2 + w, (im.height - h) // 2 + h))
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, h - 1], 28, fill=255)
    fr.paste(im, (x0, y0), mask)
    d = ImageDraw.Draw(fr, "RGBA")
    if sc.get("label"):
        f = PSB(34)
        tw = d.textlength(sc["label"], font=f)
        d.rounded_rectangle([x0 + 24, y1 - 84, x0 + 24 + tw + 44, y1 - 26], 29, fill=NAVY + (230,))
        d.text((x0 + 46, y1 - 55), sc["label"], font=f, fill=WHITE, anchor="lm")


def data_panel(fr, sc, lt, y):
    ty = sc.get("type")
    if ty == "compare":
        bars(fr, [(sc.get(s, {}).get("label", ""), sc.get(s, {}).get("value", "")) for s in ("left", "right")], lt, y + 20)
    elif ty == "bignum":
        bignum(fr, sc, lt, y + 20)
    elif ty == "flow":
        flow(fr, sc, lt, y + 10)
    elif ty == "movers":
        movers(fr, sc, lt, y - 10)
    elif ty == "clip":
        media_inset(fr, sc, lt, (110, int(y), 970, CARD[3] - 90))
    else:
        tiles(fr, sc.get("items") or [], lt, y + 30, bool(sc.get("arrows")))


def card_footer(fr, text):
    if text:
        d = ImageDraw.Draw(fr, "RGBA")
        d.text((110, CARD[3] - 60), text, font=L.fit(d, text, PM, 26, 860, 18), fill=(140, 146, 160))


# ---------------------------------------------------------------- frames
def hook_frame(t, si, seg, beat):
    sc = beat.get("scene") or {}
    fr = base(t)
    lt = t
    k = ease(lt / 0.35)
    L.card(fr, (60, 200 + 40 * (1 - k), 1020, 900 + 40 * (1 - k)), k=k)
    d = ImageDraw.Draw(fr, "RGBA")
    head = beat.get("head") or []
    first = L.NEWS[0] if L.NEWS else {}
    kicker_head(fr, first.get("tag") or "", head[:1], lt - 0.1)
    if sc.get("value"):
        bignum(fr, sc, lt - 0.4, 430)
    d.text((110, 830), f"{len(L.NEWS)} stories · stay till the end", font=PSB(38), fill=GREY + (int(255 * ease((lt - 1.2) / 0.4)),))
    if len(head) > 1 and lt > 0.6:
        q = ease((lt - 0.6) / 0.3)
        L.card(fr, (60, 950, 1020, 1120), fill=RED, k=q)
        d = ImageDraw.Draw(fr, "RGBA")
        d.text((540, 1035), head[1], font=L.fit(d, head[1], PXB, 70, 880, 36), fill=WHITE + (int(255 * q),), anchor="mm")
    corner_mascot(fr, t, 0.9, 0.62)
    glow_button(fr, t, 60, SUB_Y, 430, 92)
    L.draw_caption(fr, si, t, CAP_Y + 30, 58, "pill", CAP_W, CAP_X)
    return fr


def story_frame(t, si, seg, bi, beat, bstart, lt):
    sc = beat.get("scene") or {}
    fr = base(t)
    k = ease(lt / 0.3) if bi == 0 else 1.0
    L.card(fr, CARD, k=k)
    i = L.NEWS_IDX.get(seg["id"], 0)
    kick = f"Story {i + 1} of {len(L.NEWS)} · {seg.get('tag') or ''}"
    y = kicker_head(fr, kick, beat.get("head"), lt)
    data_panel(fr, sc, lt, max(520, y + 30))
    card_footer(fr, sc.get("credit") if sc.get("type") == "clip" else L.sources_line(seg))
    corner_mascot(fr, t, 0.95, 0.62)
    glow_button(fr, t, 60, SUB_Y, 430, 92)
    L.draw_caption(fr, si, t, CAP_Y, 56, "pill", CAP_W, CAP_X)
    return fr


def quote_frame(t, si, seg):
    q = R.SCRIPT.get("quote") or {}
    lt = L.seg_lt(si, t)
    fr = base(t)
    d = ImageDraw.Draw(fr, "RGBA")
    lines = L.wrap(d, "“" + q.get("text", "") + "”", PXB(72), 840)[:5]
    bottom = 340 + 94 * len(lines) + 110
    L.card(fr, (60, 200, 1020, bottom), k=ease(lt / 0.4))
    d = ImageDraw.Draw(fr, "RGBA")
    d.text((110, 250), "THOUGHT OF THE DAY", font=PSB(36), fill=BLUE)
    y = 320
    for ln in lines:
        d.text((110, y), ln, font=PXB(72), fill=NAVY)
        y += 94
    d.text((110, y + 20), "— " + q.get("by", ""), font=PSB(46), fill=BLUE)
    subscribe(fr, t, bottom + 60)
    corner_mascot(fr, t, 0.3, 0.6)
    return fr


@lru_cache(maxsize=8)
def _halo(w, h, spread):
    """Soft red glow around a pill button (full strength; faded per frame)."""
    g = Image.new("RGBA", (w + 2 * spread, h + 2 * spread), RED + (0,))     # red even where clear: no grey fringe
    ImageDraw.Draw(g).rounded_rectangle([spread, spread, spread + w, spread + h], h // 2, fill=RED + (255,))
    g = g.filter(ImageFilter.GaussianBlur(spread / 2.2))
    g.putalpha(g.getchannel("A").point(lambda v: min(255, int(v * 1.6))))
    return g


@lru_cache(maxsize=4)
def _shine(h):
    """A slanted white streak that sweeps across the button."""
    s = Image.new("RGBA", (h, h), (0, 0, 0, 0))
    ImageDraw.Draw(s).polygon([(h * 0.35, 0), (h * 0.65, 0), (h * 0.45, h), (h * 0.15, h)], fill=(255, 255, 255, 110))
    return s.filter(ImageFilter.GaussianBlur(4))


def glow_button(fr, t, x, y, w, h):
    """Owner's ask (4 Dec 2026): a glowing SUBSCRIBE button so viewers are reminded to subscribe. The red glow breathes
    every 1.6 s, a shine sweeps across every 3 s and the bell rings."""
    w, h = int(w), int(h)
    q = 0.5 + 0.5 * math.sin(t * 2 * math.pi / 1.6)                 # 0..1 breathing
    spread = 34
    halo = _halo(w, h, spread)
    a = halo.getchannel("A").point(lambda v: int(v * (0.35 + 0.65 * q)))
    halo = halo.copy()
    halo.putalpha(a)
    fr.alpha_composite(halo, (int(x - spread), int(y - spread)))
    btn = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    bd = ImageDraw.Draw(btn)
    bd.rounded_rectangle([0, 0, w - 1, h - 1], h // 2, fill=RED + (255,))
    ph = (t % 3.0) / 0.7                                             # shine sweep in the first 0.7 s of every 3 s
    if ph < 1:
        btn.alpha_composite(_shine(h), (int(-h + (w + h) * ph), 0))
        mask = Image.new("L", (w, h), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, h - 1], h // 2, fill=255)
        btn.putalpha(mask)
    bs = int(h * 0.56)
    bell = L.icon("bell", bs).rotate(18 * math.sin(t * 2 * math.pi * 3) * (1 if (t % 3.0) < 0.6 else 0), resample=Image.BICUBIC)
    btn.alpha_composite(bell, (int(h * 0.32), (h - bs) // 2))
    f = PXB(int(h * 0.46))
    bd = ImageDraw.Draw(btn)
    bd.text((h * 0.32 + bs + (w - h * 0.32 - bs) / 2 - h * 0.1, h / 2), "SUBSCRIBE", font=f, fill=WHITE, anchor="mm")
    fr.alpha_composite(btn, (int(x), int(y)))


def subscribe(fr, t, y):
    glow_button(fr, t, 60, y, 520, 104)
    d = ImageDraw.Draw(fr, "RGBA")
    d.text((64, y + 104 + 30), "Daily · 8 AM · 4 PM · 9 PM", font=PSB(32), fill=GREY)


def recap_frame(t, si, seg, mode="recap"):
    """mode "brief" = the opening recap rows (17 Dec 2026), "close" = question card + SUBSCRIBE, "recap" = both."""
    lt = L.seg_lt(si, t)
    fr = base(t)
    d = ImageDraw.Draw(fr, "RGBA")
    d.text((70, 190), "Your turn" if mode == "close" else "In 10 seconds" if mode == "brief" else "Quick recap", font=PXB(70), fill=NAVY)
    items = L.recap_items()[:3] if mode != "close" else []
    a, b = L.seg_times(seg)
    dur = max(2.0, (b - a) * (0.75 if mode == "brief" else 0.55))
    y = 310
    for i, it in enumerate(items):
        k = pop(lt, 0.3 + i * dur / max(1, len(items)))
        if k > 0:
            L.card(fr, (60, y, 1020, y + 190), k=min(1, k))
            d = ImageDraw.Draw(fr, "RGBA")
            fr.alpha_composite(L.icon(it.get("icon") or "check_mark_button", 110), (100, y + 40))
            main, _, rest = it.get("text", "").partition(";")
            d.text((250, y + 40), main.strip(), font=L.fit(d, main.strip(), PXB, 50, 730, 28), fill=NAVY)
            if rest.strip():
                d.text((250, y + 112), rest.strip(), font=L.fit(d, rest.strip(), PM, 38, 730, 24), fill=GREY)
        y += 215
    if mode != "brief" and lt > (0.1 if mode == "close" else dur * 0.8):
        k = ease((lt - (0.1 if mode == "close" else dur * 0.8)) / 0.4)
        ask = L.ask_text()
        lines = L.wrap(d, ask, PXB(52), 840)[:3]
        top = y + 10
        h = 90 + 70 * len(lines) + 40
        L.card(fr, (60, top, 1020, top + h), fill=BLUE, k=k)
        d = ImageDraw.Draw(fr, "RGBA")
        d.text((110, top + 40), "YOUR TURN", font=PSB(32), fill=(210, 222, 255, int(255 * k)))
        for li, ln in enumerate(lines):
            d.text((110, top + 90 + li * 70), ln, font=PXB(52), fill=WHITE + (int(255 * k),))
        subscribe(fr, t, top + h + 40)
        corner_mascot(fr, t, 0.3, 0.55)
    L.draw_caption(fr, si, t, 1700, 50, "pill", CAP_W, CAP_X)
    ImageDraw.Draw(fr, "RGBA").text((60, FH - 50), "Not investment advice. For information only.", font=PM(24), fill=(140, 146, 160))
    return fr


def frame(t):
    si, seg, bi, beat, bstart, lt = L.story_info(t)
    if seg["id"] in ("recap", "brief", "close"):
        fr = recap_frame(t, si, seg, seg["id"])
    elif seg["id"] == "outro":
        fr = quote_frame(t, si, seg)
    elif seg["id"] == "hook":
        fr = hook_frame(t, si, seg, beat)
    else:
        fr = story_frame(t, si, seg, bi, beat, bstart, lt)
    return fr.convert("RGB")


R.render_frame = frame

if __name__ == "__main__":
    R.main()
