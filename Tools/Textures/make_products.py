"""Draw the packaging in the vending machines, the art on the machines, and what the old monitors show. All brands are invented.

Run: python3 Tools/Textures/make_products.py        Output: SourceArt/Generated/Textures/T_TS_<Name>.png
Products: 4 x 4 pictures. Rows from the top: cans (wrapped around), bottle labels, chip bags, bars.
"""
import glob
import math
import os
import random

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "SourceArt", "Generated", "Textures")
NOTO = "/usr/share/fonts/noto/NotoSans-"


def font(size, style="Black"):
    for path in (NOTO + style + ".ttf", NOTO + "Bold.ttf", "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf"):
        if os.path.exists(path):
            return ImageFont.truetype(path, int(size))
    return ImageFont.load_default(size)


def words(image, text, center, width, height, color, style="BlackItalic", edge=None, slant=0):
    """Letters that fill a box, with an outline."""
    size = 400
    wide = max(3200, int(ImageDraw.Draw(Image.new("L", (1, 1))).textlength(text, font=font(size, style))) + 200)  # Long lines must not be cut off.
    layer = Image.new("L", (wide, 800), 0)
    draw = ImageDraw.Draw(layer)
    draw.text((wide // 2, 400), text, font=font(size, style), fill=255, anchor="mm")
    layer = layer.crop(layer.getbbox())
    share = min(width / layer.width, height / layer.height)
    layer = layer.resize((max(1, int(layer.width * share)), max(1, int(layer.height * share))), Image.LANCZOS)
    pad = 24
    big = Image.new("L", (layer.width + pad * 2, layer.height + pad * 2), 0)
    big.paste(layer, (pad, pad))
    if slant:
        big = big.rotate(slant, Image.BICUBIC, expand=True)
    spot = (int(center[0] - big.width / 2), int(center[1] - big.height / 2))
    if edge:
        image.paste(Image.new("RGB", big.size, edge), spot, big.filter(ImageFilter.MaxFilter(13)).filter(ImageFilter.GaussianBlur(1)))
    image.paste(Image.new("RGB", big.size, color), spot, big)


def fade(size, top, bottom):
    share = np.linspace(0, 1, size[1])[:, None, None]
    row = np.array(top)[None, None] * (1 - share) + np.array(bottom)[None, None] * share
    return Image.fromarray(np.repeat(row, size[0], 1).astype(np.uint8))


def bars(draw, x, y, w, h, rng):
    """A bar code."""
    draw.rectangle((x, y, x + w, y + h), fill=(240, 240, 235))
    at = x + 5
    while at < x + w - 6:
        wide = rng.choice((1, 2, 3))
        draw.rectangle((at, y + 4, at + wide, y + h - 10), fill=(15, 15, 15))
        at += wide + rng.choice((2, 3))


def small_print(draw, x, y, w, rows, color, rng):
    for i in range(rows):
        at = x
        while at < x + w:
            part = rng.randint(5, 22)
            draw.rectangle((at, y + i * 8, min(at + part, x + w), y + i * 8 + 3), fill=color)
            at += part + 4


def drops(image, rng, amount, color):
    draw = ImageDraw.Draw(image)
    for _ in range(amount):
        x, y, r = rng.uniform(0, image.width), rng.uniform(0, image.height), rng.uniform(2, 9)
        draw.ellipse((x - r, y - r, x + r, y + r), outline=color, width=2)


def wave(image, color, middle, tall, thick, turns, start=0.0):
    """A band that meets itself on the other side of the can."""
    draw = ImageDraw.Draw(image)
    w = image.width
    top = [(x, middle + math.sin(x / w * 2 * math.pi * turns + start) * tall) for x in range(0, w + 8, 8)]
    draw.polygon(top + [(x, y + thick) for x, y in reversed(top)], fill=color)


def can(name, second, top, bottom, band, ink, rng):
    image = fade((512, 512), top, bottom)
    wave(image, band, 300, 46, 90, 1, 0.4)
    wave(image, tuple(min(255, c + 60) for c in band), 290, 46, 12, 1, 0.4)
    drops(image, rng, 46, tuple(min(255, c + 70) for c in bottom))
    for x in (128, 384):
        words(image, name, (x, 190), 220, 120, ink, edge=(10, 10, 14), slant=8)
        words(image, second, (x, 336), 170, 44, (250, 250, 245), "Bold", edge=(10, 10, 14), slant=8)
    draw = ImageDraw.Draw(image)
    small_print(draw, 232, 400, 50, 9, (225, 225, 220), rng)
    bars(draw, 478, 390, 30, 80, rng)
    metal = (176, 178, 182)
    draw.rectangle((0, 0, 512, 22), fill=metal)
    draw.rectangle((0, 494, 512, 512), fill=metal)
    return image


def label(name, second, top, bottom, ink, rng):
    image = fade((512, 512), top, bottom)
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 26, 512, 40), fill=ink)
    draw.rectangle((0, 470, 512, 484), fill=ink)
    for x in (128, 384):
        draw.ellipse((x - 104, 118, x + 104, 326), fill=tuple(int(c * 0.55) for c in top))
        words(image, name, (x, 222), 226, 110, ink, "Black", edge=(12, 14, 20))
        words(image, second, (x, 386), 180, 42, ink, "Bold")
    small_print(draw, 234, 90, 44, 36, ink, rng)
    return image


