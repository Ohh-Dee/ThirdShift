"""Draw the pictures for the arctic and the pine wood: spruce boughs, ice, falling snow and rain.

Run: python3 Tools/Textures/make_nature.py        Output: SourceArt/Generated/Textures/T_TS_<Name>.png
"""
import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "SourceArt", "Generated", "Textures")


def write(name, image):
    image.save(os.path.join(OUT, "T_TS_%s.png" % name))


def spruce(name, snow):
    """One bough, seen from above. It starts at the bottom (the trunk) and ends at the top. Outside the needles it is see-through."""
    rng = random.Random(7)
    big = 4096                                                            # Drawn twice too large: that gives smooth edges.
    wood, cold = (58, 42, 30), (222, 230, 240)
    color = Image.new("RGB", (big, big), (34, 52, 34) if not snow else (110, 124, 122))      # Around the needles too, or they get black edges from afar.
    alpha = Image.new("L", (big, big), 0)
    draw, cut = ImageDraw.Draw(color), ImageDraw.Draw(alpha)
    clumps = []

    def line(a, b, paint, width):
        draw.line([a, b], fill=paint, width=width)
        cut.line([a, b], fill=255, width=width)

    def twig(x, y, way, length, thick, depth):
        """A twig with needles on both sides, and smaller twigs when depth allows."""
        steps = max(3, int(length / 11))
        for i in range(steps):
            share = i / steps
            px, py = x + math.sin(way) * length * share, y - math.cos(way) * length * share
            for side in (-1, 1):
                for _ in range(2):
                    lean = way + side * rng.uniform(0.45, 1.05)
                    reach = rng.uniform(40, 66) * (1.0 - 0.45 * share)
                    light = rng.uniform(0.55, 1.25) * (0.8 + 0.35 * share)            # Young needles at the tip are lighter.
                    paint = tuple(int(c * light) for c in (46, 74, 44))
                    if snow and rng.random() < 0.30:
                        paint = tuple(int(c * rng.uniform(0.75, 1)) for c in cold)
                    line((px, py), (px + math.sin(lean) * reach, py - math.cos(lean) * reach), paint, rng.choice((5, 6, 7)))
            if depth and i % 9 == 5 and share < 0.85:
                for side in (-1, 1):
                    twig(px, py, way + side * rng.uniform(0.6, 0.85), length * 0.40 * (1.15 - share), thick * 0.6, depth - 1)
            if snow and rng.random() < 0.15:
                clumps.append((px, py, rng.uniform(13, 30) * (1.1 - share * 0.5)))
        line((x, y), (x + math.sin(way) * length * 0.97, y - math.cos(way) * length * 0.97), wood, max(4, int(thick)))
    stem = big * 0.96
    for i in range(10):
        share = i / 10
        y = big - stem * (0.04 + share * 0.93)
        for side in (-1, 1):
            # Short at the trunk, longest at a third, and short again at the tip.
            length = big * 0.56 * min(1, 0.35 + share * 2.2) * (1.02 - share) ** 0.8 * rng.uniform(0.85, 1.05)
            twig(big / 2, y + rng.uniform(-30, 30), side * rng.uniform(0.85, 1.1) * (1 - 0.35 * share), length, 13, 1)
    twig(big / 2, big - stem * 0.86, 0, stem * 0.14, 12, 0)
    line((big / 2, big), (big / 2, big - stem * 0.97), wood, 26)
    for x, y, r in clumps:                                               # Snow lies in soft heaps along the twigs.
        for _ in range(5):
            a, b = x + rng.gauss(0, r * 0.7), y + rng.gauss(0, r * 0.7)
            s = r * rng.uniform(0.35, 0.8)
            tone = rng.uniform(0.86, 1)
            for target, paint in ((draw, tuple(int(c * tone) for c in cold)), (cut, 255)):
                target.ellipse((a - s, b - s, a + s, b + s), fill=paint)
    color, alpha = color.resize((2048, 2048), Image.LANCZOS), alpha.resize((2048, 2048), Image.LANCZOS)
    color.putalpha(alpha)
    write(name, color)
    print(name, "covers %.0f%%" % (np.asarray(alpha).mean() / 2.55))


def clouds(size, detail, seed, power=1.8):
    """Soft noise that repeats without a seam, 0 to 1."""
    rng = np.random.default_rng(seed)
    f = np.hypot(*np.meshgrid(np.fft.fftfreq(size, 1 / size), np.fft.fftfreq(size, 1 / size)))
    waves = np.fft.fft2(rng.normal(size=(size, size))) / np.maximum(f, detail) ** power
    out = np.fft.ifft2(waves).real
    return (out - out.min()) / (out.max() - out.min())


