"""Funny background skits (30 Nov 2026): glossy 3D characters (Microsoft Fluent Emoji 3D, MIT licence, same set
as the scene icons, credited in every description) acting out a little gag on a dirt path along the bottom of the
news frames. They bounce, tilt and squash like motion-graphics cartoons, with effects for life: motion ghosts,
speed lines, a dust puff on every footstep, a pulsing anger mark on the chasers, sparkles on coins and a smoke trail
behind the rocket. The skit follows the beat's tone and changes every CYCLE seconds:
  up      -> bull chase ("BULL RUN!"), bull riding a rocket ("UP UP UP!")
  down    -> bear chase ("BHAAGO!"), banana-peel slip ("OOPS!")
  neutral -> coin juggler ("BALANCE!"), chasing a runaway coin ("RUK JA!")
Sprites: media/toons/*.png (+ media/icons/coin.png, rocket.png).
Use:  draw_gags(frame, tone, t, font_fn, tone_at=fn)   # font_fn(size) -> ImageFont (render2.BLACK)
"""
import math
import random
from pathlib import Path
from PIL import Image, ImageDraw

MEDIA = Path(__file__).parent.parent / "media"
FW = 1080
SH = 340                  # strip height, drawn at 1x then enlarged by SCALE and put at the bottom of the frame
PATH_TOP = 258            # far edge of the dirt path
GROUND = 294              # feet line (on the path)
CYCLE = 9.0
SCALE = 1.3
DARK = (14, 18, 28, 255)
POOLS = {"up": ("bull", "rocket"), "down": ("bear", "banana"), "neutral": ("juggler", "coin")}
_SPR = {}
_PATH = {}


def spr(name, size, flip=False):
    key = (name, int(size), flip)
    if key not in _SPR:
        p = MEDIA / "toons" / f"{name}.png"
        if not p.exists():
            p = MEDIA / "icons" / f"{name}.png"
        im = Image.open(p).convert("RGBA")
        im = im.resize((max(1, int(size * im.width / im.height)), max(1, int(size))), Image.LANCZOS)
        im = im.transpose(Image.FLIP_LEFT_RIGHT) if flip else im
        bb = im.getchannel("A").point(lambda a: 255 if a > 40 else 0).getbbox()
        _SPR[key] = (im, im.height - bb[3] if bb else 0)     # empty rows under the feet
    return _SPR[key]


def put(layer, name, cx, bottom, size, flip=False, rot=0.0, squash=0.0, alpha=1.0):
    """Paste a sprite with its bottom centre at (cx, bottom). squash > 0 = flatter and wider (landing)."""
    if alpha <= 0.02 or size < 2:
        return (cx, bottom)
    im, _ = spr(name, size, flip)
    if squash:
        im = im.resize((int(im.width * (1 + squash)), max(1, int(im.height * (1 - squash)))), Image.BILINEAR)
    if rot:
        im = im.rotate(rot, expand=True, resample=Image.BICUBIC)
    if alpha < 1:
        im = im.copy()
        im.putalpha(im.getchannel("A").point(lambda a: int(a * alpha)))
    bb = im.getchannel("A").point(lambda a: 255 if a > 60 else 0).getbbox()
    vis = bb[3] if bb else im.height                          # plant the visible feet, not the image edge
    layer.alpha_composite(im, (int(cx - im.width / 2), int(bottom - vis)))
    return (cx, bottom - vis + (bb[1] if bb else 0))         # visible top


