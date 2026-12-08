#!/usr/bin/env python3
"""
Generates original royalty-free WAV audio and custom 3D-shaded illustrated PNG
icons, avatars, badges, adaptive launcher icons, and Play Store graphics for
Word Connect X.
"""
import math
import os
import random
import wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, "app", "src", "main", "res")
RAW = os.path.join(RES, "raw")
DRAWABLE = os.path.join(RES, "drawable-xxhdpi")
STORE = os.path.join(ROOT, "store_assets")
os.makedirs(RAW, exist_ok=True)
os.makedirs(DRAWABLE, exist_ok=True)
os.makedirs(STORE, exist_ok=True)

SR = 44100


# ============================================================================
# 1. AUDIO SYNTHESIS (Clean, non-clipping, gentle fantasy palette)
# ============================================================================

def save_wav(name: str, samples: np.ndarray):
    path = os.path.join(RAW, f"{name}.wav")
    peak = np.max(np.abs(samples))
    if peak > 0.92:
        samples = samples * (0.92 / peak)
    data = (np.clip(samples, -1.0, 1.0) * 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())


def bell_tone(freq: float, dur: float, vol: float = 0.4, decay: float = 7.0, harmonics=(1.0, 0.35, 0.14)):
    n = int(dur * SR)
    t = np.arange(n) / SR
    attack = np.minimum(t / 0.008, 1.0)
    out = np.zeros(n)
    for k, amp in enumerate(harmonics, start=1):
        out += amp * np.sin(2.0 * math.pi * freq * k * t)
    return out * attack * np.exp(-t * decay) * vol


def mix_into(dst: np.ndarray, sig: np.ndarray, start_sec: float):
    s = int(start_sec * SR)
    if s >= len(dst):
        return
    e = min(len(dst), s + len(sig))
    dst[s:e] += sig[: e - s]


def generate_all_audio():
    print("Synthesizing audio...")
    # Button press: warm glassy tap
    btn = np.zeros(int(0.08 * SR))
    mix_into(btn, bell_tone(640, 0.075, 0.32, decay=38, harmonics=(1.0, 0.2)), 0.0)
    mix_into(btn, bell_tone(960, 0.055, 0.14, decay=45, harmonics=(1.0,)), 0.0)
    save_wav("sfx_btn", btn)

    # Ascending pentatonic crystal chimes for letter wheel selection (0..7)
    pent = [523.25, 587.33, 659.25, 783.99, 880.00, 1046.50, 1174.66, 1318.51]
    for i, f in enumerate(pent):
        ch = bell_tone(f, 0.16, 0.35, decay=18, harmonics=(1.0, 0.3, 0.1))
        save_wav(f"sfx_select_{i}", ch)

    # Correct word: shimmering 3-note arpeggio
    ok = np.zeros(int(0.65 * SR))
    for i, f in enumerate((523.25, 659.25, 783.99, 1046.50)):
        mix_into(ok, bell_tone(f, 0.36, 0.28, decay=8.5, harmonics=(1.0, 0.35, 0.12)), i * 0.055)
    save_wav("sfx_word_ok", ok)

    # Incorrect word: soft muffled low double tap (non-punishing)
    bad = np.zeros(int(0.28 * SR))
    mix_into(bad, bell_tone(210, 0.12, 0.30, decay=24, harmonics=(1.0, 0.15)), 0.0)
    mix_into(bad, bell_tone(165, 0.15, 0.28, decay=22, harmonics=(1.0, 0.10)), 0.07)
    save_wav("sfx_word_bad", bad)

    # Tile placement: soft crystal click
    tile = bell_tone(880, 0.08, 0.24, decay=32, harmonics=(1.0, 0.25))
    save_wav("sfx_tile_place", tile)

    # Bonus word sparkle
    bonus = np.zeros(int(0.55 * SR))
    for i, f in enumerate((783.99, 987.77, 1174.66, 1567.98)):
        mix_into(bonus, bell_tone(f, 0.28, 0.24, decay=11, harmonics=(1.0, 0.2)), i * 0.05)
    save_wav("sfx_bonus", bonus)

    # Coin collection clink
    coin = np.zeros(int(0.38 * SR))
    mix_into(coin, bell_tone(1318.51, 0.10, 0.30, decay=28, harmonics=(1.0, 0.2)), 0.0)
    mix_into(coin, bell_tone(1975.53, 0.24, 0.32, decay=13, harmonics=(1.0, 0.15)), 0.065)
    save_wav("sfx_coin", coin)

    # Treasure chest open
    chest = np.zeros(int(1.0 * SR))
    for i, f in enumerate((392.00, 493.88, 587.33, 783.99, 987.77, 1174.66)):
        mix_into(chest, bell_tone(f, 0.45, 0.26, decay=6.5, harmonics=(1.0, 0.4, 0.15)), i * 0.08)
    save_wav("sfx_chest", chest)

    # Victory fanfare
    win = np.zeros(int(1.7 * SR))
    fanfare = [(523.25, 0.0), (659.25, 0.11), (783.99, 0.22), (1046.50, 0.36), (783.99, 0.52), (1046.50, 0.66), (1318.51, 0.80)]
    for f, t0 in fanfare:
        mix_into(win, bell_tone(f, 0.65, 0.28, decay=4.5, harmonics=(1.0, 0.4, 0.18)), t0)
    save_wav("sfx_win", win)

    # World unlock
    world = np.zeros(int(1.5 * SR))
    for i, f in enumerate((440.0, 554.37, 659.25, 880.0, 1108.73, 1318.51)):
        mix_into(world, bell_tone(f, 0.70, 0.25, decay=4.0, harmonics=(1.0, 0.35, 0.15)), i * 0.10)
    save_wav("sfx_world_unlock", world)

    # Looping fantasy background music (32s, seamless crossfaded loop, gentle harp + warm pad)
    dur_total = 32.0
    track = np.zeros(int(dur_total * SR))
    chords = [
        (48, [60, 64, 67, 71]),  # Cmaj7
        (45, [57, 60, 64, 69]),  # Am7
        (41, [53, 57, 60, 64]),  # Fmaj7
        (43, [55, 59, 62, 67]),  # G6
    ]
    def midi(m): return 440.0 * (2.0 ** ((m - 69) / 12.0))
    rng = random.Random(2026)
    bar = 4.0
    for rep in range(2):
        for bi, (bass, notes) in enumerate(chords):
            base = (rep * 4 + bi) * bar
            # Soft evolving pad
            n_bar = int(bar * SR)
            tt = np.arange(n_bar) / SR
            env = np.minimum(tt / 0.8, 1.0) * np.minimum((bar - tt) / 0.8, 1.0)
            pad = np.zeros(n_bar)
            for m in notes[:3]:
                pad += 0.032 * np.sin(2.0 * math.pi * midi(m) * tt)
            mix_into(track, pad * env, base)
            # Harp arpeggio
            arp = notes + [notes[2] + 12, notes[1] + 12]
            for step in range(8):
                m = arp[step % len(arp)]
                if step == 6 and rng.random() < 0.5:
                    m += 2
                mix_into(track, bell_tone(midi(m), 0.9, 0.075, decay=4.5, harmonics=(1.0, 0.25)), base + step * 0.5)
            # Gentle bass root
            mix_into(track, bell_tone(midi(bass), 1.8, 0.09, decay=2.2, harmonics=(1.0, 0.2)), base)
            mix_into(track, bell_tone(midi(bass), 1.4, 0.06, decay=2.8, harmonics=(1.0, 0.15)), base + 2.0)

    # Smooth loop boundary crossfade
    fade = int(1.0 * SR)
    ramp = np.linspace(0.0, 1.0, fade)
    track[:fade] *= ramp
    track[-fade:] *= ramp[::-1]
    save_wav("music_fantasy", track * 0.85)
    print("Audio synthesis complete.")