def bag(name, second, color, glow, ink, rng):
    """The front of a bag of chips, with a picture of them."""
    image = fade((512, 512), [min(255, c + 38) for c in color], [int(c * 0.6) for c in color])
    draw = ImageDraw.Draw(image)
    for i in range(26):
        a = i * 2 * math.pi / 26
        draw.polygon([(256, 330), (256 + math.cos(a) * 520, 330 + math.sin(a) * 520), (256 + math.cos(a + 0.12) * 520, 330 + math.sin(a + 0.12) * 520)], fill=tuple(int(c * 0.35 + d * 0.65) for c, d in zip(glow, image.getpixel((8, 250)))))
    for _ in range(17):                                                       # Chips
        x, y, r = rng.uniform(110, 400), rng.uniform(330, 440), rng.uniform(34, 54)
        chip = Image.new("L", (140, 140), 0)
        ImageDraw.Draw(chip).ellipse((70 - r, 70 - r * 0.62, 70 + r, 70 + r * 0.62), fill=255)
        chip = chip.rotate(rng.uniform(0, 180), Image.BICUBIC)
        shade = rng.uniform(0.75, 1.05)
        image.paste(Image.new("RGB", chip.size, (60, 34, 10)), (int(x - 66), int(y - 64)), chip)
        image.paste(Image.new("RGB", chip.size, tuple(int(c * shade) for c in (236, 176, 74))), (int(x - 70), int(y - 70)), chip)
    words(image, name, (256, 170), 440, 150, ink, edge=(20, 12, 10), slant=6)
    words(image, second, (256, 268), 300, 46, (255, 255, 250), "Bold", edge=(20, 12, 10))
    for y in (0, 484):                                                        # The pressed edges.
        draw.rectangle((0, y, 512, y + 28), fill=tuple(int(c * 0.8) for c in color))
        for x in range(0, 512, 9):
            draw.line((x, y, x, y + 28), fill=tuple(int(c * 0.6) for c in color), width=3)
    return image


def bar(name, color, second, ink, rng):
    image = Image.new("RGB", (512, 512), color)
    draw = ImageDraw.Draw(image)
    draw.polygon([(0, 330), (512, 180), (512, 330), (0, 480)], fill=second)
    words(image, name, (256, 256), 440, 170, ink, edge=(18, 10, 10), slant=10)
    small_print(draw, 30, 30, 150, 5, ink, rng)
    for x in (0, 482):
        for y in range(0, 512, 10):
            draw.line((x, y, x + 30, y), fill=tuple(int(c * 0.6) for c in color), width=4)
    return image