# ---------------------------------------------------------------- the path they run on
def path_layer():
    """A dirt trail across the strip: wavy grassy far edge, darker near edge, pebbles, a worn lane line."""
    if "base" in _PATH:
        return _PATH["base"]
    im = Image.new("RGBA", (FW, SH), (0, 0, 0, 0))
    d = ImageDraw.Draw(im, "RGBA")
    top = [(x, PATH_TOP + 5 * math.sin(x / 70) + 3 * math.sin(x / 23)) for x in range(0, FW + 10, 10)]
    for y in range(int(PATH_TOP) - 8, SH):                    # dirt: lighter at the far edge, darker near us
        q = (y - PATH_TOP) / (SH - PATH_TOP)
        col = (int(178 - 62 * q), int(126 - 46 * q), int(82 - 32 * q), 255)
        d.line([(0, y), (FW, y)], fill=col)
    mask = Image.new("L", (FW, SH), 0)                        # cut the wavy top edge
    ImageDraw.Draw(mask).polygon(top + [(FW, SH), (0, SH)], fill=255)
    im.putalpha(mask)
    d = ImageDraw.Draw(im, "RGBA")
    d.line(top, fill=(214, 170, 118, 255), width=4)          # sunlit rim
    d.line(top, fill=(90, 160, 80, 255), width=2)            # thin grass edge
    rnd = random.Random(7)
    for _ in range(70):                                       # pebbles
        x, y = rnd.uniform(0, FW), rnd.uniform(PATH_TOP + 12, SH - 4)
        r = rnd.uniform(2, 5) * (0.6 + (y - PATH_TOP) / (SH - PATH_TOP))
        c = rnd.choice(((140, 100, 66), (205, 165, 120), (110, 76, 50)))
        d.ellipse([x - r * 1.4, y - r, x + r * 1.4, y + r], fill=c + (255,))
    for x in range(0, FW, 46):                                # worn lane line
        d.line([(x, GROUND + 22), (x + 22, GROUND + 22)], fill=(222, 190, 150, 150), width=3)
    _PATH["base"] = im
    return im


def draw_path(layer, t):
    layer.alpha_composite(path_layer())
    for i, x in enumerate(range(30, FW, 128)):                # grass tufts swaying on the far edge
        put(layer, "herb", x + (i % 3) * 17, PATH_TOP + 10 + 5 * math.sin(x / 70), 46 + (i % 2) * 12,
            flip=bool(i % 2), rot=6 * math.sin(t * 2.2 + i))


# ---------------------------------------------------------------- effects
def shadow(d, cx, w, k=1.0, y=GROUND):
    d.ellipse([cx - w / 2, y - 9, cx + w / 2, y + 9], fill=(40, 22, 10, int(110 * k)))


def hop(t, f=7.0, h=10):
    """Run bob height and a matching squash (feet stay on the path)."""
    s = abs(math.sin(t * f))
    return h * s, 0.07 * max(0.0, 0.3 - s)


def ghosts(layer, name, x, bottom, size, face, flip=False, rot=0.0, n=2, gap=30):
    """Faded copies trailing behind a fast mover."""
    for i in range(n, 0, -1):
        put(layer, name, x - face * gap * i, bottom, size, flip=flip, rot=rot, alpha=0.22 / i)


def speed_lines(d, x, ytop, h, face, t):
    for i, fy in enumerate((0.25, 0.45, 0.62, 0.8)):
        ln = 50 + 50 * abs(math.sin(t * 9 + i * 1.7))
        x0 = x - face * (70 + 18 * i)
        a = int(150 + 80 * math.sin(t * 13 + i))
        d.line([(x0, ytop + h * fy), (x0 - face * ln, ytop + h * fy)], fill=(255, 255, 255, max(0, a)), width=4)


def foot_dust(layer, x, t, f, face):
    """A dust puff each time a foot lands, drifting back and fading."""
    ph = (t * f / math.pi) % 1
    put(layer, "cloud", x - face * (15 + 45 * ph), GROUND + 8, 28 + 46 * ph, flip=(face < 0), alpha=0.75 * (1 - ph))


def anger(layer, x, y, t):
    s = 58 * (1 + 0.18 * abs(math.sin(t * 10)))
    put(layer, "anger", x, y + s / 2, s, rot=10 * math.sin(t * 6))


def sparkle(d, x, y, r, t, ph=0.0, col=(255, 240, 170)):
    k = abs(math.sin(t * 4 + ph))
    if k < 0.15:
        return
    r *= k
    w = r * 0.28
    d.polygon([(x, y - r), (x + w, y - w), (x + r, y), (x + w, y + w), (x, y + r), (x - w, y + w), (x - r, y), (x - w, y - w)],
              fill=col + (int(255 * k),))


