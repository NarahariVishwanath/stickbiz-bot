"""Look "newsroom" (B, owner's pick on 4 Dec 2026 for the 8 AM / 4 PM / 9 PM news Shorts).

A real photo or clip fills every frame (darkened, slow pan), with a red tag + brand line at the top, a huge two-line
headline (white + yellow), the beat's numbers as big bars / chips, and bold word-by-word captions (said word yellow).
Since 17 Dec 2026 the recap opens the Short (rows only) and the end card has the closing question and SUBSCRIBE.
Backgrounds come from the script: segment["bg"] = {"image"|"video": slug} (picked by build_script.py, credited in
the description). Run:  python newsroom.py preview 1 8 20 | part k n | full
"""
import math
from PIL import Image, ImageDraw
import looks_common as L
from looks_common import (R, E, F, FW, FH, ease, pop, BEBAS, PXB, PB, PSB, PM, RED, YEL, GREEN, INK, WHITE)

HEAD_Y = 230
DATA_Y = 640
CAP_Y = 1430


def tag_bar(fr, label):
    d = ImageDraw.Draw(fr, "RGBA")
    f = PXB(34)
    w = d.textlength(label, font=f)
    d.rectangle([60, 80, 60 + w + 40, 138], fill=RED)
    d.text((80, 109), label, font=f, fill=WHITE, anchor="lm")
    d.text((FW - 60, 109), f"STICKBIZ BRIEF · {L.time_label()}", font=PSB(28), fill=WHITE, anchor="rm")


def progress(fr, t):
    """Thin story bar under the tag: one segment per story, filled as we go (keeps the 'stay till the end' cue)."""
    d = ImageDraw.Draw(fr, "RGBA")
    n = max(1, len(L.NEWS))
    x0, x1, y, gap = 60, FW - 60, 162, 12
    w = (x1 - x0 - gap * (n - 1)) / n
    for i, s in enumerate(L.NEWS):
        a, b = L.seg_times(s)
        k = 0.0 if t < a else 1.0 if t >= b else (t - a) / max(0.1, b - a)
        xa = x0 + i * (w + gap)
        d.rounded_rectangle([xa, y, xa + w, y + 8], 4, fill=(255, 255, 255, 70))
        if k > 0:
            d.rounded_rectangle([xa, y, xa + w * k, y + 8], 4, fill=YEL + (255,))


def base(bg, lt, dark=0.42, blur=0):
    fr = L.bg_frame(bg, lt, dark, blur)
    fr.alpha_composite(L.vgrad(820, 235, 0), (0, 0))
    fr.alpha_composite(L.vgrad(900, 0, 245), (0, FH - 900))
    return fr


def headline(fr, head, lt, y=HEAD_Y):
    d = ImageDraw.Draw(fr, "RGBA")
    for i, line in enumerate((head or [])[:2]):
        k = ease((lt - 0.1 * i) / 0.3)
        if k <= 0:
            continue
        f = L.fit(d, line.upper(), BEBAS, 160, FW - 120, 80)
        col = (WHITE if i == 0 else YEL) + (int(255 * k),)
        d.text((60, y + i * (f.size * 0.92) + 40 * (1 - k)), line.upper(), font=f, fill=col)


# ---------------------------------------------------------------- data panels (one per scene type)
def bars(fr, rows, lt, y):
    """rows = [(label, value text, tone)]: horizontal bars scaled to the biggest number."""
    d = ImageDraw.Draw(fr, "RGBA")
    nums = [L.num_of(v) or 0 for _, v, _ in rows]
    top = max(nums) or 1
    for i, (lab, val, tone) in enumerate(rows):
        k = ease((lt - 0.35 - 0.25 * i) / 0.6)
        yy = y + i * 250
        d.text((60, yy), lab.upper(), font=PB(40), fill=WHITE + (int(255 * min(1, k * 2)),))
        frac = max(0.14, nums[i] / top) * k
        big = nums[i] == top
        col = YEL if big else WHITE
        d.rounded_rectangle([60, yy + 62, 60 + 960 * frac, yy + 170], 14, fill=col + (235,))
        f = BEBAS(104)
        tw = d.textlength(val, font=f)
        if 960 * frac > tw + 50:
            d.text((86, yy + 116), val, font=f, fill=INK, anchor="lm")
        else:
            d.text((80 + 960 * frac, yy + 116), val, font=f, fill=col, anchor="lm")


