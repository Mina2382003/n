"""Reservya origin story (Dec 3 car selfie, 360x480): pilot -> founder. One polished reel.

Look: lighting fixed (blown-out window pulled down, face warmed and lifted, denoised, sharpened) and the background
replaced by a soft, darkened blur of itself using a person-segmentation model, then reframed full-screen 9:16.
Story: cold open on "on a plane there's no 'I remember' - there's a checklist", boarding-pass visual hook with a cabin
chime, effects tied to each beat (checklist, Ramadan iftar, 15-minute wait timer, "where did you book from?",
"needs a system" stamp), a Reservya logo reveal, English captions, music bed + sound effects, English CTA.

usage: render_origin_story.py SRC OUT_DIR SEG_MODEL.onnx WORK_DIR
All times are source seconds, from the Whisper transcript (Egyptian Arabic) and the speech envelope.
"""
import os, sys, math, subprocess, wave
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont

S = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, S + "/founder-events")
import music

SRC, OUT, SEG, WORK = sys.argv[1:5]
W, H, FPS, SR = 1080, 1920, 30, 48000
SW, SH = 360, 480                      # source frame
WHITE, BLACK, YEL, RED, GREEN, NAVY = (255, 255, 255), (0, 0, 0), (255, 214, 0), (232, 36, 52), (40, 200, 110), (16, 24, 48)
FD = S + "/founder-events/fonts/"
CAPY = 1560                            # caption line (on his chest; face sits at y ~520-900)


def font(name, size, wght=None):
    f = ImageFont.truetype(FD + name, size)
    if wght:
        f.set_variation_by_axes([wght])
    return f


MONT = lambda s, w=800: font("Montserrat[wght].ttf", s, w)
ANTON = lambda s: font("Anton-Regular.ttf", s)

SEGS = [  # body: (src a, src b, key, English caption)
    (0.00, 3.71, "pilot", "I'm a *pilot* — and I decided to work with *restaurants*"),
    (3.71, 7.35, "remember", "On a plane, there's no such thing as “*I remember*”"),
    (7.35, 10.37, "checklist", "There's a *checklist*. There are *systems*."),
    (10.37, 14.86, "booked", "Once I went to a restaurant I'd *booked* — in *Ramadan*"),
    (14.86, 18.92, "iftar", "at *iftar* time — you know you won't find *anywhere else*"),
    (18.92, 22.07, "went", "I had a *booking*, so I went…"),
    (22.07, 24.66, "door", "and stood at the door for *15+ minutes*"),
    (24.66, 26.64, "papers", "the hostess digging through *papers*"),
    (26.64, 28.39, "where", "“Where did you *book* from?”"),
    (28.39, 30.50, "unclear", ""),
    (30.50, 33.92, "system", "From that moment I said: this restaurant needs a *system*"),
    (33.92, 38.50, "everywhere", "Then I found out it's not just this one — it's *a lot of places*"),
    (38.50, 42.44, "reservya", "And that's where *Reservya* started."),
]
COLD = (3.71, 10.37)
COLD_CARD = [("“On a plane there's no ‘I remember’… there's a ", WHITE), ("CHECKLIST", YEL), (".”", WHITE)]
CTA = ("From a restaurant door… to Reservya", "Follow the journey ↓", "Tag a restaurant that needs this")
TAIL = 3.0


# ---------------------------------------------------------------- source frames, masks, look
def read_frames():
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", SRC, "-an", "-vf", f"fps={FPS},scale={SW}:{SH},hqdn3d=2:2:4:4",
                        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True)
    return np.frombuffer(p.stdout, np.uint8).reshape(-1, SH, SW, 3)