def products():
    rng = random.Random(5)
    rows = [
        [can("BOLTZ", "COLA", (150, 14, 18), (70, 4, 10), (235, 230, 220), (255, 250, 240), rng), can("MOONLIME", "LEMON LIME", (40, 150, 60), (8, 70, 40), (220, 230, 60), (250, 255, 190), rng),
         can("OWL", "ENERGY", (26, 26, 34), (8, 8, 12), (240, 150, 10), (255, 180, 30), rng), can("FIZZO", "ORANGE", (245, 130, 20), (200, 70, 8), (250, 220, 90), (255, 255, 240), rng)],
        [label("CLEAR", "SPRING WATER", (40, 110, 190), (90, 170, 225), (250, 252, 255), rng), label("PEAK", "ICED TEA", (150, 90, 30), (205, 150, 60), (255, 240, 200), rng),
         label("GRAPPA", "GRAPE SODA", (90, 30, 130), (50, 14, 80), (240, 215, 255), rng), label("APPLO", "APPLE JUICE", (70, 130, 30), (150, 180, 50), (255, 255, 225), rng)],
        [bag("CRONCH", "SEA SALT", (40, 90, 190), (170, 210, 255), (255, 235, 70), rng), bag("INFERNO", "HOT CHILI", (170, 20, 14), (255, 140, 30), (255, 225, 60), rng),
         bag("GOLDO", "CHEDDAR", (225, 130, 10), (255, 225, 100), (255, 250, 235), rng), bag("LOOPY", "SOUR CREAM", (40, 120, 60), (190, 240, 150), (255, 255, 240), rng)],
        [bar("NUTTY", (120, 60, 20), (235, 180, 60), (255, 245, 220), rng), bar("CHOKO", (70, 20, 60), (190, 60, 140), (255, 235, 245), rng),
         bar("WAFLA", (190, 30, 30), (250, 240, 225), (255, 220, 70), rng), bar("MINTY", (20, 110, 110), (170, 235, 215), (255, 255, 255), rng)],
    ]
    sheet = Image.new("RGB", (2048, 2048))
    for r, row in enumerate(rows):
        for c, picture in enumerate(row):
            sheet.paste(picture, (c * 512, r * 512))
    sheet.save(os.path.join(OUT, "T_TS_Products.png"))


def worn(image, rng, amount):
    """Scratches and stains. This machine has stood here since 1996."""
    draw = ImageDraw.Draw(image, "RGBA")
    for _ in range(amount):
        x, y, a, long = rng.uniform(0, image.width), rng.uniform(0, image.height), rng.uniform(0, 6.3), rng.uniform(10, 130)
        draw.line((x, y, x + math.cos(a) * long, y + math.sin(a) * long), fill=(225, 225, 220, rng.randint(20, 90)), width=1)
    return image


def vending_art():
    """Left half: the side of the drinks machine. Right half: the side of the snack machine. Top quarter: their lit signs."""
    rng = random.Random(9)
    art = Image.new("RGB", (2048, 2048))
    for k, (name, second, top, bottom, band) in enumerate((("BOLTZ", "ICE COLD", (190, 16, 20), (90, 4, 12), (245, 240, 230)), ("SNACKS", "OPEN ALL NIGHT", (30, 60, 130), (10, 18, 50), (250, 180, 40)))):
        sign = fade((1024, 512), [min(255, int(c * 1.25)) for c in top], top)
        wave(sign, band, 400, 30, 40, 1.5)
        words(sign, name, (512, 210), 800, 260, (255, 252, 240), edge=(25, 8, 8) if not k else (8, 12, 30))
        words(sign, second, (512, 420), 520, 60, band if k else (255, 240, 200), "Bold", edge=(25, 8, 8) if not k else (8, 12, 30))
        art.paste(sign, (k * 1024, 0))
        side = fade((1024, 1536), top, bottom)
        wave(side, band, 980, 120, 190, 0.8, 0.5)
        wave(side, tuple(int(c * 0.8) for c in band), 1200, 120, 36, 0.8, 0.5)
        big = Image.new("RGB", (1536, 1024), (0, 0, 0))
        mask = Image.new("RGB", (1536, 1024), (0, 0, 0))
        words(big, name, (768, 512), 1250, 560, (250, 246, 235))
        words(mask, name, (768, 512), 1250, 560, (255, 255, 255))
        big, mask = big.rotate(90, expand=True), mask.rotate(90, expand=True).convert("L")
        side.paste(Image.new("RGB", side.size, tuple(int(c * 0.3) for c in bottom)), (12, 12), mask)
        side.paste(big, (0, 0), mask)
        drops(side, rng, 120, tuple(min(255, c + 60) for c in top))
        art.paste(worn(side, rng, 260), (k * 1024, 512))
    art.save(os.path.join(OUT, "T_TS_VendingArt.png"))