def chip(fr, value, label, lt, y, col=YEL):
    d = ImageDraw.Draw(fr, "RGBA")
    k = pop(lt, 0.3)
    if k <= 0:
        return
    f = L.fit(d, value, BEBAS, int(230 * min(1.0, 0.6 + 0.4 * k)), FW - 220, 90)
    tw = d.textlength(value, font=f)
    d.rectangle([60, y, 60 + tw + 60, y + f.size * 1.02], fill=col)
    d.text((90, y + f.size * 0.5), value, font=f, fill=INK, anchor="lm")
    if label and k > 0.7:
        d.text((64, y + f.size * 1.02 + 24), label.upper(), font=PB(40), fill=WHITE)


def tiles(fr, items, lt, y, arrows):
    d = ImageDraw.Draw(fr, "RGBA")
    items = items[:3]
    n = max(1, len(items))
    w = 280 if n == 3 else 360
    gap = (FW - 120 - n * w) / max(1, n - 1) if n > 1 else 0
    for i, it in enumerate(items):
        k = pop(lt, 0.3 + 0.2 * i)
        if k <= 0:
            continue
        x = 60 + i * (w + gap) if n > 1 else (FW - w) / 2
        d.rounded_rectangle([x, y, x + w, y + w + 90], 26, fill=(0, 0, 0, 150), outline=(255, 255, 255, 90), width=2)
        ic = L.icon(it.get("icon", "red_question_mark"), int((w - 90) * min(1.0, k)))
        fr.alpha_composite(ic, (int(x + (w - ic.width) / 2), int(y + 30 + (w - 90 - ic.width) / 2)))
        lab = it.get("label", "").upper()
        f = L.fit(d, lab, PB, 34, w - 30, 20)
        d.text((x + w / 2, y + w + 34), lab, font=f, fill=WHITE, anchor="mm")
        if arrows and i < n - 1 and k > 0.8:
            ax = x + w + gap / 2
            d.polygon([(ax - 18, y + w / 2 - 24), (ax + 18, y + w / 2), (ax - 18, y + w / 2 + 24)], fill=YEL)


def flow(fr, sc, lt, y):
    d = ImageDraw.Draw(fr, "RGBA")
    tiles(fr, [sc.get("from") or {}, sc.get("to") or {}], lt, y, True)
    if sc.get("chip") and lt > 0.8:
        f = BEBAS(90)
        tw = d.textlength(sc["chip"], font=f)
        d.rectangle([FW / 2 - tw / 2 - 26, y - 120, FW / 2 + tw / 2 + 26, y - 20], fill=YEL)
        d.text((FW / 2, y - 70), sc["chip"], font=f, fill=INK, anchor="mm")


def movers(fr, sc, lt, y):
    d = ImageDraw.Draw(fr, "RGBA")
    rows = [("TOP GAINERS", sc.get("gainers", [])[:3], GREEN, True), ("TOP LOSERS", sc.get("losers", [])[:3], RED, False)]
    i = 0
    for title, items, col, up in rows:
        d.text((60, y), title, font=BEBAS(64), fill=col)
        y += 72
        for r in items:
            k = pop(lt, 0.25 + 0.18 * i)
            i += 1
            if k > 0:
                d.rounded_rectangle([60, y, FW - 60, y + 78], 14, fill=(0, 0, 0, 170))
                name = str(r.get("name", "")).upper()
                d.text((90, y + 39), name, font=L.fit(d, name, PB, 40, 620, 24), fill=WHITE, anchor="lm")
                pct = str(r.get("pct", "")).strip().lstrip("+-−")
                pct = ("+" if up else "-") + (pct if pct.endswith("%") else pct + "%")
                d.text((FW - 90, y + 39), pct, font=BEBAS(64), fill=col, anchor="rm")
            y += 88
        y += 18