def ice():
    """Black lake ice. 10.3: Oscar found the old one cartoony (bright white crack lines). Real ice on a deep lake is dark and
    glossy; the cracks are thin and only a little lighter, some run deeper (a soft grey band beside the line), trapped bubbles
    hang in it, and wind has blown frost and snow dust over it in streaks."""
    size = 1024
    rng = np.random.default_rng(3)
    yy, xx = np.mgrid[0:size, 0:size].astype(float)
    bend = 30
    xx, yy = xx + (clouds(size, 4, 1) - 0.5) * bend * 2, yy + (clouds(size, 4, 2) - 0.5) * bend * 2
    crack, depth_band = np.zeros((size, size)), np.zeros((size, size))
    for count, width, strength in ((7, 1.1, 0.55), (26, 0.7, 0.28)):
        points = rng.uniform(0, size, (count, 2))
        near = np.full((2, size, size), 1e9)
        for px, py in points:
            dx, dy = np.abs(xx - px) % size, np.abs(yy - py) % size
            d = np.hypot(np.minimum(dx, size - dx), np.minimum(dy, size - dy))
            near[1] = np.where(d < near[0], near[0], np.minimum(near[1], d))
            near[0] = np.minimum(near[0], d)
        edge = near[1] - near[0]
        crack = np.maximum(crack, strength * np.exp(-(edge / width) ** 2))
        depth_band = np.maximum(depth_band, strength * 0.35 * np.exp(-edge / 9))
    fade = clouds(size, 6, 9)                                  # Cracks come and go along their length.
    crack *= np.clip(fade * 1.6 - 0.2, 0, 1)
    depth_band *= np.clip(fade * 1.6 - 0.2, 0, 1)
    deep, milk = clouds(size, 3, 5), clouds(size, 8, 6)
    bubbles = np.zeros((size, size))
    for _ in range(260):
        x, y, r = rng.integers(0, size), rng.integers(0, size), rng.uniform(0.8, 3)
        a, b = np.mgrid[-5:6, -5:6]
        bubbles[(y + a) % size, (x + b) % size] = np.maximum(bubbles[(y + a) % size, (x + b) % size], np.clip(r - np.hypot(a, b), 0, 1) * 0.25)
    # Frost streaks: stretched noise along one wind direction.
    # Squash the noise to a few rows, then stretch it back: long soft streaks along X.
    wind = np.array(Image.fromarray((clouds(size, 32, 12) * 255).astype(np.uint8)).resize((size // 16, size), Image.BILINEAR).resize((size, size), Image.BICUBIC)) / 255.0
    frost = np.clip((wind - 0.52) * 2.5, 0, 1) * np.clip(milk * 1.6 - 0.4, 0, 1)
    water = np.stack([0.025 + 0.03 * deep, 0.055 + 0.05 * deep, 0.075 + 0.06 * deep], -1)
    light = np.clip(crack * 0.55 + depth_band * 0.35 + bubbles * deep, 0, 1)[..., None]
    color = water + light * np.array([0.30, 0.36, 0.40])
    frost = frost[..., None] * 0.75
    color = color * (1 - frost) + np.array([0.62, 0.66, 0.70]) * frost
    write("Ice", Image.fromarray((np.clip(color, 0, 1) * 255).astype(np.uint8)))


def flakes():
    """White dots on black. The material moves this picture down, in several layers."""
    size = 1024
    rng = random.Random(4)
    picture = Image.new("L", (size * 2, size * 2), 0)
    draw = ImageDraw.Draw(picture)
    for _ in range(520):
        x, y, r = rng.uniform(0, size * 2), rng.uniform(0, size * 2), rng.choice((3, 3, 4, 5, 6, 8))
        for a in (-2 * size, 0, 2 * size):
            for b in (-2 * size, 0, 2 * size):
                draw.ellipse((x + a - r, y + b - r * 1.15, x + a + r, y + b + r * 1.15), fill=rng.randint(110, 255))
    write("Flakes", picture.filter(ImageFilter.GaussianBlur(1.6)).resize((size, size), Image.LANCZOS))


def rain():
    """10.1: rain streaks. Oscar found the old ones low poly (even grey lines). Real rain seen at night: very thin streaks of
    many lengths, most faint, a few bright where a drop catches the light, soft at both ends."""
    size = 1024
    rng = np.random.default_rng(8)
    picture = np.zeros((size, size))
    for _ in range(1400):
        x, y = rng.integers(0, size), rng.integers(0, size)
        length = int(rng.choice((rng.integers(25, 80), rng.integers(80, 200)), p=(0.7, 0.3)))
        light = rng.uniform(0.12, 0.45) if rng.random() < 0.85 else rng.uniform(0.6, 1.0)
        rows = np.arange(y, y + length) % size
        glow = np.sin(np.linspace(0, math.pi, length)) ** 1.5 * light
        picture[rows, x] = np.maximum(picture[rows, x], glow)
    # Half a pixel of blur sideways: thin, but not a hard pixel line.
    picture = np.array(Image.fromarray((picture * 255).astype(np.uint8)).filter(ImageFilter.BoxBlur(0.6))) / 255.0
    write("Rain", Image.fromarray((np.clip(picture * 1.4, 0, 1) * 255).astype(np.uint8)))


spruce("Spruce", False)
spruce("SpruceSnow", True)
ice()
flakes()
rain()
print("NATURE OK")