def bubble(d, x, y, text, font, k=1.0):
    if k <= 0:
        return
    f = font(int(34 * min(1.0, 0.6 + 0.4 * k)))
    w = d.textlength(text, font=f) + 36
    h = f.size + 26
    m = FW * (SCALE - 1) / (2 * SCALE) + 12                   # keep inside the visible part after enlarging
    if not (m - 30 <= x <= FW - m + 30):                      # its character has left the screen
        return
    x0 = max(m, min(FW - m - w, x - w / 2))
    d.rounded_rectangle([x0, y - h, x0 + w, y], radius=18, fill=(255, 255, 255, 245))
    tx = max(x0 + 20, min(x0 + w - 20, x))
    d.polygon([(tx - 10, y - 2), (tx + 10, y - 2), (tx - 4, y + 16)], fill=(255, 255, 255, 245))
    d.text((x0 + 18, y - h + 10), text, font=f, fill=DARK)


def _show(u):
    return min(1.0, (u - 0.12) / 0.06) if u < 0.85 else max(0.0, (0.92 - u) / 0.07)


RUN_N, RUN_FPS = 15, 24      # runner3d/run_*.png: Quaternius "Animated Human" (CC0) run cycle, rendered by tools/render_runner_sprites.py
FALL_N = 84                  # runner3d/fall_*.png: the same man tripping and falling (his Death action)
MAN_H = 236                  # frame height in the strip (the man is ~200 tall inside it)


def run_frame(t, speed=1.0):
    return f"runner3d/run_{int(t * RUN_FPS * speed) % RUN_N:02d}"


def runner(layer, d, x, t, face=1, size=MAN_H, lean=0, f=None, speed=0.6):   # 0.6: stride matches how fast he crosses
    """The running man (a real run cycle: both legs work, feet land on the path) with the effects."""
    flip = face > 0                                          # the renders face left: flip him to run right
    fr = run_frame(t, speed)
    f = f or 2 * math.pi * RUN_FPS * speed / RUN_N          # two footfalls per cycle
    shadow(d, x, 100)
    ghosts(layer, fr, x, GROUND, size, face, flip=flip, n=1, gap=30)
    speed_lines(d, x, GROUND - size * 0.85, size * 0.8, face, t)
    foot_dust(layer, x - face * 20, t, f, face)
    top = put(layer, fr, x, GROUND, size, flip=flip, rot=lean * face)
    q = (t * 2.5) % 1                                         # sweat flying off
    put(layer, "sweat", x - face * (55 + 25 * q), top[1] + 45 - 10 * q, 50, flip=not flip, alpha=1 - q)
    return top


# ---------------------------------------------------------------- skits (u = 0..1 across the cycle)
def g_bull(layer, d, u, t, font):
    x = -160 + (FW + 520) * u
    bx = x - 280
    hb, sq = hop(t + 0.3, 7.5, 8)
    shadow(d, bx, 180)
    ghosts(layer, "ox", bx, GROUND - hb, 210, 1, flip=True, n=2, gap=34)
    speed_lines(d, bx - 30, GROUND - 170, 150, 1, t + 1)
    foot_dust(layer, bx - 60, t, 7.5, 1)
    foot_dust(layer, bx + 40, t + 0.2, 7.5, 1)
    btop = put(layer, "ox", bx, GROUND - hb, 210, flip=True, rot=4 * math.sin(t * 15), squash=sq)
    anger(layer, bx + 60, btop[1] + 10, t)
    for i in range(2):                                        # steam snorts from the nose
        q = (t * 2.2 + i / 2) % 1
        put(layer, "cloud", bx + 105 + 50 * q, btop[1] + 120 - 30 * q, 26 + 30 * q, alpha=0.8 * (1 - q))
    top = runner(layer, d, x, t, 1)
    bubble(d, x + 120, top[1] + 30, "BULL RUN!", font, _show(u))


def g_bear(layer, d, u, t, font):
    x = FW + 160 - (FW + 520) * u
    bx = x + 270
    hb, sq = hop(t + 0.2, 6.5, 22)
    shadow(d, bx, 150, 0.6 + 0.4 * (1 - hb / 22))
    ghosts(layer, "bear", bx, GROUND - hb, 170, -1, n=2, gap=34)
    speed_lines(d, bx + 30, GROUND - 160, 150, -1, t + 1)
    foot_dust(layer, bx + 30, t, 6.5, -1)
    btop = put(layer, "bear", bx, GROUND - hb, 170, rot=8 * math.sin(t * 6.5), squash=sq)
    anger(layer, bx - 55, btop[1] + 10, t)
    top = runner(layer, d, x, t, -1)
    bubble(d, x - 120, top[1] + 30, "BHAAGO!", font, _show(u))