def monitor():
    """Two screens of 1024 x 768 below each other: a security program and a spreadsheet, with scan lines."""
    rng = random.Random(2)
    sheet = Image.new("RGB", (1024, 1536))
    green, dark = (70, 235, 150), (4, 22, 16)
    for k in range(2):
        image = Image.new("RGB", (1024, 768), dark)
        draw = ImageDraw.Draw(image)
        mono = font(26, "Bold")
        if k == 0:
            draw.rectangle((24, 20, 1000, 62), fill=green)
            draw.text((36, 22), "NIGHTWATCH 3.1          SITE 14", font=mono, fill=dark)
            for i, line in enumerate(("02:57  DOOR 04 ........ OPEN", "02:57  DOOR 04 ........ OPEN", "02:58  DOOR 04 ........ OPEN", "02:58  MOTION: ARCHIVE", "02:58  STAFF ON SITE: 1", "02:58  PERSONS DETECTED: 2", "", "> _")):
                draw.text((36, 90 + i * 44), line, font=mono, fill=green if i != 5 else (255, 120, 90))
            draw.rectangle((640, 90, 990, 420), outline=green, width=3)
            for a, b, c, d in ((660, 110, 800, 230), (800, 110, 970, 230), (660, 230, 860, 400), (860, 230, 970, 400)):
                draw.rectangle((a, b, c, d), outline=green, width=2)
            draw.ellipse((742, 300, 758, 316), fill=(255, 90, 70))
            for i in range(44):
                tall = 20 + 90 * abs(math.sin(i * 0.5)) * rng.random()
                draw.rectangle((36 + i * 22, 730 - tall, 50 + i * 22, 730), fill=green)
        else:
            draw.rectangle((0, 0, 1024, 40), fill=(40, 120, 90))
            draw.text((20, 4), "PAYROLL - NIGHT STAFF (14 MISSING)", font=font(24, "Bold"), fill=(220, 255, 235))
            for y in range(60, 760, 34):
                draw.line((0, y, 1024, y), fill=(20, 80, 56))
                for x in (20, 260, 440, 620, 800):
                    if rng.random() < 0.85:
                        draw.text((x, y + 4), "".join(rng.choice("0123456789") for _ in range(rng.randint(3, 8))) if x > 20 else rng.choice(("GUARD", "CLEANER", "IT", "ARCHIVE")), font=font(18, "Bold"), fill=green)
        glow = image.filter(ImageFilter.GaussianBlur(7))
        image = ImageChops.add(image, glow)
        lines = np.asarray(image).astype(float)
        lines[::3] *= 0.55
        sheet.paste(Image.fromarray(lines.clip(0, 255).astype(np.uint8)), (0, k * 768))
    sheet.save(os.path.join(OUT, "T_TS_Monitor.png"))


