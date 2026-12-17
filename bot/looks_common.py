"""Shared drawing pieces for the two looks the owner picked on 4 Dec 2026 (samples in
youtube_growth/template_samples_2026-12-04 of the content folder):

- newsroom.py (look "newsroom", B): news Shorts - a real photo or clip fills the frame, huge headline, bold captions;
- cards.py    (look "cards", C):    IPO and commodity Shorts - clean white data cards, bars, the mascot in the corner.

Both reuse the timing of the Story Map renderer (storymap.py / render2.py: segments, beats, caption chunks, mouth
sync) and only change what is drawn. Run like any look:  python newsroom.py preview 1 8 20 | part k n | full
"""
import math, re, subprocess
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance
import storymap as S
from character import draw_presenter

R, E, F, X = S.R, S.E, S.F, S.X
FW, FH, FPS = R.FW, R.FH, R.FPS
MEDIA = X.MEDIA
ease, pop = E.ease, E.pop
NEWS, NEWS_IDX, seg_times = S.NEWS, S.NEWS_IDX, S.seg_times

BEBAS = lambda s: E.F("BebasNeue-Regular", s)
ANTON = lambda s: E.F("Anton-Regular", s)
PXB = lambda s: E.F("Poppins-ExtraBold", s)
PB = lambda s: E.F("Poppins-Bold", s)
PSB = lambda s: E.F("Poppins-SemiBold", s)
PM = lambda s: E.F("Poppins-Medium", s)

RED = (226, 35, 42)
YEL = (255, 214, 0)
GREEN = (30, 170, 95)
INK = (20, 20, 22)
WHITE = (255, 255, 255)
NAVY = (18, 32, 74)
BLUE = (46, 86, 214)
SLOT_TAG = {"am": "MORNING NEWS", "pm": "MARKET CLOSE", "night": "NIGHT NEWS", "ipo": "IPO WATCH", "movers": "TOP MOVERS", "commodity": "COMMODITIES", "explain": "EXPLAINED"}


def slot():
    return R.SCRIPT.get("slot", "")


def time_label():
    dl = R.SCRIPT.get("date_label", "")
    return dl.split("·")[-1].strip() if "·" in dl else dl


# ---------------------------------------------------------------- timing
def story_info(t):
    """-> (si, seg, bi, beat, bstart, lt). lt = seconds into the beat (the hook counts from 0)."""
    si = R.seg_at(t)
    seg = R.SEGS[si]
    bi, beat, bstart = R.beat_at(si, t)
    if seg["id"] == "hook":   # counts from the video start when it opens the Short; since 17 Dec it follows the recap
        lt = t if si == 0 else t - R.TL["segments"][si]["start"] + float(R.SCRIPT.get("lead_in", 0.25))
    else:
        lt = t - bstart
    return si, seg, bi, beat, bstart, lt


def seg_lt(si, t):
    return t - R.TL["segments"][si]["start"]


def chunk_at(si, t):
    return next((c for c in R.caption_chunks(si) if c["start"] <= t < c["end"] + 0.05), None)


def speaking(t):
    return any(s["start"] <= t <= s["end"] for s in R.TL["segments"])


# ---------------------------------------------------------------- media
@lru_cache(maxsize=24)
def photo_full(slug, dark=0.0, blur=0, margin=1.10):
    """A photo cover-cropped to (FW*margin, FH*margin) so it can pan slowly without resizing every frame."""
    p = MEDIA / "images" / f"{slug}.jpg"
    im = Image.open(p).convert("RGB")
    w, h = int(FW * margin), int(FH * margin)
    s = max(w / im.width, h / im.height)
    im = im.resize((int(im.width * s) + 1, int(im.height * s) + 1), Image.LANCZOS)
    im = im.crop(((im.width - w) // 2, (im.height - h) // 2, (im.width - w) // 2 + w, (im.height - h) // 2 + h))
    if blur:
        im = im.filter(ImageFilter.GaussianBlur(blur))
    if dark:
        im = ImageEnhance.Brightness(im).enhance(1 - dark)
    return im.convert("RGBA")


_VF = {}


def video_full(slug):
    """Frames of a clip cover-cropped to the full 1080x1920 frame, cached in media/videos/_frames_full/<slug>/."""
    if slug not in _VF:
        src = MEDIA / "videos" / f"{slug}.mp4"
        d = MEDIA / "videos" / "_frames_full" / slug
        if not (d.is_dir() and any(d.glob("*.jpg"))):
            import imageio_ffmpeg
            d.mkdir(parents=True, exist_ok=True)
            subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-v", "error", "-i", str(src), "-vf",
                            f"fps={FPS},scale={FW}:{FH}:force_original_aspect_ratio=increase,crop={FW}:{FH}",
                            "-q:v", "4", str(d / "%04d.jpg")], check=True)
        _VF[slug] = (d, len(list(d.glob("*.jpg"))))
    return _VF[slug]