def g_rocket(layer, d, u, t, font):
    x = -220 + (FW + 440) * u
    y = GROUND - 70 - 14 * math.sin(t * 6)
    shadow(d, x, 150, 0.6)
    for i in range(6):                                        # smoke trail
        q = ((t * 1.6) + i / 6) % 1
        put(layer, "cloud", x - 110 - 260 * q, y + 30 + 10 * math.sin(i * 2 + t), 40 + 60 * q, alpha=0.75 * (1 - q))
    for i in range(5):                                        # sparkles left in the trail
        sparkle(d, x - 120 - 55 * i, y + 20 + 22 * math.sin(i * 1.9 + t * 3), 14, t, i * 1.3)
    speed_lines(d, x - 40, y - 60, 120, 1, t)
    rtop = put(layer, "rocket", x, y + 45, 190, rot=-45 + 4 * math.sin(t * 9))   # Fluent rocket points up-right -> level it
    top = put(layer, "ox", x - 10, rtop[1] + 30, 150, flip=True, rot=3 * math.sin(t * 9))
    put(layer, "sparkles", x + 60, top[1] + 50, 56 * (0.8 + 0.3 * abs(math.sin(t * 5))))
    bubble(d, x + 140, top[1] + 20, "UP UP UP!", font, _show(u))


def g_banana(layer, d, u, t, font):
    bx, slip = 640, 0.45
    if u < slip + 0.02:
        shadow(d, bx, 60)
        put(layer, "banana", bx, GROUND + 6, 80)
    if u < slip:
        x = -130 + (bx - 40 + 130) * u / slip
        runner(layer, d, x, t, 1)
        return
    q = (u - slip) / (1 - slip)
    sec = (u - slip) * CYCLE
    idx = min(FALL_N - 1, int(sec * RUN_FPS * 1.5))          # trips over the peel and goes down (played a bit faster)
    land = _fall_land()
    x = bx - 40
    shadow(d, x + 30, 120 + 80 * min(1.0, idx / land))
    if idx < 8:                                               # the peel shoots out from under his foot
        put(layer, "banana", bx + 20 * idx, GROUND + 6 - 6 * idx, 80, rot=-25 * idx)
    put(layer, f"runner3d/fall_{idx:02d}", x + _fall_dx(), GROUND, MAN_H, flip=True)
    if idx < 10:
        for i in range(3):                                    # slip streaks
            d.arc([x - 90, GROUND - 230, x + 90, GROUND - 40], 200 + 30 * i + idx * 8, 230 + 30 * i + idx * 8,
                  fill=(255, 255, 255, 170), width=5)
    if land <= idx < land + 12:                               # thud: burst + dust ring
        a = 1 - (idx - land) / 12
        put(layer, "collision", x + 90, GROUND + 6, 170, alpha=a)
        for i in range(5):
            ang = math.pi * (0.1 + 0.2 * i)
            r = 70 + 14 * (idx - land)
            put(layer, "cloud", x + 60 + r * math.cos(ang), GROUND + 6 - 0.3 * r * math.sin(ang), 40, alpha=a)
    if idx >= land:
        hx = x + 215                                          # over his head once he is down
        put(layer, "dizzy", hx, GROUND - 60, 80, rot=20 * math.sin(t * 5))
        for i in range(3):
            ang = t * 4 + i * 2.1
            sparkle(d, hx + 55 * math.cos(ang), GROUND - 100 + 16 * math.sin(ang), 14, t, i)
        put(layer, "banana", bx + 265, GROUND + 6, 70, rot=-160)
        bubble(d, hx, GROUND - 130, "OOPS!", font, min(1.0, (idx - land) / 6))


_FALL = {}