def masks(frames):
    """person masks (320x320 uint8) for every source frame, cached in WORK"""
    path = f"{WORK}/masks.npy"
    if os.path.exists(path):
        m = np.load(path)
        if len(m) == len(frames):
            return m
    import onnxruntime as ort
    sess = ort.InferenceSession(SEG)
    out = np.zeros((len(frames), 320, 320), np.uint8)
    mean, std = np.array([.485, .456, .406], np.float32), np.array([.229, .224, .225], np.float32)
    for i, f in enumerate(frames):
        x = (cv2.resize(f, (320, 320)).astype(np.float32) / 255 - mean) / std
        m = sess.run(None, {"input.1": x.transpose(2, 0, 1)[None]})[0][0, 0]
        m = (m - m.min()) / (m.max() - m.min() + 1e-9)
        out[i] = (m * 255).astype(np.uint8)
    np.save(path, out)
    return out


def clean_mask(m8):
    """full-res soft mask; above the shoulders keep only the head column (the car pillar leaks in otherwise)"""
    m = cv2.resize(m8.astype(np.float32) / 255, (SW, SH))
    rows = m[int(.18 * SH):int(.5 * SH)]
    cols = rows.sum(0)
    cx = (cols * np.arange(SW)).sum() / (cols.sum() + 1e-6) if cols.sum() > 5 else SW / 2
    yy, xx = np.mgrid[0:SH, 0:SW].astype(np.float32)
    head = np.exp(-((xx - cx) / (.21 * SW)) ** 2)
    upper = np.clip((.66 * SH - yy) / (.06 * SH), 0, 1)  # 1 above the shoulder line, fading to 0 below
    m = m * (1 - upper + upper * head)
    m = cv2.GaussianBlur(m, (0, 0), 1.6)
    return np.clip((m - .08) / .84, 0, 1)[..., None]


def look(f8, m):
    f = f8.astype(np.float32) / 255
    lum = f.mean(2, keepdims=True)
    fg = f * (1 - .30 * np.clip((lum - .78) / .22, 0, 1))      # pull blown highlights
    fg = fg + .07 * (1 - lum) ** 2                               # lift shadows on the face
    fg[..., 0] *= 1.05; fg[..., 1] *= 1.01; fg[..., 2] *= .95    # warmer skin
    g = fg.mean(2, keepdims=True); fg = g + (fg - g) * 1.14
    fg = (fg - .5) * 1.06 + .5
    bg = cv2.GaussianBlur(f, (0, 0), 10)
    bl = bg.mean(2, keepdims=True)
    bg = bg * (1 - .45 * np.clip((bl - .6) / .4, 0, 1)) * .62  # darken, kill the white window
    bg[..., 2] = bg[..., 2] * 1.08 + .015                         # cool, cinematic
    out = fg * m + bg * (1 - m)
    return np.clip(out, 0, 1)