def ammo_labels():
    """T_TS_AmmoLabels, 1024 square, four parts: a box of .45 rounds, a box of shotgun shells, a warning sticker, and the sign-out sheet."""
    rng = random.Random(45)
    sheet = Image.new("RGB", (1024, 1024), (230, 226, 214))
    # Top left: .45 box. White cardboard, a red band, small print.
    box = Image.new("RGB", (512, 512), (236, 232, 222))
    draw = ImageDraw.Draw(box)
    draw.rectangle((0, 150, 512, 300), fill=(176, 22, 26))
    words(box, "KESTREL", (256, 80), 420, 90, (176, 22, 26))
    words(box, ".45 AUTO", (256, 225), 440, 110, (250, 246, 236))
    words(box, "230 GR  FMJ", (256, 345), 440, 40, (40, 36, 34), "Bold")
    words(box, "50 CARTRIDGES", (256, 410), 300, 46, (40, 36, 34), "Black")
    small_print(draw, 40, 455, 430, 3, (90, 86, 80), rng)
    sheet.paste(worn(box, rng, 25), (0, 0))
    # Top right: shotgun shells. Green and black, like hunting boxes.
    box = Image.new("RGB", (512, 512), (28, 70, 42))
    draw = ImageDraw.Draw(box)
    draw.rectangle((0, 0, 512, 120), fill=(18, 20, 18))
    words(box, "FIELDLINE", (256, 60), 400, 80, (226, 196, 90))
    words(box, "12 GAUGE", (256, 210), 450, 120, (240, 236, 220))
    words(box, "00 BUCK  2 3/4\"", (256, 320), 440, 60, (226, 196, 90), "Bold")
    words(box, "25 SHELLS", (256, 400), 300, 50, (240, 236, 220), "Black")
    for i in range(5):
        x = 70 + i * 90
        draw.rounded_rectangle((x, 440, x + 40, 500), 8, fill=(170, 30, 30))
        draw.rectangle((x, 485, x + 40, 500), fill=(196, 160, 80))
    sheet.paste(worn(box, rng, 30), (512, 0))
    # Bottom left: the warning sticker.
    box = Image.new("RGB", (512, 512), (240, 196, 20))
    draw = ImageDraw.Draw(box)
    for i in range(-10, 20):
        draw.polygon([(i * 50, 0), (i * 50 + 25, 0), (i * 50 + 25 - 60, 60), (i * 50 - 60, 60)], fill=(20, 20, 20))
        draw.polygon([(i * 50, 452), (i * 50 + 25, 452), (i * 50 + 25 - 60, 512), (i * 50 - 60, 512)], fill=(20, 20, 20))
    words(box, "AMMUNITION", (256, 170), 440, 100, (20, 20, 20), "Black")
    words(box, "AUTHORIZED", (256, 280), 400, 70, (20, 20, 20), "Black")
    words(box, "STAFF ONLY", (256, 360), 420, 60, (20, 20, 20), "Black")
    sheet.paste(worn(box, rng, 35), (0, 512))
    # Bottom right: the sign-out sheet on a clipboard. The last line was never finished.
    box = Image.new("RGB", (512, 512), (238, 236, 228))
    draw = ImageDraw.Draw(box)
    words(box, "SIGN-OUT", (256, 40), 400, 44, (30, 30, 40), "Black")
    for i in range(12):
        y = 90 + i * 34
        draw.line((20, y, 492, y), fill=(150, 170, 200), width=2)
    for x in (130, 300, 420):
        draw.line((x, 70, x, 498), fill=(150, 170, 200), width=2)
    names = ["R. HOLT", "D. PIKE", "M. ORTEGA", "R. HOLT", "J. WEISS", "T. BANKS", "D. PIKE", "?"]
    for i, name in enumerate(names):
        y = 96 + i * 34
        ink = (40, 50, 120) if i < 7 else (150, 20, 20)
        draw.text((26 + rng.randint(-3, 3), y), "12/%02d" % (2 + i * 2), font=font(20, "Regular"), fill=ink)
        draw.text((140 + rng.randint(-3, 3), y), name, font=font(22, "Italic"), fill=ink)
        draw.text((310 + rng.randint(-3, 3), y), rng.choice(("1 BOX .45", "2 BOX .45", "SHELLS x10", "1 BOX .45")) if i < 7 else "HELP", font=font(20, "Italic"), fill=ink)
    sheet.paste(worn(box, rng, 15), (512, 512))
    sheet.save(os.path.join(OUT, "T_TS_AmmoLabels.png"))


