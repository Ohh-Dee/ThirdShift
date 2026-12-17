"""Draw the embroidered patches, the badge and the name plate of the guard. Change NAME to rename him.

It also wipes the printed logo off a zombie's T-shirt. So run it after make_people.py, which copies the original picture.
Run: python3 Tools/Textures/make_patches.py     Then: Tools/unreal_py.sh Tools/Unreal/import_people.py
"""
import math
import os

import numpy as np
import random

from PIL import Image, ImageDraw, ImageFont

NAME = "JIMBO"
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "SourceArt", "Generated", "People")
FONT = next(p for p in ("/usr/share/fonts/TTF/DejaVuSans-Bold.ttf", "/usr/share/fonts/liberation/LiberationSans-Bold.ttf", "/usr/share/fonts/noto/NotoSans-Bold.ttf") if os.path.exists(p))
S = 4   # Draw large, shrink later: smooth edges.


def text(draw, box, words, color):
    """As large as fits in the box, in the middle."""
    size = 400
    while True:
        font = ImageFont.truetype(FONT, size)
        l, t, r, b = draw.textbbox((0, 0), words, font=font)
        if r - l <= box[2] - box[0] and b - t <= box[3] - box[1]:
            break
        size -= 4
    draw.text(((box[0] + box[2] - r - l) / 2, (box[1] + box[3] - b - t) / 2), words, font=font, fill=color)


def stitched(image, strength=26):
    """Fine slanted threads."""
    pixels, rng = image.load(), random.Random(1)
    for y in range(image.height):
        for x in range(image.width):
            r, g, b, a = pixels[x, y]
            n = strength if (x + y) % 5 < 2 else 0
            n += rng.randrange(10)
            pixels[x, y] = (max(r - n, 0), max(g - n, 0), max(b - n, 0), a)
    return image


def save(image, name, threads=True):
    image = image.resize((image.width // S, image.height // S), Image.LANCZOS)
    (stitched(image) if threads else image).save(os.path.join(OUT, "T_P_Patch_%s.png" % name))


def sheet(w, h, color=(0, 0, 0, 0)):
    image = Image.new("RGBA", (w * S, h * S), color)
    return image, ImageDraw.Draw(image)


# The word on the back and on the cap: only the letters, the cloth shows around them.
for name, w, h in (("Back", 1024, 256), ("Cap", 512, 192)):
    image, draw = sheet(w, h, (205, 208, 205, 0))
    text(draw, (20 * S, 30 * S, (w - 20) * S, (h - 30) * S), "SECURITY", (205, 208, 205, 255))
    save(image, name)

image, draw = sheet(512, 160, (168, 132, 58, 255))
draw.rectangle((10 * S, 10 * S, 502 * S, 150 * S), outline=(92, 68, 24, 255), width=5 * S)
text(draw, (50 * S, 36 * S, 462 * S, 124 * S), NAME, (24, 20, 14, 255))
save(image, "Name", False)


def shield(draw, w, h, m, color):
    """A shield shape, m from the edge."""
    draw.polygon([(x * S, y * S) for x, y in ((m, m + h * .10), (w * .25, m + h * .06), (w / 2, m), (w * .75, m + h * .06), (w - m, m + h * .10), (w - m, h * .55),
                                               (w * .78, h * .82 - m * .5), (w / 2, h - m), (w * .22, h * .82 - m * .5), (m, h * .55))], fill=color)


for name, outer, inner, ink in (("Badge", (186, 148, 66, 255), (140, 106, 40, 255), (236, 208, 130, 255)), ("Sleeve", (190, 160, 84, 255), (18, 26, 48, 255), (205, 180, 110, 255))):
    w, h = 384, 448
    image, draw = sheet(w, h, outer[:3] + (0,))
    shield(draw, w, h, 6, outer)
    shield(draw, w, h, 24, inner)
    text(draw, (64 * S, 74 * S, 320 * S, 116 * S), "SECURITY", ink)
    star = []
    for i in range(10):
        r = (74 if i % 2 == 0 else 31) * S
        star.append((w * S / 2 + r * math.sin(i * math.pi / 5), 222 * S - r * math.cos(i * math.pi / 5)))
    draw.polygon(star, fill=ink)
    text(draw, (110 * S, 316 * S, 274 * S, 350 * S), "THIRD SHIFT", ink)
    save(image, name, name == "Sleeve")
shirt = os.path.join(OUT, "T_P_male_casualsuit06_diffuse.png")
image = Image.open(shirt).convert("RGB")
w, h = image.size
draw = ImageDraw.Draw(image)
draw.rectangle((0, 0, w, int(h * 0.42)), fill=(112, 112, 98))      # The folds are in the normal map anyway.
draw.rectangle((int(w * 0.80), int(h * 0.94), w, h), fill=(112, 112, 98))
image.save(shirt)


def hair_strands():
    """T_P_HairStrands: single hairs on a see-through sheet, for the hair cards on Jimbo's head. The roots are at the bottom
    of the picture (that is where the card starts on his scalp), the thin tips at the top. Colors from his MakeHuman hair."""
    rng = np.random.default_rng(12)
    size = 1024
    big = Image.new("RGBA", (size * 2, size * 2), (60, 46, 37, 0))
    draw = ImageDraw.Draw(big)
    # Four strips side by side, one per card type. Each is a clump: thick in the middle, a few stray hairs at its sides,
    # so the card never shows its straight edges.
    for _ in range(1500):
        column = rng.integers(0, 4)
        x = (column + 0.5) * size / 2 + rng.normal(0, size / 2 * 0.17)
        length = rng.uniform(0.45, 1.0) * size * 2
        bend = rng.normal(0, 30)
        shade = rng.uniform(0.6, 1.35)
        color = tuple(int(min(255, c * shade)) for c in (78, 61, 50))
        points = [(x + bend * (k / 24) ** 2 + rng.normal(0, 1.2), size * 2 - k / 24 * length) for k in range(25)]
        for k in range(24):
            s = k / 24
            width = max(2, int(round(5 * (1 - s) ** 0.5)))
            alpha = int(255 * min(1.0, (1 - s) * 3))
            draw.line(points[k] + points[k + 1], fill=color + (alpha,), width=width)
    image = big.resize((size, size), Image.LANCZOS)
    # Unreal fills the see-through parts with the color next to them: no dark or light fringes around the hairs.
    pixels = np.asarray(image).astype(float)
    pixels[..., :3] = np.where(pixels[..., 3:] > 0, pixels[..., :3], (66, 51, 42))
    Image.fromarray(pixels.astype(np.uint8)).save(os.path.join(OUT, "T_P_HairStrands.png"))


hair_strands()
print("PATCHES OK")
