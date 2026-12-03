#!/usr/bin/env python3
"""Generate the app's bitmap assets (icons, splash, 9-patches, fades). Re-run after a palette change."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent / "roku"
IMG = ROOT / "images"
IMG.mkdir(parents=True, exist_ok=True)
BG = (10, 13, 18)
PANEL = (21, 27, 37)
TEXT = (233, 238, 245)
MUTED = (134, 146, 163)
PALETTES = {"tron": (35, 200, 255), "mclaren": (255, 135, 0), "ferrari": (255, 50, 69), "lambo": (104, 220, 69)}
BOLD = str(ROOT / "fonts/JetBrainsMono-Bold.ttf")
REG = str(ROOT / "fonts/JetBrainsMono-Regular.ttf")


def ninepatch(name, fill, outline=None, width=0, radius=4, size=32):
    """Roku 9-patch: 1px border with black marks on the stretchable middle."""
    s = size
    im = Image.new("RGBA", (s + 2, s + 2), (0, 0, 0, 0))
    body = Image.new("RGBA", (s * 4, s * 4), (0, 0, 0, 0))
    d = ImageDraw.Draw(body)
    d.rounded_rectangle([0, 0, s * 4 - 1, s * 4 - 1], radius=radius * 4, fill=fill,
                        outline=outline, width=width * 4)
    im.paste(body.resize((s, s), Image.Resampling.LANCZOS), (1, 1))
    d = ImageDraw.Draw(im)
    m0, m1 = 1 + s // 2 - 2, 1 + s // 2 + 1
    d.line([(m0, 0), (m1, 0)], fill=(0, 0, 0, 255))
    d.line([(0, m0), (0, m1)], fill=(0, 0, 0, 255))
    d.line([(m0, s + 1), (m1, s + 1)], fill=(0, 0, 0, 255))      # content area markers
    d.line([(s + 1, m0), (s + 1, m1)], fill=(0, 0, 0, 255))
    im.save(IMG / f"{name}.9.png")


def circle(name, d_px, fill=None, ring=0):
    big = Image.new("RGBA", (d_px * 4, d_px * 4), (0, 0, 0, 0))
    dr = ImageDraw.Draw(big)
    if ring:
        dr.ellipse([0, 0, d_px * 4 - 1, d_px * 4 - 1], outline=(255, 255, 255, 255), width=ring * 4)
    else:
        dr.ellipse([0, 0, d_px * 4 - 1, d_px * 4 - 1], fill=fill or (255, 255, 255, 255))
    big.resize((d_px, d_px), Image.Resampling.LANCZOS).save(IMG / f"{name}.png")


def fades():
    # left fade for details/show screens: solid on the left, see-through on the right
    w, h = 1920, 1080
    im = Image.new("RGBA", (w, h))
    px = im.load()
    for x in range(w):
        t = min(1.0, max(0.0, (x - 500) / 1300))
        a = int(255 * (0.96 - 0.6 * t))
        for y in range(h):
            yb = max(0.0, (y - 700) / 380)          # and darker toward the bottom
            px[x, y] = BG + (min(255, int(a + (255 - a) * yb)),)
    im.save(IMG / "fade-left.png")
    # home hero: fade to background at the bottom and left
    im = Image.new("RGBA", (w, h))
    px = im.load()
    for y in range(h):
        ty = min(1.0, max(0.0, (y - 200) / 260))
        for x in range(w):
            tx = min(1.0, max(0.0, (x - 300) / 1100))
            a = max(int(255 * ty), int(255 * (0.9 - 0.55 * tx)))
            px[x, y] = BG + (a,)
    im.save(IMG / "fade-hero.png")


def wordmark(draw, xy, size, accent):
    f = ImageFont.truetype(BOLD, size)
    draw.text(xy, "drive-in", font=f, fill=accent, anchor="mm")


def icons():
    acc = PALETTES["tron"]
    for name, (w, h) in {"icon_fhd": (540, 405), "icon_hd": (290, 218), "icon_sd": (246, 140)}.items():
        im = Image.new("RGB", (w, h), BG)
        d = ImageDraw.Draw(im)
        b = max(3, w // 90)
        d.rectangle([b, b, w - 1 - b, h - 1 - b], outline=acc, width=b)
        wordmark(d, (w // 2, h // 2 - h // 14), w // 8, acc)
        d.text((w // 2, h // 2 + h // 7), "movies · tv", font=ImageFont.truetype(REG, w // 22), fill=MUTED, anchor="mm")
        im.save(IMG / f"{name}.png")
    for name, (w, h) in {"splash_fhd": (1920, 1080), "splash_hd": (1280, 720)}.items():
        im = Image.new("RGB", (w, h), BG)
        d = ImageDraw.Draw(im)
        wordmark(d, (w // 2, h // 2), w // 14, acc)
        im.save(IMG / f"{name}.png")


ninepatch("fill", (255, 255, 255, 255))                       # solid, blend-colourable
ninepatch("panel", PANEL + (255,))
ninepatch("ring", (0, 0, 0, 0), (255, 255, 255, 255), width=4, radius=4)
for pid, c in PALETTES.items():
    ninepatch(f"focus-{pid}", c + (255,))
circle("dot", 72)
circle("ring-circle", 96, ring=4)
fades()
icons()
print("images:", sorted(p.name for p in IMG.iterdir()))