def med_labels():
    """T_TS_MedLabels, 1024 square, four parts: the label around a painkiller bottle, the first aid sticker on the medkit lid,
    the side sticker of the medkit, and the printed foil of a blister pack."""
    rng = random.Random(11)
    sheet = Image.new("RGB", (1024, 1024), (236, 236, 232))
    # Top left: wraps once around the bottle. White, a blue band, brand and dose.
    box = Image.new("RGB", (512, 512), (240, 240, 236))
    draw = ImageDraw.Draw(box)
    draw.rectangle((0, 120, 512, 250), fill=(24, 62, 140))
    words(box, "IBUREX", (180, 70), 300, 80, (24, 62, 140))
    words(box, "PAIN RELIEF", (180, 185), 320, 70, (246, 246, 240))
    words(box, "IBUPROFEN 200 mg", (180, 300), 320, 44, (30, 30, 34), "Bold")
    words(box, "100 TABLETS", (180, 360), 240, 36, (30, 30, 34), "Black")
    draw.rectangle((0, 400, 512, 412), fill=(200, 30, 30))
    small_print(draw, 360, 60, 140, 9, (90, 90, 96), rng)
    bars(draw, 380, 300, 110, 80, rng)
    small_print(draw, 20, 430, 470, 2, (90, 90, 96), rng)
    sheet.paste(worn(box, rng, 10), (0, 0))
    # Top right: the lid sticker. A white cross on green, the sign for first aid.
    box = Image.new("RGB", (512, 512), (16, 120, 64))
    draw = ImageDraw.Draw(box)
    draw.rectangle((196, 60, 316, 340), fill=(246, 246, 242))
    draw.rectangle((116, 140, 396, 260), fill=(246, 246, 242))
    words(box, "FIRST AID", (256, 420), 420, 90, (246, 246, 242), "Black")
    sheet.paste(worn(box, rng, 30), (512, 0))
    # Bottom left: the side sticker.
    box = Image.new("RGB", (512, 512), (240, 240, 236))
    draw = ImageDraw.Draw(box)
    draw.rectangle((0, 0, 512, 160), fill=(16, 120, 64))
    words(box, "EMERGENCY KIT", (256, 80), 460, 80, (246, 246, 242), "Black")
    words(box, "TRAUMA  -  BURNS  -  WOUNDS", (256, 220), 460, 40, (30, 30, 34), "Bold")
    small_print(draw, 30, 280, 450, 5, (90, 90, 96), rng)
    words(box, "CHECK MONTHLY", (256, 450), 300, 40, (200, 30, 30), "Black")
    sheet.paste(worn(box, rng, 25), (0, 512))
    # Bottom right: blister foil, silver with blue print and ten pockets.
    box = Image.new("RGB", (512, 512), (196, 198, 204))
    draw = ImageDraw.Draw(box)
    for i in range(6):
        words(box, "IBUREX 200", (128 + (i % 2) * 256, 50 + i * 80), 200, 30, (24, 62, 140), "Bold")
    sheet.paste(worn(box, rng, 15), (512, 512))
    sheet.save(os.path.join(OUT, "T_TS_MedLabels.png"))