def chain(fr, sc, lt, y):
    """The 7 PM explainer's why-chain (6 Dec 2026): 2-4 steps stacked top to bottom with yellow down-arrows, popping
    in one by one; the last step (where the voice is now) gets the yellow outline. Other looks draw `items` as tiles."""
    d = ImageDraw.Draw(fr, "RGBA")
    items = (sc.get("items") or [])[:4]
    rh, ah = 112, 46
    for i, it in enumerate(items):
        k = pop(lt, 0.2 + 0.28 * i)
        if k <= 0:
            continue
        last = i == len(items) - 1
        d.rounded_rectangle([60, y, FW - 60, y + rh], 18, fill=(0, 0, 0, 175),
                            outline=YEL + (255,) if last else (255, 255, 255, 80), width=4 if last else 2)
        ic = L.icon(it.get("icon", "red_question_mark"), int(84 * min(1.0, k)))
        fr.alpha_composite(ic, (int(84 + (84 - ic.width) / 2), int(y + (rh - ic.height) / 2)))
        lab = str(it.get("label", "")).upper()
        d.text((200, y + rh / 2), lab, font=L.fit(d, lab, PB, 46, FW - 300, 26), fill=YEL if last else WHITE, anchor="lm")
        y += rh
        if i < len(items) - 1 and k > 0.8:
            cx = FW / 2
            d.polygon([(cx - 26, y + 8), (cx + 26, y + 8), (cx, y + ah - 6)], fill=YEL)
        y += ah


def clip_label(fr, sc, lt):
    d = ImageDraw.Draw(fr, "RGBA")
    if sc.get("label") and lt > 0.3:
        f = PXB(40)
        tw = d.textlength(sc["label"].upper(), font=f)
        d.rectangle([60, DATA_Y + 40, 60 + tw + 40, DATA_Y + 110], fill=RED)
        d.text((80, DATA_Y + 75), sc["label"].upper(), font=f, fill=WHITE, anchor="lm")


def data_panel(fr, sc, lt):
    ty = sc.get("type")
    if ty == "compare":
        rows = [(sc.get(s, {}).get("label", ""), sc.get(s, {}).get("value", ""), sc.get(s, {}).get("tone")) for s in ("left", "right")]
        bars(fr, rows, lt, DATA_Y)
    elif ty == "bignum":
        chip(fr, sc.get("value", ""), sc.get("label", ""), lt, DATA_Y + 40)
    elif ty == "flow":
        flow(fr, sc, lt, DATA_Y + 160)
    elif ty == "movers":
        movers(fr, sc, lt, DATA_Y - 20)
    elif ty == "chain":
        chain(fr, sc, lt, DATA_Y)
    elif ty == "clip":
        clip_label(fr, sc, lt)
    else:
        tiles(fr, sc.get("items") or [], lt, DATA_Y + 20, bool(sc.get("arrows")))


def next_tease(fr, si, t):
    seg = R.SEGS[si]
    if seg["id"] not in L.NEWS_IDX or L.NEWS_IDX[seg["id"]] == len(L.NEWS) - 1:
        return
    a, b = L.seg_times(seg)
    q = ease((t - (b - 1.4)) / 0.3)
    if q <= 0:
        return
    nxt = L.NEWS[L.NEWS_IDX[seg["id"]] + 1]
    d = ImageDraw.Draw(fr, "RGBA")
    txt = (nxt.get("tag") or nxt.get("headline", "")).upper()
    f = L.fit(d, txt, PXB, 38, 640, 24)
    w = d.textlength(txt, font=f) + 210
    x1 = FW - 60 + (1 - q) * (w + 80)
    y = 1290
    d.rectangle([x1 - w, y, x1, y + 80], fill=(0, 0, 0, 220))
    d.rectangle([x1 - w, y, x1 - w + 160, y + 80], fill=RED)
    d.text((x1 - w + 80, y + 40), "NEXT >", font=BEBAS(54), fill=WHITE, anchor="mm")
    d.text((x1 - w + 182, y + 40), txt, font=f, fill=WHITE, anchor="lm")