# ============================================================================
# 2. 3D-SHADED ILLUSTRATED GRAPHICS HELPERS
# ============================================================================

def load_bold_font(size: int):
    for candidate in (
        "C:/Windows/Fonts/arialbd.ttf",
        "C:/Windows/Fonts/calibrib.ttf",
        "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/segoeuib.ttf",
    ):
        if os.path.exists(candidate):
            try:
                return ImageFont.truetype(candidate, size)
            except Exception:
                pass
    return ImageFont.load_default()


def vertical_gradient(w: int, h: int, top_rgba, bot_rgba) -> Image.Image:
    ys = np.linspace(0.0, 1.0, h)[:, None, None]
    t = np.array(top_rgba, dtype=np.float32)[None, None, :]
    b = np.array(bot_rgba, dtype=np.float32)[None, None, :]
    arr = np.clip(t * (1.0 - ys) + b * ys, 0, 255).astype(np.uint8)
    arr = np.broadcast_to(arr, (h, w, 4)).copy()
    return Image.fromarray(arr, "RGBA")


def draw_sparkle(draw: ImageDraw.ImageDraw, cx: float, cy: float, r: float, color=(255, 245, 180, 240)):
    pts = []
    for i in range(8):
        ang = i * math.pi / 4.0
        rad = r if i % 2 == 0 else r * 0.26
        pts.append((cx + math.cos(ang) * rad, cy + math.sin(ang) * rad))
    draw.polygon(pts, fill=color)