def bg_frame(bg, lt, dark=0.42, blur=0):
    """Full-frame background for a segment: {"image": slug} pans slowly, {"video": slug} plays (looped)."""
    if bg and bg.get("video"):
        d, n = video_full(bg["video"])
        im = Image.open(d / f"{int(lt * FPS) % max(1, n) + 1:04d}.jpg").convert("RGB")
        if blur:
            im = im.filter(ImageFilter.GaussianBlur(blur))
        im = ImageEnhance.Brightness(im).enhance(1 - dark)
        return im.convert("RGBA")
    slug = (bg or {}).get("image") or "dalal"
    big = photo_full(slug, dark, blur)
    k = min(1.0, lt / 9.0)                                       # slow pan over ~9 s
    x = int((big.width - FW) * (0.15 + 0.7 * k))
    y = int((big.height - FH) * 0.5)
    return big.crop((x, y, x + FW, y + FH))


@lru_cache(maxsize=4)
def vgrad(h, top_a, bot_a, col=(0, 0, 0)):
    g = Image.new("RGBA", (FW, h))
    d = ImageDraw.Draw(g)
    for y in range(h):
        k = y / max(1, h - 1)
        d.line([(0, y), (FW, y)], fill=col + (int(top_a * (1 - k) + bot_a * k),))
    return g


@lru_cache(maxsize=64)
def icon(name, size):
    p = MEDIA / "icons" / f"{name}.png"
    if not p.exists():
        p = MEDIA / "icons" / "red_question_mark.png"
    # an icon popping in starts at ~0 px: int(84 * 0.01) = 0 crashed the 8 Dec 7 PM render ("height and width must be > 0")
    size = max(1, int(size))
    return Image.open(p).convert("RGBA").resize((size, size), Image.LANCZOS)


@lru_cache(maxsize=64)
def _shadow(w, h, r, blur, alpha):
    s = Image.new("RGBA", (w + 4 * blur, h + 4 * blur), (0, 0, 0, 0))
    ImageDraw.Draw(s).rounded_rectangle([2 * blur, 2 * blur, 2 * blur + w, 2 * blur + h], r, fill=(0, 0, 0, alpha))
    return s.filter(ImageFilter.GaussianBlur(blur))


def card(fr, box, r=34, fill=WHITE, blur=22, alpha=55, k=1.0):
    """Rounded card with a soft drop shadow; k fades it in."""
    x0, y0, x1, y1 = [int(v) for v in box]
    if k <= 0:
        return
    sh = _shadow(x1 - x0, y1 - y0, r, blur, int(alpha * min(1.0, k)))
    fr.alpha_composite(sh, (x0 - 2 * blur, y0 - 2 * blur + 12))
    ImageDraw.Draw(fr, "RGBA").rounded_rectangle([x0, y0, x1, y1], r, fill=fill[:3] + (int(255 * min(1.0, k)),))


def mascot(t, scale=0.55, gesture=0.9):
    pose = {"mode": "stand", "sit": 0, "mouth": R.mouth_at(t, speaking(t)), "blink": 1.0 if (t % 3.3) < 0.12 else 0.0,
            "gesture": gesture, "wave": 4 * math.sin(t * 5), "bob": math.sin(t * 2.4) * 3, "look": 0.4, "case": False}
    im = draw_presenter(pose, scale)
    return im.crop(im.getbbox())