def footer(fr, text):
    if text:
        ImageDraw.Draw(fr, "RGBA").text((60, FH - 62), text, font=PM(26), fill=(215, 215, 215))


# ---------------------------------------------------------------- frames
def hook_frame(t, si, seg, beat):
    sc = beat.get("scene") or {}
    fr = base(seg.get("bg"), t, 0.36)
    EX = L.slot() == "explain"                    # 7 PM explainer (6 Dec 2026): one question, no "breaking"
    tag_bar(fr, "EXPLAINED" if EX else "BREAKING · " + L.SLOT_TAG.get(L.slot(), "NEWS"))
    progress(fr, t)
    lt = t
    headline(fr, beat.get("head"), lt - 0.1)
    if sc.get("value"):
        chip(fr, sc["value"], sc.get("label", ""), lt - 0.5, DATA_Y + 80)
    d = ImageDraw.Draw(fr, "RGBA")
    if lt > 1.4:
        k = ease((lt - 1.4) / 0.4)
        n = len(L.NEWS)
        d.text((60, 1240), "THE ANSWER IN 60 SECONDS" if EX else f"{n} STORIES · STAY TILL THE END",
               font=BEBAS(64), fill=WHITE + (int(255 * k),))
    L.draw_caption(fr, si, t, CAP_Y, 74, "stroke")
    footer(fr, (seg.get("bg") or {}).get("credit", ""))
    if lt < 0.22:
        fr.alpha_composite(Image.new("RGBA", (FW, FH), (255, 255, 255, int(220 * (1 - lt / 0.22)))))
    return fr


def story_frame_b(t, si, seg, bi, beat, bstart, lt):
    sc = beat.get("scene") or {}
    bg = seg.get("bg")
    if sc.get("type") == "clip":                                  # the beat's own photo/clip takes the full frame
        bg = {"video": sc["video"]} if sc.get("video") else {"image": sc.get("image")}
    slt = L.seg_lt(si, t)
    fr = base(bg, slt if bg is seg.get("bg") else lt, 0.5 if sc.get("type") != "clip" else 0.3)
    i = L.NEWS_IDX.get(seg["id"], 0)
    tag_bar(fr, ("EXPLAINED · " if L.slot() == "explain" else f"STORY {i + 1}/{len(L.NEWS)} · ") + (seg.get("tag") or "").upper()[:22])
    progress(fr, t)
    headline(fr, beat.get("head"), lt)
    data_panel(fr, sc, lt)
    next_tease(fr, si, t)
    L.draw_caption(fr, si, t, CAP_Y, 70, "stroke")
    footer(fr, sc.get("credit") if sc.get("type") == "clip" else L.sources_line(seg))
    return fr


def quote_frame(t, si, seg):
    q = R.SCRIPT.get("quote") or {}
    lt = L.seg_lt(si, t)
    fr = base(L.NEWS and L.NEWS[0].get("bg"), lt, 0.62, 14)
    tag_bar(fr, "THOUGHT OF THE DAY")
    d = ImageDraw.Draw(fr, "RGBA")
    k = ease(lt / 0.5)
    f = PXB(70)
    lines = L.wrap(d, "“" + q.get("text", "") + "”", f, FW - 160)
    y = 360
    for ln in lines[:5]:
        d.text((80, y), ln, font=f, fill=WHITE + (int(255 * k),))
        y += 92
    d.text((80, y + 20), "— " + q.get("by", ""), font=PSB(46), fill=YEL + (int(255 * k),))
    sub(fr, t, 1240)
    m = L.mascot(t, 0.55, 0.3)
    fr.alpha_composite(m, (FW - m.width - 60, 1180))
    return fr