def draw_beveled_tile(img: Image.Image, box, r: int, top_c, bot_c, rim_c, shadow_offset=12):
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    # Soft drop shadow
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.rounded_rectangle([x0, y0 + shadow_offset, x1, y1 + shadow_offset], radius=r, fill=(18, 8, 42, 140))
    sh = sh.filter(ImageFilter.GaussianBlur(max(2, shadow_offset // 2)))
    img.alpha_composite(sh)

    # Extruded 3D bottom lip
    base = Image.new("RGBA", img.size, (0, 0, 0, 0))
    bd = ImageDraw.Draw(base)
    dark_lip = (max(0, bot_c[0] - 55), max(0, bot_c[1] - 55), max(0, bot_c[2] - 45), 255)
    bd.rounded_rectangle([x0, y0 + max(4, shadow_offset // 2), x1, y1 + max(4, shadow_offset // 2)], radius=r, fill=dark_lip)
    img.alpha_composite(base)

    # Gradient face clipped to rounded rect
    grad = vertical_gradient(w, h, top_c, bot_c)
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, h - 1], radius=r, fill=255)
    face = Image.new("RGBA", img.size, (0, 0, 0, 0))
    face.paste(grad, (x0, y0), mask)
    img.alpha_composite(face)

    # Top gloss highlight + rim border
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.rounded_rectangle([x0 + w * 0.08, y0 + h * 0.06, x1 - w * 0.08, y0 + h * 0.34], radius=max(4, r // 2), fill=(255, 255, 255, 65))
    od.rounded_rectangle([x0, y0, x1, y1], radius=r, outline=rim_c, width=max(2, w // 28))
    img.alpha_composite(ov)


def make_app_icon(size: int, round_mask: bool = False, adaptive_fg: bool = False) -> Image.Image:
    S = max(size * 3, 384)
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))

    if not adaptive_fg:
        # Deep royal purple -> midnight indigo sky
        bg = vertical_gradient(S, S, (112, 72, 217, 255), (41, 20, 92, 255))
        # Radial glow center
        yy, xx = np.mgrid[0:S, 0:S]
        dist = np.sqrt(((xx - S * 0.5) / (S * 0.48)) ** 2 + ((yy - S * 0.42) / (S * 0.48)) ** 2)
        glow = np.clip(1.0 - dist, 0.0, 1.0) ** 2.0
        bg_arr = np.array(bg, dtype=np.float32)
        bg_arr[:, :, 0] = np.clip(bg_arr[:, :, 0] + glow * 75, 0, 255)
        bg_arr[:, :, 1] = np.clip(bg_arr[:, :, 1] + glow * 45, 0, 255)
        bg_arr[:, :, 2] = np.clip(bg_arr[:, :, 2] + glow * 110, 0, 255)
        bg = Image.fromarray(bg_arr.astype(np.uint8), "RGBA")

        mask = Image.new("L", (S, S), 0)
        md = ImageDraw.Draw(mask)
        if round_mask:
            md.ellipse([0, 0, S - 1, S - 1], fill=255)
        else:
            md.rounded_rectangle([0, 0, S - 1, S - 1], radius=int(S * 0.22), fill=255)
        img.paste(bg, (0, 0), mask)

        # Golden outer frame highlight
        rim = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        rd = ImageDraw.Draw(rim)
        pad = int(S * 0.03)
        if round_mask:
            rd.ellipse([pad, pad, S - pad, S - pad], outline=(255, 211, 106, 170), width=max(3, S // 45))
        else:
            rd.rounded_rectangle([pad, pad, S - pad, S - pad], radius=int(S * 0.20), outline=(255, 211, 106, 170), width=max(3, S // 45))
        img.alpha_composite(rim)

    # Golden glowing ring behind central tile
    ring = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    rd = ImageDraw.Draw(ring)
    m = int(S * (0.20 if adaptive_fg else 0.14))
    rd.ellipse([m, m, S - m, S - m], outline=(255, 211, 106, 220), width=max(5, S // 26))
    rd.ellipse([m + S // 30, m + S // 30, S - m - S // 30, S - m - S // 30], outline=(168, 154, 255, 160), width=max(2, S // 60))
    img.alpha_composite(ring)

    # Central tilted 3D Golden Tile with "W" and emerald crystal accent "X"
    tile_pad = int(S * (0.26 if adaptive_fg else 0.22))
    draw_beveled_tile(
        img,
        (tile_pad, tile_pad - int(S * 0.02), S - tile_pad, S - tile_pad - int(S * 0.02)),
        r=int(S * 0.11),
        top_c=(255, 232, 145, 255),
        bot_c=(228, 158, 36, 255),
        rim_c=(255, 250, 215, 240),
        shadow_offset=int(S * 0.04),
    )

    td = ImageDraw.Draw(img)
    f_w = load_bold_font(int(S * (0.31 if adaptive_fg else 0.35)))
    cx, cy = S // 2, int(S * 0.47)
    td.text((cx, cy + int(S * 0.015)), "W", font=f_w, fill=(92, 42, 12, 140), anchor="mm")
    td.text((cx, cy), "W", font=f_w, fill=(41, 20, 92, 255), anchor="mm")

    # Small emerald badge "X" at bottom-right of tile
    bx0, by0 = int(S * 0.56), int(S * 0.55)
    bx1, by1 = int(S * 0.78), int(S * 0.77)
    if adaptive_fg:
        bx0, by0, bx1, by1 = int(S * 0.54), int(S * 0.53), int(S * 0.74), int(S * 0.73)
    draw_beveled_tile(
        img, (bx0, by0, bx1, by1), r=int(S * 0.05),
        top_c=(92, 242, 174, 255), bot_c=(32, 170, 108, 255),
        rim_c=(220, 255, 238, 255), shadow_offset=int(S * 0.02)
    )
    f_x = load_bold_font(int((bx1 - bx0) * 0.68))
    td = ImageDraw.Draw(img)
    td.text(((bx0 + bx1) // 2, (by0 + by1) // 2), "X", font=f_x, fill=(248, 255, 252, 255), anchor="mm")

    # Sparkles
    sd = ImageDraw.Draw(img)
    draw_sparkle(sd, S * 0.24, S * 0.24, S * 0.055)
    draw_sparkle(sd, S * 0.76, S * 0.27, S * 0.040, (168, 235, 255, 235))
    draw_sparkle(sd, S * 0.25, S * 0.72, S * 0.035, (255, 225, 130, 230))

    return img.resize((size, size), Image.Resampling.LANCZOS)


def generate_icons_and_store_assets():
    print("Generating adaptive + legacy app icons and store graphics...")
    sizes = {"mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}
    for d, sz in sizes.items():
        mdir = os.path.join(RES, f"mipmap-{d}")
        os.makedirs(mdir, exist_ok=True)
        make_app_icon(sz, round_mask=False).save(os.path.join(mdir, "ic_launcher.png"))
        make_app_icon(sz, round_mask=True).save(os.path.join(mdir, "ic_launcher_round.png"))
        make_app_icon(int(sz * 2.25), adaptive_fg=True).save(os.path.join(mdir, "ic_launcher_foreground.png"))

    # Adaptive icon XML
    anydpi = os.path.join(RES, "mipmap-anydpi-v26")
    os.makedirs(anydpi, exist_ok=True)
    adaptive_xml = '''<?xml version="1.0" encoding="utf-8"?>
<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">
    <background android:drawable="@color/ic_launcher_background"/>
    <foreground android:drawable="@mipmap/ic_launcher_foreground"/>
</adaptive-icon>
'''
    for fn in ("ic_launcher.xml", "ic_launcher_round.xml"):
        with open(os.path.join(anydpi, fn), "w", encoding="utf-8") as f:
            f.write(adaptive_xml)

    # Play Store 512x512 icon
    make_app_icon(512, round_mask=False).save(os.path.join(STORE, "play_store_icon_512.png"))

    # Play Store Feature Graphic 1024x500
    W, H = 1024, 500
    fg = vertical_gradient(W, H, (56, 28, 128, 255), (26, 12, 66, 255))
    # Ambient radial lights
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.ellipse([40, 40, 460, 460], fill=(112, 72, 217, 90))
    od.ellipse([540, -40, 1000, 420], fill=(70, 93, 232, 85))
    od.ellipse([260, 260, 800, 600], fill=(255, 211, 106, 36))
    ov = ov.filter(ImageFilter.GaussianBlur(42))
    fg.alpha_composite(ov)

    # Floating crystal tiles in background
    for bx, by, ch, tc, bc in [
        (740, 75, "A", (168, 154, 255, 255), (112, 72, 217, 255)),
        (845, 110, "R", (92, 242, 174, 255), (34, 172, 110, 255)),
        (790, 195, "T", (255, 232, 145, 255), (228, 158, 36, 255)),
        (895, 225, "S", (168, 154, 255, 255), (112, 72, 217, 255)),
        (715, 290, "X", (255, 232, 145, 255), (228, 158, 36, 255)),
    ]:
        draw_beveled_tile(fg, (bx, by, bx + 84, by + 84), 18, tc, bc, (255, 245, 210, 220), 8)
        d = ImageDraw.Draw(fg)
        fnt = load_bold_font(44)
        d.text((bx + 42, by + 42), ch, font=fnt, fill=(41, 20, 92, 255), anchor="mm")

    # Left icon emblem
    emblem = make_app_icon(240, round_mask=False)
    fg.alpha_composite(emblem, (72, 130))

    # Title + Subtitle
    d = ImageDraw.Draw(fg)
    f_title = load_bold_font(62)
    f_sub = load_bold_font(26)
    d.text((352, 194), "WORD CONNECT X", font=f_title, fill=(20, 8, 50, 190), anchor="lm")
    d.text((350, 190), "WORD CONNECT X", font=f_title, fill=(255, 224, 130, 255), anchor="lm")
    d.text((352, 258), "3D Fantasy Crossword Adventure", font=f_sub, fill=(230, 222, 255, 240), anchor="lm")
    d.text((352, 305), "5,000+ Offline Levels  •  10 Magical Worlds  •  Jesse Dev", font=load_bold_font(20), fill=(168, 225, 210, 230), anchor="lm")
    for sx, sy, sr in [(330, 110, 14), (660, 85, 16), (955, 385, 18), (640, 390, 12)]:
        draw_sparkle(d, sx, sy, sr)
    fg.save(os.path.join(STORE, "feature_graphic_1024x500.png"))


# ============================================================================
# 3. CUSTOM 3D GAME ICONS, AVATARS, AND ACHIEVEMENT BADGES
# ============================================================================

def render_icon(name: str, builder_fn, size=144):
    S = size * 3
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    builder_fn(img, S)
    img.resize((size, size), Image.Resampling.LANCZOS).save(os.path.join(DRAWABLE, f"{name}.png"))


def ic_coin(img, S):
    d = ImageDraw.Draw(img)
    m = int(S * 0.10)
    d.ellipse([m, m + S // 24, S - m, S - m + S // 24], fill=(130, 75, 10, 150))
    d.ellipse([m, m + S // 36, S - m, S - m + S // 36], fill=(176, 105, 14, 255))
    d.ellipse([m, m, S - m, S - m], fill=(255, 211, 106, 255), outline=(255, 246, 198, 255), width=S // 24)
    im = int(S * 0.21)
    d.ellipse([im, im, S - im, S - im], fill=(238, 168, 38, 255), outline=(255, 232, 150, 220), width=S // 36)
    # 5-point star in center
    cx, cy = S / 2, S / 2
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        r = S * (0.19 if i % 2 == 0 else 0.085)
        pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    d.polygon(pts, fill=(255, 244, 190, 255))
    d.arc([m + S // 18, m + S // 18, S - m - S // 18, S - m - S // 18], 200, 320, fill=(255, 255, 255, 150), width=S // 28)


def ic_star(img, S, gold=True):
    d = ImageDraw.Draw(img)
    cx, cy = S / 2, S * 0.52
    for dy, col in ([(S * 0.04, (90, 45, 5, 150))] if gold else []) + [(0, (255, 214, 96, 255) if gold else (92, 74, 142, 160))]:
        pts = []
        for i in range(10):
            a = -math.pi / 2 + i * math.pi / 5
            r = S * (0.42 if i % 2 == 0 else 0.19)
            pts.append((cx + math.cos(a) * r, cy + dy + math.sin(a) * r))
        d.polygon(pts, fill=col)
    if gold:
        inner = []
        for i in range(10):
            a = -math.pi / 2 + i * math.pi / 5
            r = S * (0.28 if i % 2 == 0 else 0.12)
            inner.append((cx + math.cos(a) * r, cy - S * 0.01 + math.sin(a) * r))
        d.polygon(inner, fill=(255, 244, 175, 200))


def ic_crown(img, S):
    d = ImageDraw.Draw(img)
    pts = [
        (S * 0.14, S * 0.74), (S * 0.10, S * 0.34), (S * 0.32, S * 0.50),
        (S * 0.50, S * 0.22), (S * 0.68, S * 0.50), (S * 0.90, S * 0.34),
        (S * 0.86, S * 0.74),
    ]
    d.polygon([(x, y + S * 0.03) for x, y in pts], fill=(140, 78, 10, 170))
    d.polygon(pts, fill=(255, 208, 86, 255), outline=(255, 246, 198, 255))
    d.rounded_rectangle([S * 0.13, S * 0.70, S * 0.87, S * 0.84], radius=S * 0.05, fill=(224, 152, 26, 255), outline=(255, 236, 165, 255), width=S // 36)
    for gx, gy, gc in [(0.50, 0.22, (66, 217, 146, 255)), (0.10, 0.34, (168, 154, 255, 255)), (0.90, 0.34, (168, 154, 255, 255))]:
        r = S * 0.055
        d.ellipse([S * gx - r, S * gy - r, S * gx + r, S * gy + r], fill=gc, outline=(255, 255, 255, 230), width=S // 60)


def ic_chest(img, S, opened=False):
    d = ImageDraw.Draw(img)
    # Shadow
    d.ellipse([S * 0.14, S * 0.74, S * 0.86, S * 0.90], fill=(18, 8, 42, 120))
    # Chest body
    draw_beveled_tile(img, (int(S * 0.14), int(S * 0.44), int(S * 0.86), int(S * 0.82)), int(S * 0.08), (138, 84, 232, 255), (72, 34, 148, 255), (255, 211, 106, 255), int(S * 0.03))
    d = ImageDraw.Draw(img)
    if opened:
        # Glowing treasure inside
        d.ellipse([S * 0.22, S * 0.28, S * 0.78, S * 0.56], fill=(255, 224, 110, 230))
        draw_beveled_tile(img, (int(S * 0.14), int(S * 0.14), int(S * 0.86), int(S * 0.36)), int(S * 0.08), (168, 118, 255, 255), (96, 48, 184, 255), (255, 211, 106, 255), 0)
        d = ImageDraw.Draw(img)
        draw_sparkle(d, S * 0.50, S * 0.38, S * 0.11, (255, 252, 200, 255))
    else:
        draw_beveled_tile(img, (int(S * 0.12), int(S * 0.24), int(S * 0.88), int(S * 0.50)), int(S * 0.12), (168, 118, 255, 255), (96, 48, 184, 255), (255, 211, 106, 255), 0)
        d = ImageDraw.Draw(img)
        # Golden clasp
        d.rounded_rectangle([S * 0.43, S * 0.42, S * 0.57, S * 0.60], radius=S * 0.03, fill=(255, 214, 104, 255), outline=(255, 248, 210, 255), width=S // 48)


def ic_hint_bulb(img, S):
    d = ImageDraw.Draw(img)
    d.ellipse([S * 0.22, S * 0.12, S * 0.78, S * 0.68], fill=(255, 220, 100, 70))
    d.ellipse([S * 0.28, S * 0.16, S * 0.72, S * 0.60], fill=(255, 222, 106, 255), outline=(255, 248, 205, 255), width=S // 32)
    d.polygon([(S * 0.34, S * 0.50), (S * 0.66, S * 0.50), (S * 0.60, S * 0.68), (S * 0.40, S * 0.68)], fill=(238, 170, 42, 255))
    d.rounded_rectangle([S * 0.39, S * 0.68, S * 0.61, S * 0.82], radius=S * 0.04, fill=(168, 154, 255, 255), outline=(248, 245, 255, 220), width=S // 48)
    draw_sparkle(d, S * 0.50, S * 0.36, S * 0.12, (255, 255, 235, 240))


def ic_wand(img, S):
    d = ImageDraw.Draw(img)
    d.line([(S * 0.20, S * 0.80), (S * 0.64, S * 0.36)], fill=(112, 72, 217, 255), width=int(S * 0.11))
    d.line([(S * 0.20, S * 0.80), (S * 0.64, S * 0.36)], fill=(198, 180, 255, 255), width=int(S * 0.05))
    cx, cy = S * 0.68, S * 0.32
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        r = S * (0.24 if i % 2 == 0 else 0.10)
        pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    d.polygon(pts, fill=(255, 214, 96, 255), outline=(255, 250, 215, 255))
    draw_sparkle(d, S * 0.36, S * 0.26, S * 0.07, (66, 217, 146, 245))
    draw_sparkle(d, S * 0.82, S * 0.60, S * 0.06, (255, 230, 140, 245))


def ic_target(img, S):
    d = ImageDraw.Draw(img)
    for r, col in [(0.38, (70, 93, 232, 255)), (0.26, (255, 211, 106, 255)), (0.14, (66, 217, 146, 255))]:
        d.ellipse([S * (0.5 - r), S * (0.5 - r), S * (0.5 + r), S * (0.5 + r)], outline=col, width=max(4, S // 18))
    d.ellipse([S * 0.43, S * 0.43, S * 0.57, S * 0.57], fill=(255, 236, 150, 255))
    for x0, y0, x1, y1 in [(0.5, 0.06, 0.5, 0.24), (0.5, 0.76, 0.5, 0.94), (0.06, 0.5, 0.24, 0.5), (0.76, 0.5, 0.94, 0.5)]:
        d.line([(S * x0, S * y0), (S * x1, S * y1)], fill=(255, 236, 150, 255), width=max(4, S // 22))


def ic_crystal_burst(img, S):
    d = ImageDraw.Draw(img)
    crystals = [
        ([(0.50, 0.10), (0.66, 0.36), (0.60, 0.78), (0.40, 0.78), (0.34, 0.36)], (66, 217, 146, 255)),
        ([(0.24, 0.28), (0.40, 0.46), (0.36, 0.82), (0.18, 0.74), (0.14, 0.44)], (168, 154, 255, 255)),
        ([(0.76, 0.28), (0.86, 0.44), (0.82, 0.74), (0.64, 0.82), (0.60, 0.46)], (255, 211, 106, 255)),
    ]
    for pts, col in crystals:
        d.polygon([(S * x, S * y) for x, y in pts], fill=col, outline=(255, 255, 255, 230))
    draw_sparkle(d, S * 0.50, S * 0.34, S * 0.09, (255, 255, 240, 245))


def ic_shuffle(img, S):
    d = ImageDraw.Draw(img)
    w = max(5, S // 12)
    d.arc([S * 0.16, S * 0.22, S * 0.84, S * 0.78], 205, 345, fill=(255, 215, 110, 255), width=w)
    d.arc([S * 0.16, S * 0.22, S * 0.84, S * 0.78], 25, 165, fill=(168, 225, 255, 255), width=w)
    d.polygon([(S * 0.86, S * 0.44), (S * 0.68, S * 0.34), (S * 0.74, S * 0.54)], fill=(255, 215, 110, 255))
    d.polygon([(S * 0.14, S * 0.56), (S * 0.32, S * 0.66), (S * 0.26, S * 0.46)], fill=(168, 225, 255, 255))


def ic_lock(img, S):
    d = ImageDraw.Draw(img)
    d.arc([S * 0.30, S * 0.16, S * 0.70, S * 0.56], 180, 360, fill=(220, 210, 255, 255), width=max(6, S // 12))
    draw_beveled_tile(img, (int(S * 0.22), int(S * 0.42), int(S * 0.78), int(S * 0.84)), int(S * 0.08), (255, 222, 116, 255), (210, 144, 30, 255), (255, 248, 210, 255), int(S * 0.02))
    d = ImageDraw.Draw(img)
    d.ellipse([S * 0.44, S * 0.55, S * 0.56, S * 0.67], fill=(41, 20, 92, 255))
    d.polygon([(S * 0.47, S * 0.63), (S * 0.53, S * 0.63), (S * 0.55, S * 0.75), (S * 0.45, S * 0.75)], fill=(41, 20, 92, 255))


def ic_trophy(img, S):
    d = ImageDraw.Draw(img)
    d.arc([S * 0.14, S * 0.24, S * 0.38, S * 0.56], 90, 270, fill=(255, 204, 72, 255), width=max(5, S // 16))
    d.arc([S * 0.62, S * 0.24, S * 0.86, S * 0.56], 270, 90, fill=(255, 204, 72, 255), width=max(5, S // 16))
    d.polygon([(S * 0.26, S * 0.18), (S * 0.74, S * 0.18), (S * 0.66, S * 0.58), (S * 0.34, S * 0.58)], fill=(255, 220, 108, 255), outline=(255, 248, 210, 255))
    d.rectangle([S * 0.44, S * 0.58, S * 0.56, S * 0.74], fill=(224, 158, 36, 255))
    draw_beveled_tile(img, (int(S * 0.28), int(S * 0.72), int(S * 0.72), int(S * 0.86)), int(S * 0.04), (138, 84, 232, 255), (72, 34, 148, 255), (255, 211, 106, 255), 0)


def ic_gear(img, S):
    d = ImageDraw.Draw(img)
    cx, cy = S / 2, S / 2
    for i in range(8):
        a = i * math.pi / 4
        tx, ty = cx + math.cos(a) * S * 0.34, cy + math.sin(a) * S * 0.34
        r = S * 0.095
        d.ellipse([tx - r, ty - r, tx + r, ty + r], fill=(248, 245, 255, 255))
    d.ellipse([S * 0.22, S * 0.22, S * 0.78, S * 0.78], fill=(248, 245, 255, 255))
    d.ellipse([S * 0.37, S * 0.37, S * 0.63, S * 0.63], fill=(41, 20, 92, 255))


def ic_calendar(img, S):
    draw_beveled_tile(img, (int(S * 0.16), int(S * 0.22), int(S * 0.84), int(S * 0.84)), int(S * 0.10), (248, 245, 255, 255), (210, 200, 245, 255), (255, 211, 106, 255), int(S * 0.02))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([S * 0.16, S * 0.22, S * 0.84, S * 0.42], radius=int(S * 0.08), fill=(112, 72, 217, 255))
    for rx in (0.34, 0.66):
        d.rounded_rectangle([S * (rx - 0.04), S * 0.12, S * (rx + 0.04), S * 0.28], radius=S * 0.03, fill=(255, 211, 106, 255))
    draw_sparkle(d, S * 0.50, S * 0.62, S * 0.14, (66, 217, 146, 255))


def ic_map(img, S):
    d = ImageDraw.Draw(img)
    d.polygon([(S * 0.12, S * 0.24), (S * 0.38, S * 0.16), (S * 0.38, S * 0.78), (S * 0.12, S * 0.84)], fill=(168, 235, 195, 255))
    d.polygon([(S * 0.38, S * 0.16), (S * 0.64, S * 0.24), (S * 0.64, S * 0.84), (S * 0.38, S * 0.78)], fill=(66, 217, 146, 255))
    d.polygon([(S * 0.64, S * 0.24), (S * 0.88, S * 0.16), (S * 0.88, S * 0.78), (S * 0.64, S * 0.84)], fill=(120, 205, 245, 255))
    d.ellipse([S * 0.42, S * 0.32, S * 0.58, S * 0.48], fill=(255, 211, 106, 255), outline=(41, 20, 92, 255), width=S // 40)


def ic_shop(img, S):
    d = ImageDraw.Draw(img)
    d.arc([S * 0.32, S * 0.14, S * 0.68, S * 0.46], 180, 360, fill=(255, 211, 106, 255), width=max(5, S // 16))
    draw_beveled_tile(img, (int(S * 0.18), int(S * 0.32), int(S * 0.82), int(S * 0.84)), int(S * 0.08), (255, 130, 178, 255), (186, 54, 128, 255), (255, 224, 140, 255), int(S * 0.02))
    d = ImageDraw.Draw(img)
    draw_sparkle(d, S * 0.50, S * 0.58, S * 0.12, (255, 245, 190, 255))


def ic_themes(img, S):
    d = ImageDraw.Draw(img)
    d.ellipse([S * 0.14, S * 0.16, S * 0.86, S * 0.84], fill=(138, 92, 242, 255), outline=(255, 211, 106, 255), width=S // 28)
    for cx, cy, col in [(0.34, 0.38, (255, 211, 106, 255)), (0.58, 0.34, (66, 217, 146, 255)), (0.68, 0.56, (100, 200, 255, 255)), (0.42, 0.64, (255, 120, 175, 255))]:
        r = S * 0.085
        d.ellipse([S * cx - r, S * cy - r, S * cx + r, S * cy + r], fill=col)


def make_avatar(idx: int, size=192) -> Image.Image:
    S = size * 2
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    palettes = [
        ((112, 72, 217, 255), (41, 20, 92, 255), (255, 211, 106, 255), "W"),
        ((38, 178, 124, 255), (14, 82, 58, 255), (255, 228, 140, 255), "F"),
        ((70, 93, 232, 255), (26, 36, 118, 255), (168, 235, 255, 255), "D"),
        ((232, 134, 48, 255), (132, 46, 16, 255), (255, 234, 150, 255), "P"),
        ((186, 62, 158, 255), (84, 18, 76, 255), (255, 211, 238, 255), "E"),
        ((32, 168, 196, 255), (12, 68, 96, 255), (210, 250, 255, 255), "C"),
        ((216, 68, 86, 255), (104, 18, 36, 255), (255, 220, 140, 255), "R"),
        ((120, 148, 255, 255), (38, 48, 132, 255), (248, 245, 255, 255), "S"),
    ]
    top, bot, rim, glyph = palettes[idx % len(palettes)]
    bg = vertical_gradient(S, S, top, bot)
    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).ellipse([12, 12, S - 12, S - 12], fill=255)
    img.paste(bg, (0, 0), mask)
    d = ImageDraw.Draw(img)
    d.ellipse([12, 12, S - 12, S - 12], outline=rim, width=S // 20)
    # Stylized geometric fantasy emblem + monogram
    cx, cy = S / 2, S / 2
    pts = []
    for i in range(6):
        a = -math.pi / 2 + i * math.pi / 3
        pts.append((cx + math.cos(a) * S * 0.30, cy + math.sin(a) * S * 0.30))
    d.polygon(pts, fill=(255, 255, 255, 36), outline=rim)
    f = load_bold_font(int(S * 0.36))
    d.text((cx, cy + S * 0.02), glyph, font=f, fill=(0, 0, 0, 90), anchor="mm")
    d.text((cx, cy), glyph, font=f, fill=(255, 250, 235, 255), anchor="mm")
    draw_sparkle(d, S * 0.72, S * 0.26, S * 0.06, rim)
    return img.resize((size, size), Image.Resampling.LANCZOS)


def make_badge(idx: int, size=160) -> Image.Image:
    S = size * 2
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    cols = [
        ((66, 217, 146, 255), (24, 132, 82, 255)),
        ((255, 211, 106, 255), (196, 126, 20, 255)),
        ((168, 154, 255, 255), (86, 54, 186, 255)),
        ((96, 178, 255, 255), (36, 78, 192, 255)),
        ((255, 118, 168, 255), (168, 36, 98, 255)),
    ]
    tc, bc = cols[idx % len(cols)]
    # Shield polygon
    shield = [(0.50, 0.08), (0.86, 0.22), (0.80, 0.64), (0.50, 0.92), (0.20, 0.64), (0.14, 0.22)]
    d = ImageDraw.Draw(img)
    d.polygon([(S * x, S * y + S * 0.03) for x, y in shield], fill=(15, 8, 36, 150))
    d.polygon([(S * x, S * y) for x, y in shield], fill=tc, outline=(255, 240, 175, 255))
    inner = [(0.50, 0.16), (0.78, 0.27), (0.73, 0.61), (0.50, 0.83), (0.27, 0.61), (0.22, 0.27)]
    d.polygon([(S * x, S * y) for x, y in inner], fill=bc)
    draw_sparkle(d, S * 0.50, S * 0.48, S * 0.18, (255, 240, 170, 255))
    return img.resize((size, size), Image.Resampling.LANCZOS)


def generate_all_drawables():
    print("Generating custom 3D game icons, avatars, and badges...")
    render_icon("ic_coin_3d", ic_coin)
    render_icon("ic_star_gold_3d", lambda im, s: ic_star(im, s, True))
    render_icon("ic_star_empty_3d", lambda im, s: ic_star(im, s, False))
    render_icon("ic_crown_3d", ic_crown)
    render_icon("ic_chest_closed_3d", lambda im, s: ic_chest(im, s, False))
    render_icon("ic_chest_open_3d", lambda im, s: ic_chest(im, s, True))
    render_icon("ic_hint_bulb_3d", ic_hint_bulb)
    render_icon("ic_magic_wand_3d", ic_wand)
    render_icon("ic_target_3d", ic_target)
    render_icon("ic_crystal_burst_3d", ic_crystal_burst)
    render_icon("ic_shuffle_3d", ic_shuffle)
    render_icon("ic_lock_3d", ic_lock)
    render_icon("ic_trophy_3d", ic_trophy)
    render_icon("ic_gear_3d", ic_gear)
    render_icon("ic_calendar_3d", ic_calendar)
    render_icon("ic_map_3d", ic_map)
    render_icon("ic_shop_3d", ic_shop)
    render_icon("ic_themes_3d", ic_themes)

    for i in range(8):
        make_avatar(i).save(os.path.join(DRAWABLE, f"avatar_{i + 1}.png"))
    for i in range(10):
        make_badge(i).save(os.path.join(DRAWABLE, f"badge_{i + 1}.png"))
    print("Drawable assets complete.")


if __name__ == "__main__":
    generate_all_audio()
    generate_icons_and_store_assets()
    generate_all_drawables()