def to_vertical(img, z=1.0, cx=.5, cy=.34, dx=0, dy=0, rot=0.0):
    """3:4 source -> 9:16 full screen: centre crop 270x480, upscale 4x, sharpen; z/cx/cy add punch-ins"""
    big = cv2.resize(img, (W * SW // 270, H), interpolation=cv2.INTER_LANCZOS4)  # 1440x1920
    x0 = (big.shape[1] - W) // 2
    big = big[:, x0:x0 + W]
    if z != 1 or rot or dx or dy:
        M = cv2.getRotationMatrix2D((cx * W, cy * H), rot, z)
        M[0, 2] += dx; M[1, 2] += dy
        big = cv2.warpAffine(big, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    blur = cv2.GaussianBlur(big, (0, 0), 2.0)
    big = np.clip(big + .55 * (big - blur), 0, 1)
    return big


# ---------------------------------------------------------------- graphics helpers
def text_img(segs, f, stroke=0, pad=10):
    d = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    bbs = [d.textbbox((0, 0), s, font=f, stroke_width=stroke) for s, _ in segs]
    asc, desc = f.getmetrics()
    w = sum(b[2] - b[0] for b in bbs) + 2 * pad
    im = Image.new("RGBA", (w, asc + desc + 2 * pad + 2 * stroke), (0, 0, 0, 0))
    x = pad
    for (s, col), bb in zip(segs, bbs):
        ImageDraw.Draw(im).text((x - bb[0], pad + stroke), s, font=f, fill=col, stroke_width=stroke, stroke_fill=BLACK)
        x += bb[2] - bb[0]
    return im


def lines_img(lines, f, stroke=0, gap=6, maxw=1000):
    ims = [text_img(l if isinstance(l, list) else [(l, WHITE)], f, stroke) for l in lines]
    w = max(i.width for i in ims)
    h = sum(i.height for i in ims) + gap * (len(ims) - 1)
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    y = 0
    for i in ims:
        out.alpha_composite(i, ((w - i.width) // 2, y)); y += i.height + gap
    if out.width > maxw:
        out = out.resize((maxw, int(out.height * maxw / out.width)), Image.LANCZOS)
    return out


def pill(txt, f, fg=BLACK, bg=YEL, pad=(30, 12), r=None):
    d = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    l, t, rr, b = d.textbbox((0, 0), txt, font=f)
    w, h = rr - l + 2 * pad[0], b - t + 2 * pad[1]
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle((0, 0, w - 1, h - 1), h // 2 if r is None else r, fill=bg)
    ImageDraw.Draw(im).text((pad[0] - l, pad[1] - t), txt, font=f, fill=fg)
    return im


def paste(fr, im, cx, cy, scale=1.0, alpha=1.0, rot=0.0):
    if alpha <= .01 or scale <= .01:
        return
    if scale != 1 or rot:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.BICUBIC)
        if rot:
            im = im.rotate(rot, Image.BICUBIC, expand=True)
    a = np.asarray(im).astype(np.float32) / 255
    x0, y0 = int(cx - im.width / 2), int(cy - im.height / 2)
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + im.width), min(H, y0 + im.height)
    if xb <= xa or yb <= ya:
        return
    s = a[ya - y0:yb - y0, xa - x0:xb - x0]
    al = s[..., 3:] * alpha
    fr[ya:yb, xa:xb] = fr[ya:yb, xa:xb] * (1 - al) + s[..., :3] * 255 * al


def pop(u):
    if u <= 0: return 0.0
    if u >= 1: return 1.0
    return 1 + 1.7 * (u - 1) ** 3 + .25 * math.sin(u * math.pi) * (1 - u)


def ease(u): u = min(max(u, 0), 1); return u * u * (3 - 2 * u)


def stamp(word, col=RED, size=100):
    f = ANTON(size)
    d = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    l, t, r, b = d.textbbox((0, 0), word, font=f)
    w, h = r - l + 70, b - t + 50
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    dd = ImageDraw.Draw(im)
    dd.rounded_rectangle((5, 5, w - 6, h - 6), 18, outline=col + (245,), width=11)
    dd.text((35 - l, 25 - t), word, font=f, fill=col + (245,))
    return im


def slam(fr, im, cx, cy, t, t0, rot=-8):
    if t < t0:
        return
    u = min(1, (t - t0) / .16)
    paste(fr, im, cx, cy, 2.0 - ease(u), min(1, u * 2), rot=rot)


def plane_icon(size=60, col=WHITE):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    s = size
    d.polygon([(s * .5, s * .05), (s * .58, s * .38), (s * .95, s * .58), (s * .95, s * .66), (s * .58, s * .55),
               (s * .56, s * .82), (s * .68, s * .92), (s * .68, s * .97), (s * .5, s * .91), (s * .32, s * .97),
               (s * .32, s * .92), (s * .44, s * .82), (s * .42, s * .55), (s * .05, s * .66), (s * .05, s * .58),
               (s * .42, s * .38)], fill=col)
    return im.rotate(-90, expand=True)


def boarding_pass(t):
    w, h = 900, 330
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, h - 1), 30, fill=(255, 255, 255, 248))
    d.rounded_rectangle((0, 0, w - 1, 78), 30, fill=NAVY + (255,)); d.rectangle((0, 40, w - 1, 78), fill=NAVY + (255,))
    d.text((34, 40), "BOARDING PASS", font=ANTON(48), fill=WHITE, anchor="lm")
    d.text((w - 34, 40), "SEAT 1A", font=MONT(30, 800), fill=YEL, anchor="rm")
    d.text((50, 120), "FROM", font=MONT(26, 700), fill=(120, 120, 130))
    d.text((50, 150), "PILOT", font=ANTON(96), fill=NAVY)
    d.text((w - 50, 120), "TO", font=MONT(26, 700), fill=(120, 120, 130), anchor="ra")
    d.text((w - 50, 150), "FOUNDER", font=ANTON(96), fill=RED, anchor="ra")
    u = ease((t - .35) / .8)
    x0, x1, y = 260, 500, 210
    d.line((x0, y, x0 + (x1 - x0) * u, y), fill=(180, 180, 190), width=5)
    im.alpha_composite(plane_icon(58, NAVY + (255,)), (int(x0 + (x1 - x0) * u) - 29, y - 29))
    for i in range(28):  # barcode
        bw = 4 if i % 3 else 8
        d.rectangle((50 + i * 16, 285, 50 + i * 16 + bw, 315), fill=(30, 30, 30))
    d.text((w - 50, 300), "RESERVYA · CAI", font=MONT(28, 800), fill=(60, 60, 70), anchor="rm")
    return im


def crescent(size=60, col=YEL):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((0, 0, size, size), fill=col)
    d.ellipse((size * .32, -size * .08, size * 1.2, size * .85), fill=(0, 0, 0, 0))
    return im


def check_card(items, t):
    """items: [(t0, text)]"""
    y = 260
    for t0, txt in items:
        if t < t0:
            break
        c = Image.new("RGBA", (620, 110), (0, 0, 0, 0))
        d = ImageDraw.Draw(c)
        d.rounded_rectangle((0, 0, 619, 109), 26, fill=(255, 255, 255, 245))
        d.ellipse((24, 22, 90, 88), fill=GREEN)
        d.line([(38, 56), (52, 70), (78, 40)], fill=WHITE, width=8)
        d.text((112, 55), txt, font=ANTON(64), fill=(20, 20, 20), anchor="lm")
        yield c, y, t - t0
        y += 128


def timer_card(sec):
    c = Image.new("RGBA", (760, 250), (0, 0, 0, 0))
    d = ImageDraw.Draw(c)
    d.rounded_rectangle((0, 0, 759, 249), 30, fill=(18, 18, 26, 240))
    d.text((380, 52), "WAITING AT THE DOOR", font=MONT(40, 900), fill=(230, 230, 235), anchor="mm")
    m, s = divmod(int(sec), 60)
    d.text((380, 160), f"{m:02d}:{s:02d}", font=ANTON(140), fill=RED if sec >= 600 else YEL, anchor="mm")
    return c


def bubble(who, txt, mine=False):
    f = MONT(48, 800)
    d = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    l, tp, r, b = d.textbbox((0, 0), txt, font=f)
    bw, bh = r - l + 70, b - tp + 86
    im = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    dd = ImageDraw.Draw(im)
    dd.rounded_rectangle((0, 0, bw - 1, bh - 1), 34, fill=(37, 211, 102, 250) if mine else (255, 255, 255, 250))
    dd.text((34, 14), who, font=MONT(28, 800), fill=(120, 60, 200))
    dd.text((34 - l, 54 - tp), txt, font=f, fill=(15, 15, 15))
    return im


def caption_pages(text):
    words, hl = [], False
    for wd in text.split():
        st = wd.lstrip("“").startswith("*")
        en = wd.rstrip(".,?!…—”").endswith("*")
        words.append((wd.replace("*", ""), hl or st))
        hl = (hl or st) and not en
    pages, cur = [], []
    for w_ in words:
        cur.append(w_)
        if len(cur) >= 3 and (len(cur) == 4 or w_[0][-1] in ",.?!—…”:"):
            pages.append(cur); cur = []
    if cur:
        if len(cur) == 1 and pages:
            pages[-1] += cur
        else:
            pages.append(cur)
    return pages


def caption_img(page):
    segs = [(w_.upper() + (" " if i < len(page) - 1 else ""), YEL if hl else WHITE) for i, (w_, hl) in enumerate(page)]
    return lines_img([segs], MONT(72, 900), stroke=8)


def quote_card(segs):
    im = lines_img([segs], MONT(58, 900), stroke=6, maxw=960)
    if im.width > 900:  # wrap into two lines
        words = "".join(s for s, _ in segs)
        cut = words.find("… ")
        l1 = [("“On a plane there's no ‘I remember’…", WHITE)]
        l2 = [("there's a ", WHITE), ("CHECKLIST", YEL), (".”", WHITE)]
        im = lines_img([l1, l2], MONT(62, 900), stroke=6, maxw=960)
    c = Image.new("RGBA", (im.width + 60, im.height + 40), (0, 0, 0, 0))
    ImageDraw.Draw(c).rounded_rectangle((0, 0, c.width - 1, c.height - 1), 28, fill=(0, 0, 0, 165))
    c.alpha_composite(im, (30, 20))
    return c


def wordmark(t):
    """RESERVYA reveal: letters drop in one by one"""
    word = "RESERVYA"
    f = MONT(150, 900)
    d = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    ws = [d.textbbox((0, 0), ch, font=f)[2] - d.textbbox((0, 0), ch, font=f)[0] for ch in word]
    total = sum(ws) + 8 * (len(word) - 1)
    im = Image.new("RGBA", (total + 40, 260), (0, 0, 0, 0))
    x = 20
    for i, (ch, w_) in enumerate(zip(word, ws)):
        u = ease((t - i * .06) / .25)
        if u > 0:
            layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
            ImageDraw.Draw(layer).text((x, 40 - 60 * (1 - u)), ch, font=f, fill=(255, 255, 255, int(255 * u)))
            im.alpha_composite(layer)
        x += w_ + 8
    if im.width > 980:
        im = im.resize((980, int(im.height * 980 / im.width)), Image.LANCZOS)
    return im


# ---------------------------------------------------------------- sound
rng = np.random.default_rng(3)


def voice(a, b):
    af = "highpass=f=100,afftdn=nf=-25,equalizer=f=200:t=q:w=1:g=1.5,equalizer=f=3200:t=q:w=1.2:g=3,acompressor=threshold=-20dB:ratio=3:attack=5:release=80"
    p = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{a}", "-t", f"{b - a}", "-i", SRC, "-vn", "-af", af,
                        "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True)
    x = np.frombuffer(p.stdout, np.float32).copy()
    n = int(round((b - a) * FPS)) * SR // FPS
    x = np.pad(x, (0, max(0, n - len(x))))[:n]
    f = int(.012 * SR)
    x[:f] *= np.linspace(0, 1, f); x[-f:] *= np.linspace(1, 0, f)
    return x


def chime():  # airline cabin "bing-bong"
    out = np.zeros(int(1.7 * SR))
    for k, f0 in enumerate((659.25, 523.25)):
        n = int(1.2 * SR); t = np.arange(n) / SR
        tone = (np.sin(2 * np.pi * f0 * t) + .3 * np.sin(2 * np.pi * 2 * f0 * t)) * np.exp(-t * 3.2)
        i = int(k * .45 * SR); out[i:i + n] += tone
    return out * .4


def tick():
    n = int(.04 * SR); t = np.arange(n) / SR
    return music.bp(rng.standard_normal(n), 2500, 6000) * np.exp(-t * 160) * .8


def pop_s():
    n = int(.08 * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * (900 - 4000 * t) * t) * np.exp(-t * 60) * .6


def paper():
    n = int(.5 * SR); t = np.arange(n) / SR
    env = sum(np.exp(-np.maximum(t - o, 0) * 25) * (t >= o) for o in (0, .12, .25, .33))
    return music.bp(rng.standard_normal(n), 1500, 7000) * env * .25


def shimmer():
    n = int(1.0 * SR); t = np.arange(n) / SR
    return sum(np.sin(2 * np.pi * f * t) * np.exp(-t * 4) for f in (1760, 2217, 2637, 3520)) * .06


def bed(seconds, b_reveal):
    """story bed: soft piano + pad, gentle pulse from the ramadan beat, riser into the Reservya reveal"""
    bpm = 84
    T = music.Track(seconds + 2, bpm)
    B = T.b
    prog = [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]]
    nb = int(seconds / B) + 1
    for b in range(0, nb, 2):
        ch = b // 4 % 4
        for i, m in enumerate(prog[ch]):
            T.put("music", music.piano(m, 2.6, .32), b + i * .04, 1)
        T.put("music", music.piano(prog[ch][-1] + 12, 1.2, .16), b + 1, 1)
        if b % 4 == 0:
            T.put("music", music.pad([m + 12 for m in prog[ch]], 4 * B, 1000), b, .12)
    for b in range(nb):
        if b * B < 12:
            continue
        if b % 4 == 0 or b % 4 == 2:
            T.put("drums", music.kick(.4, 110, 45, .3), b, .45); T.kicks.append(b)
        if b % 4 == 2:
            T.put("drums", music.snap(), b, .25)
        T.put("drums", music.hat(.03), b + .5, .06)
    return T.mix(.25)[:, 0], B


def render():
    os.makedirs(OUT, exist_ok=True); os.makedirs(WORK, exist_ok=True)
    src = read_frames()
    print("frames", len(src), flush=True)
    mk = masks(src)
    print("masks ok", flush=True)
    parts = [(COLD[0], COLD[1], "cold", "")] + SEGS
    tl, t = [], 0.0
    for a, b, key, cap in parts:
        tl.append((t, a, b, key, cap)); t += round((b - a) * FPS) / FPS
    body_end = t
    T = body_end + TAIL
    nfr = int(round(T * FPS))
    st = {key: t0 for t0, a, b, key, cap in tl if key != "cold"}
    cold_end = tl[1][0]

    def out_t(s):
        for t0, a, b, key, cap in tl[1:]:
            if a <= s < b:
                return t0 + s - a
        return body_end
    # ------------------------------------------------ audio
    n = int(T * SR) + SR
    vo = np.zeros(n)
    for t0, a, b, key, cap in tl:
        x = voice(a, b); i = int(t0 * SR); vo[i:i + len(x)] += x
    vo = vo / (np.abs(vo).max() + 1e-9) * .9
    reveal_t = st["reservya"] + 1.9
    mus, B = bed(T, reveal_t)
    mus = np.pad(mus, (0, max(0, n - len(mus))))[:n]
    env = np.convolve(np.abs(vo), np.ones(2400) / 2400, "same")
    duck = 1 - .7 * np.clip(env / (np.percentile(env, 80) + 1e-9), 0, 1)
    fx = np.zeros(n)

    def put(sig, at, g=1.0):
        i = int(at * SR); k = min(len(sig), n - i)
        if k > 0 and i >= 0: fx[i:i + k] += g * sig[:k]
    put(chime(), 0.0, 1.0)
    put(music.whoosh(.45), cold_end - .2, .7)
    put(pop_s(), st["checklist"] + .3, .8); put(pop_s(), st["checklist"] + 1.7, .8)
    put(shimmer(), st["booked"] + 3.4, 1.0)
    for k in range(int((st["papers"] + 1.9 - st["door"]) / .5)):
        put(tick(), st["door"] + k * .5, .7)
    put(paper(), st["papers"] + .1, 1.0)
    put(pop_s(), st["where"] + .05, .8)
    put(music.kick(.4, 120, 40, 1.2, 1.0) * .9, st["system"] + 2.6, .8)
    for k in range(5):
        put(music.kick(.3, 140, 50, .8, .8) * .4, st["everywhere"] + 1.0 + k * .45, .5)
    put(music.riser(2.2), reveal_t - 2.2, .9)
    put(music.impact(2.0), reveal_t, .9)
    mix = vo + .2 * mus / (np.abs(mus).max() + 1e-9) * duck + fx * .55
    mix = np.clip(mix, -1, 1)
    wav = f"{WORK}/mix.wav"
    with wave.open(wav, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((mix[:int(T * SR)] * 32767).astype(np.int16).tobytes())
    out = f"{OUT}/Reservya origin story - pilot to founder reel v1.mp4"
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                            "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
                            "-af", "loudnorm=I=-14:TP=-1", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out],
                           stdin=subprocess.PIPE)
    # captions
    caps = []
    for t0, a, b, key, cap in tl[1:]:
        if not cap:
            continue
        pages = caption_pages(cap)
        nw = sum(len(p) for p in pages)
        acc = 0
        for p in pages:
            ps = t0 + (b - a) * acc / nw; acc += len(p)
            caps.append((ps, t0 + (b - a) * acc / nw, caption_img(p)))
    qcard = quote_card(COLD_CARD)
    seg_i = 0
    last = None
    for fi in range(nfr):
        T_ = fi / FPS
        if T_ < body_end:
            while seg_i + 1 < len(tl) and T_ >= tl[seg_i + 1][0]:
                seg_i += 1
            t0, a, b, key, cap = tl[seg_i]
            lt = T_ - t0
            si = min(int(round((a + lt) * FPS)), len(src) - 1)
            img = look(src[si], clean_mask(mk[si]))
            last = img
        else:
            key, lt, img = "cta", T_ - body_end, last
        # camera
        z, rot, dx, dy = 1.0, 0.0, 0, 0
        page_i = sum(1 for c in caps if c[0] <= T_)
        if key == "cold":
            z = 1.0 + .08 * T_ / cold_end
        elif key == "cta":
            z = 1.08 + .03 * lt
        else:
            z = 1.0 if page_i % 2 == 0 else 1.12
            if lt < .18:
                z *= 1 + .07 * (1 - lt / .18) ** 2
            if key in ("door", "papers"):
                z = 1.12 + .14 * ease((T_ - st["door"]) / 4.5)  # slow push while he waits
            if key == "system" and T_ >= st["system"] + 2.6 and T_ < st["system"] + 2.95:
                u = (T_ - st["system"] - 2.6) / .35
                dx, dy, rot = 16 * math.sin(u * 30) * (1 - u), 10 * math.cos(u * 26) * (1 - u), .8 * math.sin(u * 20) * (1 - u)
        fr = to_vertical(img, z, .5, .34, dx, dy, rot) * 255
        # ---- overlays
        if key == "cold":
            paste(fr, boarding_pass(T_), W / 2, 270, pop(min(1, T_ / .3)), rot=-2)
            paste(fr, qcard, W / 2, CAPY, pop(min(1, (T_ - .2) / .25)))
        elif key == "cta":
            fr *= .45
            paste(fr, wordmark(9), W / 2, 760)
            paste(fr, lines_img([CTA[0]], MONT(54, 800), stroke=5), W / 2, 950, pop(min(1, lt / .3)))
            paste(fr, pill(CTA[1], MONT(60, 900), fg=BLACK, bg=YEL), W / 2, 1100, pop(min(1, (lt - .3) / .3)))
            paste(fr, pill(CTA[2] + "  →", MONT(46, 800), fg=WHITE, bg=(220, 30, 40)), W / 2, 1520, pop(min(1, (lt - .7) / .3)))
        else:
            for cs, ce, im in caps:
                if cs <= T_ < ce:
                    paste(fr, im, W / 2, CAPY, pop(min(1, (T_ - cs) / .12)))
            if key == "pilot":
                paste(fr, pill("PILOT  →  FOUNDER", ANTON(80), fg=WHITE, bg=NAVY + (235,), pad=(40, 10), r=18), W / 2, 260, pop(min(1, lt / .25)))
            if key in ("remember", "checklist"):
                tt = T_ - st["remember"]
                paste(fr, lines_img([[("NO ", WHITE), ("“I REMEMBER”", RED)]], ANTON(100), stroke=7), W / 2, 170, pop(min(1, tt / .25)))
                for c, y, u in check_card([(st["checklist"] + .3, "CHECKLIST"), (st["checklist"] + 1.7, "SYSTEMS")], T_):
                    paste(fr, c, W / 2, y + 60, pop(min(1, u / .25)))
            if key in ("booked", "iftar"):
                tt = T_ - (st["booked"] + 3.4)
                if tt > 0:
                    ch = pill("      RAMADAN · IFTAR", ANTON(76), fg=BLACK, bg=YEL, pad=(36, 10), r=18)
                    ch.alpha_composite(crescent(62, (40, 30, 0, 255)), (26, (ch.height - 62) // 2))
                    paste(fr, ch, W / 2, 260, pop(min(1, tt / .25)))
                if key == "iftar" and lt > 1.6:
                    paste(fr, lines_img([[("NO ", WHITE), ("PLAN B", YEL)]], ANTON(96), stroke=7), W / 2, 400, pop(min(1, (lt - 1.6) / .2)))
            if key in ("door", "papers", "where"):
                u = (T_ - st["door"]) / (st["where"] - st["door"])
                paste(fr, timer_card(min(1, u) * 15 * 60), W / 2, 260, pop(min(1, (T_ - st["door"]) / .25)))
                if key in ("papers", "where"):
                    if key == "where":
                        paste(fr, bubble("Hostess", "Where did you book from??"), W / 2, 470, pop(min(1, lt / .22)))
            if key == "unclear":
                paste(fr, timer_card(15 * 60), W / 2, 260)
            if key == "system":
                slam(fr, stamp("NEEDS A SYSTEM", size=92), W / 2, 300, T_, st["system"] + 2.6, rot=-6)
            if key == "everywhere":
                paste(fr, lines_img([[("NOT JUST ", WHITE), ("ONE", YEL), (" RESTAURANT", WHITE)]], ANTON(90), stroke=7), W / 2, 180, pop(min(1, lt / .2)))
                for k, (x, y, r) in enumerate(((230, 330, -8), (560, 300, 6), (850, 350, -4), (380, 450, 5), (720, 460, -7))):
                    slam(fr, stamp("NO SYSTEM", size=52), x, y, T_, st["everywhere"] + 1.0 + k * .45, rot=r)
            if key == "reservya":
                rt = T_ - reveal_t
                if rt > -.25:
                    fr *= 1 - .45 * ease((rt + .25) / .4)
                    if rt < .12 and rt > 0:
                        fr = fr + (255 - fr) * (1 - rt / .12) * .8
                    paste(fr, wordmark(max(0, rt)), W / 2, 760)
                    if rt > .7:
                        paste(fr, lines_img(["Born at a restaurant door."], MONT(54, 800), stroke=5), W / 2, 950, 1, ease((rt - .7) / .4))
        g2 = min(1, T_ / .12, (T - T_) / .35)
        if g2 < 1: fr *= max(g2, 0)
        enc.stdin.write(np.clip(fr, 0, 255).astype(np.uint8).tobytes())
        if fi % 300 == 0:
            print("frame", fi, "/", nfr, flush=True)
    enc.stdin.close(); enc.wait()
    print(out, f"{T:.1f}s", flush=True)


if __name__ == "__main__":
    render()