def sub(fr, t, y):
    d = ImageDraw.Draw(fr, "RGBA")
    p = 1 + 0.05 * max(0.0, math.sin(t * 2 * math.pi / 2.6)) ** 6
    w, h = 520 * p, 108 * p
    d.rectangle([60, y, 60 + w, y + h], fill=RED)
    d.text((60 + w / 2, y + h / 2), "SUBSCRIBE", font=PXB(int(54 * p)), fill=WHITE, anchor="mm")
    d.text((60, y + h + 30), "Daily · 8 AM · 4 PM · 9 PM", font=PSB(36), fill=WHITE)


def recap_frame(t, si, seg, mode="recap"):
    """mode "brief" (17 Dec 2026: the recap OPENS the Short) = the rows only; "close" = the question card + SUBSCRIBE
    (the end card); "recap" = both (the old end recap)."""
    lt = L.seg_lt(si, t)
    fr = base(L.NEWS and (L.NEWS[0] if mode == "brief" else L.NEWS[-1]).get("bg"), lt, 0.6)
    tag_bar(fr, "YOUR TURN" if mode == "close" else "IN ONE LINE" if L.slot() == "explain" else "IN 10 SECONDS")
    progress(fr, t)
    d = ImageDraw.Draw(fr, "RGBA")
    items = L.recap_items() if mode != "close" else []
    a, b = L.seg_times(seg)
    dur = max(2.0, (b - a) * (0.75 if mode == "brief" else 0.55))
    if mode == "brief" and lt < 0.22:                              # opens the video: flash in like the old cold open
        fr.alpha_composite(Image.new("RGBA", (FW, FH), (255, 255, 255, int(220 * (1 - lt / 0.22)))))
    y = 230
    for i, it in enumerate(items[:3]):
        k = pop(lt, 0.3 + i * dur / max(1, len(items)))
        if k <= 0:
            continue
        txt = it.get("text", "")
        main, _, rest = txt.partition(";")
        f = L.fit(d, main.strip().upper(), BEBAS, 112, FW - 120, 60)
        d.text((60 + 40 * (1 - min(1, k)), y), main.strip().upper(), font=f, fill=WHITE)
        if rest.strip():
            d.text((64, y + f.size * 0.95), rest.strip(), font=PSB(44), fill=YEL)
        y += 250
    start, y0 = (0.1, 400) if mode == "close" else (dur * 0.8, 860)
    if mode != "brief" and lt > start:
        k = ease((lt - start) / 0.4)
        ask = L.ask_text()
        f = PXB(52)
        lines = L.wrap(d, ask, f, FW - 200)[:3]
        extra = "comment" not in ask.lower()
        h = 50 + 70 * len(lines) + (56 if extra else 0) + 30
        d.rectangle([60, y0, FW - 60, y0 + h], fill=YEL + (int(255 * k),))
        for li, ln in enumerate(lines):
            d.text((100, y0 + 45 + li * 70), ln, font=f, fill=INK + (int(255 * k),))
        if extra:
            d.text((100, y0 + 45 + 70 * len(lines) + 6), "Tell us in the comments", font=PM(40), fill=INK + (int(255 * k),))
        yb = y0 + h + 50
        sub(fr, t, yb)
        m = L.mascot(t, 0.5, 0.3)
        fr.alpha_composite(m, (FW - m.width - 60, yb - 40))
    L.draw_caption(fr, si, t, 1650, 58, "stroke")
    footer(fr, "Not investment advice. For information only.")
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
        fr = story_frame_b(t, si, seg, bi, beat, bstart, lt)
    return fr.convert("RGB")


R.render_frame = frame

if __name__ == "__main__":
    R.main()