def bullet_holes():
    """9.9: T_TS_BulletHoles (color, alpha = where the decal shows) and T_TS_BulletHoles_N (dents), 1024 square, 2 x 2:
    top left and right = pistol holes (a deep round hole, a torn rim pushed out, cracks and soot around it), bottom left and
    right = shotgun pellet marks (smaller, shallower, more chipped). Each picture is 512 across = 1 decal."""
    size = 512
    color = np.zeros((1024, 1024, 4), np.float32)
    height = np.zeros((1024, 1024), np.float32)
    rng = np.random.default_rng(45)
    y, x = (np.mgrid[0:size, 0:size] - size / 2 + 0.5) / (size / 2)   # -1 to 1 across one picture.
    r = np.hypot(x, y) * 0.5                                          # The hole and its cracks fill the picture.
    a = np.arctan2(y, x)
    for i, (big, seed) in enumerate(((True, 1), (True, 2), (False, 3), (False, 4))):
        rng = np.random.default_rng(seed)
        # A ragged edge: the radius wobbles with the angle.
        wobble = sum(rng.uniform(0.02, 0.06) * np.sin(k * a + rng.uniform(0, 6.3)) for k in (3, 5, 9, 17))
        hole = (0.16 if big else 0.10) * (1 + wobble)
        rim = hole * (1.9 if big else 1.7)
        # Cracks: thin lines out from the hole, at random angles, fading out.
        cracks = np.zeros_like(r)
        for _ in range(9 if big else 5):
            angle = rng.uniform(-np.pi, np.pi)
            length = rng.uniform(0.35, 0.8) if big else rng.uniform(0.2, 0.45)
            bend = rng.uniform(-0.6, 0.6)
            off = np.angle(np.exp(1j * (a - angle - bend * r)))
            line = np.exp(-(off * r / 0.006) ** 2) * (r < length) * (r > hole) * (1 - r / length)
            cracks = np.maximum(cracks, line)
        grain = rng.normal(0, 1, (size, size)).astype(np.float32)
        soot = np.clip(1 - (r - hole) / (rim * 1.9 - hole), 0, 1) ** 1.6 * (0.75 + 0.25 * np.tanh(grain))
        inside = r < hole
        torn = (r >= hole) & (r < rim)
        alpha = np.clip(np.maximum.reduce([inside * 1.0, torn * 0.95, soot * 0.8, cracks * 0.9]), 0, 1)
        alpha *= np.clip((1 - np.maximum(abs(x), abs(y))) / 0.12, 0, 1)      # Nothing at the border, or a decal shows a hard edge.
        shade = np.where(inside, 0.02 + 0.03 * np.clip(r / hole, 0, 1), np.where(torn, 0.18 + 0.1 * np.tanh(grain), 0.12 + 0.2 * (1 - soot)))
        shade = np.where(cracks > 0.3, np.minimum(shade, 0.08), shade)
        dent = np.where(inside, -1.0 + 0.4 * (r / hole) ** 2, 0) + torn * 0.35 * np.sin(np.pi * (r - hole) / (rim - hole)) - cracks * 0.15
        top, left = (i // 2) * size, (i % 2) * size
        color[top:top + size, left:left + size, :3] = shade[..., None] * np.array([1.0, 0.97, 0.93])
        color[top:top + size, left:left + size, 3] = alpha
        height[top:top + size, left:left + size] = dent * (1.0 if big else 0.6)
    Image.fromarray(np.uint8(np.clip(color, 0, 1) * 255), "RGBA").save(os.path.join(OUT, "T_TS_BulletHoles.png"))
    # The normal map: which way each pixel of the dent faces. Steep slopes = strong colors.
    dy, dx = np.gradient(height * 40)
    normal = np.dstack([-dx, -dy, np.ones_like(height)])
    normal /= np.linalg.norm(normal, axis=2, keepdims=True)
    Image.fromarray(np.uint8((normal * 0.5 + 0.5) * 255), "RGB").save(os.path.join(OUT, "T_TS_BulletHoles_N.png"))


def memos():
    """T_TS_Memos, 1024 square: 10.9, real paper for the notes on the walls and tables (they were grey sheets with black bars).
    Top left: a typed memo (512 x 724, the shape of A4). Top right: a NOTICE with a red band. Bottom left: a yellow sticky note.
    Bottom right: a duty roster with a grid."""
    rng = random.Random(21)
    sheet = Image.new("RGB", (1024, 1024), (230, 228, 220))
    typed = ImageFont.truetype("/usr/share/fonts/gnu-free/FreeMono.otf", 19) if os.path.exists("/usr/share/fonts/gnu-free/FreeMono.otf") else font(19, "Regular")
    hand = ImageFont.truetype("/usr/share/fonts/TTF/DejaVuSans-Oblique.ttf", 30) if os.path.exists("/usr/share/fonts/TTF/DejaVuSans-Oblique.ttf") else font(30, "Regular")

    memo = Image.new("RGB", (512, 724), (238, 236, 226))
    draw = ImageDraw.Draw(memo)
    words(memo, "HALVERSON & CROSS", (256, 60), 360, 34, (40, 40, 46), "Bold")
    draw.line((40, 95, 472, 95), fill=(60, 60, 66), width=2)
    lines = ["MEMORANDUM", "", "TO:   ALL NIGHT STAFF", "FROM: FACILITIES", "DATE: 11/03/1996", "RE:   AFTER-HOURS PROCEDURE", "",
             "Doors to the east wing stay", "locked after 22:00. Do NOT", "prop them open.", "",
             "Report breaker faults at once.", "Do not wait for the morning", "shift. Do not go alone.", "",
             "Lights in the moving room are", "not to be trusted. Follow the", "red light only.", "", "Thank you for your cooperation."]
    for i, line in enumerate(lines):
        draw.text((48, 120 + i * 27), line, font=typed, fill=(38, 38, 44))
    draw.text((300, 660), "- M. Okafor", font=hand, fill=(30, 50, 120))
    sheet.paste(worn(memo, rng, 20), (0, 0))

    notice = Image.new("RGB", (512, 724), (240, 238, 232))
    draw = ImageDraw.Draw(notice)
    draw.rectangle((0, 0, 512, 150), fill=(178, 28, 28))
    words(notice, "NOTICE", (256, 78), 380, 90, (246, 244, 238), "Black")
    words(notice, "SECURITY PERSONNEL", (256, 210), 420, 40, (30, 30, 34), "Bold")
    for i, line in enumerate(["Sign the log every hour.", "Keep both office doors closed", "when you hear them.",
                              "Power is limited. Cameras", "drain it. So do the doors.", "", "If the supervisor asks:", "you saw nothing."]):
        draw.text((50, 280 + i * 34), line, font=font(24, "Regular"), fill=(34, 34, 38))
    draw.rectangle((40, 620, 472, 624), fill=(178, 28, 28))
    small_print(draw, 50, 645, 412, 3, (110, 110, 116), rng)
    sheet.paste(worn(notice, rng, 20), (512, 0))

    sticky = Image.new("RGB", (300, 300), (238, 214, 92))
    draw = ImageDraw.Draw(sticky)
    for i, line in enumerate(["dont look at", "the mannequins", "when they move", "  - R."]):
        draw.text((24, 40 + i * 52), line, font=hand, fill=(28, 36, 90))
    sheet.paste(worn(sticky, rng, 10), (0, 724))

    roster = Image.new("RGB", (724, 300), (236, 236, 230))
    draw = ImageDraw.Draw(roster)
    words(roster, "NIGHT ROSTER - NOVEMBER", (362, 30), 500, 30, (30, 30, 34), "Bold")
    for r in range(7):
        for c in range(5):
            draw.rectangle((30 + c * 133, 60 + r * 32, 30 + (c + 1) * 133, 60 + (r + 1) * 32), outline=(80, 80, 86), width=1)
            if r and rng.random() < 0.7:
                draw.text((40 + c * 133, 66 + r * 32), rng.choice(["ALVAREZ", "KOWALSKI", "JIMBO", "PRICE", "OKAFOR", "---"]), font=typed, fill=(40, 40, 46))
    draw.line((30 + 2 * 133, 60 + 5 * 32 + 16, 30 + 3 * 133, 60 + 5 * 32 + 16), fill=(178, 28, 28), width=3)   # Someone crossed out.
    sheet.paste(worn(roster, rng, 10), (300, 724))
    sheet.save(os.path.join(OUT, "T_TS_Memos.png"))


products()
memos()
ammo_labels()
med_labels()
vending_art()
monitor()
bullet_holes()
print("PRODUCTS OK")