def _fall_land():
    """First fall frame where he is down (his height has dropped below 45% of standing)."""
    if "land" not in _FALL:
        hs = []
        for i in range(FALL_N):
            bb = Image.open(MEDIA / "toons" / "runner3d" / f"fall_{i:02d}.png").getchannel("A").getbbox()
            hs.append(bb[3] - bb[1] if bb else 0)
        _FALL["land"] = next((i for i, h in enumerate(hs) if h < 0.45 * hs[0]), FALL_N // 2)
    return _FALL["land"]


def _fall_dx():
    """Shift so his standing position in fall_00 (flipped) sits where he was running."""
    if "dx" not in _FALL:
        im = spr("runner3d/fall_00", MAN_H, True)[0]
        bb = im.getchannel("A").getbbox()
        _FALL["dx"] = im.width / 2 - (bb[0] + bb[2]) / 2
    return _FALL["dx"]


def g_juggler(layer, d, u, t, font):
    x = -100 + (FW + 200) * u
    hb, sq = hop(t, 3.0, 8)
    shadow(d, x, 130)
    foot_dust(layer, x - 30, t, 3.0, 1)
    top = put(layer, "juggler", x, GROUND - hb, 200, rot=4 * math.sin(t * 3), squash=sq)
    for i in range(3):                                        # gold coins on top of his juggling balls
        p = (t * 1.3 + i / 3) % 1
        side = 1 if int(t * 1.3 + i / 3) % 2 == 0 else -1
        cx = x - side * 60 + side * 120 * p
        cy = top[1] + 40 - 70 * math.sin(math.pi * p)
        put(layer, "coin", cx, cy + 22, 48, rot=(t * 300 + i * 90) % 360)
        sparkle(d, cx + 22, cy - 18, 13, t, i * 2.0)
    for i in range(4):                                        # little audience sparkles around him
        a = t * 1.5 + i * 1.57
        sparkle(d, x + 130 * math.cos(a), top[1] + 90 + 50 * math.sin(a), 12, t, i)
    bubble(d, x + 160, top[1] + 70, "BALANCE!", font, _show(u))


def g_coin(layer, d, u, t, font):
    x = -160 + (FW + 460) * u
    cx = x + 240 + 20 * math.sin(t * 3)
    hc = abs(math.sin(t * 5)) * 22
    shadow(d, cx, 70, 0.6 + 0.4 * (1 - hc / 22))
    ghosts(layer, "coin", cx, GROUND - hc, 80, 1, rot=-(t * 400) % 360, n=2, gap=26)
    put(layer, "coin", cx, GROUND - hc, 80, rot=-(t * 400) % 360)
    sparkle(d, cx + 30, GROUND - hc - 70, 18, t)
    sparkle(d, cx - 25, GROUND - hc - 50, 12, t, 1.7)
    if hc < 4:
        put(layer, "cloud", cx - 30, GROUND + 8, 36, alpha=0.6)
    top = runner(layer, d, x, t, 1)
    bubble(d, x + 90, top[1] + 20, "RUK JA!", font, _show(u))


GAGS = {"bull": g_bull, "bear": g_bear, "rocket": g_rocket, "banana": g_banana, "juggler": g_juggler, "coin": g_coin}


# ---------------------------------------------------------------- entry
def pick(tone, t):
    pool = POOLS.get(tone, POOLS["neutral"])
    return pool[int(t // CYCLE) % len(pool)]


def draw_gags(fr, tone, t, font, name=None, tone_at=None):
    """tone_at(time) -> tone: the skit is chosen once per run (from the tone at its start) so it never swaps mid-run."""
    if tone_at:
        tone = tone_at(int(t // CYCLE) * CYCLE)
    layer = Image.new("RGBA", (FW, SH), (0, 0, 0, 0))
    draw_path(layer, t)
    d = ImageDraw.Draw(layer, "RGBA")
    u = (t % CYCLE) / CYCLE
    GAGS[name or pick(tone, t)](layer, d, u, t, font)
    if SCALE != 1:                                            # bigger skit, centred, bottom-aligned
        w, h = int(FW * SCALE), int(SH * SCALE)
        layer = layer.resize((w, h), Image.BILINEAR).crop(((w - FW) // 2, 0, (w - FW) // 2 + FW, h))
    fr.alpha_composite(layer, (0, fr.height - layer.height))