# ---------------------------------------------------------------- text
def fit(d, text, maker, size, maxw, min_size=24):
    f = maker(size)
    while d.textlength(text, font=f) > maxw and f.size > min_size:
        f = maker(f.size - 3)
    return f


def wrap(d, text, f, maxw):
    lines, cur = [], ""
    for w in text.split():
        test = (cur + " " + w).strip()
        if d.textlength(test, font=f) <= maxw or not cur:
            cur = test
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def num_of(v):
    m = re.search(r"\d[\d,]*\.?\d*", str(v or ""))
    return float(m.group().replace(",", "")) if m else None


def sources_line(seg, n=3):
    pubs = []
    for r in seg.get("refs") or []:
        p = (r.get("publisher") or "").replace(" on MSN", "").strip()
        if p and p not in pubs:
            pubs.append(p)
    return ("Sources: " + ", ".join(pubs[:n])) if pubs else ""


def caption_words(si, t):
    """(words, index of the word being said) for the caption chunk at t, or (None, -1)."""
    ch = chunk_at(si, t)
    if not ch:
        return None, -1
    words = ch["text"].split()
    q = (t - ch["start"]) / max(0.2, ch["end"] - ch["start"])
    return words, min(len(words) - 1, int(q * len(words))), ch["start"]


def draw_caption(fr, si, t, y, size, style, maxw=960, x_center=FW / 2):
    """Word-by-word caption. style 'stroke' (white, black outline, said word yellow) or 'pill' (navy on white
    pill, said word blue)."""
    got = caption_words(si, t)
    if not got[0]:
        return
    words, wi, st = got
    d = ImageDraw.Draw(fr, "RGBA")
    f = PXB(size)
    lines = wrap(d, " ".join(words), f, maxw)
    k = ease((t - st) / 0.12)
    lh = size * 1.22
    idx = 0
    if style == "pill":
        wmax = max(d.textlength(l, font=f) for l in lines)
        d.rounded_rectangle([x_center - wmax / 2 - 34, y - 18, x_center + wmax / 2 + 34, y + lh * len(lines) + 6], 40,
                            fill=(255, 255, 255, int(235 * k)))
    for li, ln in enumerate(lines):
        x = x_center - d.textlength(ln, font=f) / 2
        for w in ln.split():
            said = idx == wi
            if style == "stroke":
                d.text((x, y + li * lh), w, font=f, fill=(YEL if said else WHITE) + (int(255 * k),), stroke_width=7,
                       stroke_fill=(0, 0, 0, int(255 * k)))
            else:
                d.text((x, y + li * lh), w, font=f, fill=(BLUE if said else NAVY) + (int(255 * k),))
            x += d.textlength(w + " ", font=f)
            idx += 1


def stars(note):
    """'The *allotment* is due' -> [('The ', False), ('allotment', True), (' is due', False)]"""
    out, on = [], False
    for part in note.split("*"):
        if part:
            out.append((part, on))
        on = not on
    return out


def recap_items():
    rc = next((s for s in R.SEGS if s["id"] in ("brief", "recap")), None)    # 17 Dec 2026: the recap opens the Short
    if not rc:
        return []
    items = ((rc.get("beats") or [{}])[0].get("scene") or {}).get("items", [])
    # Bebas Neue has no "→" (it drew a box, 6 Dec 2026 explainer sample): use ">" on screen
    return [dict(it, text=str(it.get("text", "")).replace("→", ">")) for it in items]


def ask_text():
    """The closing question in English for the end card (script 'ask_en' = the pinned comment), else the spoken ask."""
    a = (R.SCRIPT.get("ask_en") or "").strip()
    if a:
        return re.sub(r"[\U0001F300-\U0001FAFF☀-➿\uFE0F\u200D]", "", a).strip()
    rc = next((s for s in R.SEGS if s["id"] in ("close", "recap")), {})
    qs = re.findall(r"[^.!?]*\?", rc.get("cap", ""))
    return qs[-1].strip() if qs else "What do you think? Tell us in the comments."
