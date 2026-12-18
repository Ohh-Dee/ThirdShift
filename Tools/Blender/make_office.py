"""The things in the office that you can walk right up to: vending machines, water cooler, desks, chair, monitor and small stuff.

Run: blender -b --factory-startup --python-exit-code 1 -P Tools/Blender/make_office.py
The front looks along +X and the pivot is at the bottom center.
"""
import math
import os
import random
import sys

import bmesh

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ts_blender import TEXTURE_SIZE, Model, start

TAU = 2 * math.pi


# --- Shapes ---

def sheet(m, slot, spot, columns, rows, picture=None, closed=False):
    """A bent sheet: spot(u, v) is a point for u and v from 0 to 1, picture(u, v) its place on the texture."""
    piece = bmesh.new()
    layer = piece.loops.layers.uv.new("Own")
    points = [[piece.verts.new(spot(c / columns, r / rows)) for c in range(columns if closed else columns + 1)] for r in range(rows + 1)]
    for r in range(rows):
        for c in range(columns):
            corners = ((r, c), (r, c + 1), (r + 1, c + 1), (r + 1, c))
            try:
                face = piece.faces.new([points[a][b % len(points[a])] for a, b in corners])
            except ValueError:
                continue
            for loop, (a, b) in zip(face.loops, corners):
                loop[layer].uv = (picture or (lambda u, v: (u, v)))(b / columns, a / rows)
    m.mesh(piece, [slot], uv="Own")


def picture(m, slot, center, wide, tall, box, facing="x", depth=0.0):
    """A flat rectangle with a part of a picture: box = (left, bottom, right, top), 0 to 1. facing: x, y or -y."""
    cx, cy, cz = center
    l, b, r, t = box

    def spot(u, v):
        a = (u - 0.5) * wide
        return {"x": (cx, cy + a, cz + (v - 0.5) * tall), "y": (cx - a, cy, cz + (v - 0.5) * tall), "-y": (cx + a, cy, cz + (v - 0.5) * tall)}[facing]
    sheet(m, slot, spot, 1, 1, lambda u, v: (r - (r - l) * u, b + (t - b) * v))       # +Y is on the left when you stand in front of it.


def turned(m, slot, center, profile, sides=32, uv=None, tilt=None):
    """A shape from a lathe. profile: (radius, height) from the bottom up. uv: box on a picture that wraps around it."""
    cx, cy, cz = center

    def spot(u, v):
        radius, z = profile[round(v * (len(profile) - 1))]
        a = -u * TAU + math.pi                     # The seam is at the back, and a picture reads from left to right.
        p = (math.cos(a) * max(radius, 0.001), math.sin(a) * max(radius, 0.001), z)
        if tilt:
            p = tilt(p)
        return (cx + p[0], cy + p[1], cz + p[2])
    low, high = profile[0][1], profile[-1][1]
    around = max(r for r, _ in profile) * TAU
    if uv:
        l, b, r, t = uv
        place = lambda u, v: (l + (r - l) * u, b + (t - b) * (profile[round(v * (len(profile) - 1))][1] - low) / max(high - low, 0.01))
    else:
        place = lambda u, v: (u * around / TEXTURE_SIZE, profile[round(v * (len(profile) - 1))][1] / TEXTURE_SIZE)
    # Columns go against the clock, so the outside looks outward.
    piece_sides = sides
    sheet(m, slot, lambda u, v: spot(1 - u, v), piece_sides, len(profile) - 1, lambda u, v: place(1 - u, v))


def pillow(m, slot, center, size, bend=None, square=4.0, detail=20, tiles=1.0):
    """A soft block with round edges. bend(x, y, z) gets numbers from -1 to 1 and gives an offset in cm."""
    sx, sy, sz = (s / 2 for s in size)

    def spot(u, v):
        a, b = u * TAU, (v - 0.5) * math.pi

        def power(w, e):
            return math.copysign(abs(w) ** e, w)
        x = power(math.cos(b), 2 / 3.0) * power(math.cos(a), 2 / square)
        y = power(math.cos(b), 2 / 3.0) * power(math.sin(a), 2 / square)
        z = power(math.sin(b), 2 / 2.6)
        dx, dy, dz = bend(x, y, z) if bend else (0, 0, 0)
        return (center[0] + x * sx + dx, center[1] + y * sy + dy, center[2] + z * sz + dz)
    sheet(m, slot, spot, detail * 2, detail, lambda u, v: (u * (sx + sy) * 4 / TEXTURE_SIZE * tiles, v * (max(sx, sy) * 2 + sz * 2) / TEXTURE_SIZE * tiles))


def tube(m, slot, points, radius, sides=8):
    m.loft([(p, radius, radius) for p in points], slot, sides=sides)


def curve(a, b, c, d, steps=12):
    """A smooth line from a to d, pulled toward b and c."""
    out = []
    for i in range(steps + 1):
        t = i / steps
        out.append(tuple((1 - t) ** 3 * p + 3 * (1 - t) ** 2 * t * q + 3 * (1 - t) * t * t * r + t ** 3 * s for p, q, r, s in zip(a, b, c, d)))
    return out


# --- Vending machines ---

def cell(column, row):
    """Where a product stands on the picture T_TS_Products. Row 0 is the top."""
    return (column / 4 + 0.001, 1 - (row + 1) / 4 + 0.001, (column + 1) / 4 - 0.001, 1 - row / 4 - 0.001)


def can(m, x, y, z, kind, turn=0.0):
    l, b, r, t = cell(kind, 0)
    turned(m, "Products", (x, y, z), [(2.55, 0.3), (3.15, 1.3), (3.2, 2.0), (3.2, 10.2), (2.9, 11.2), (2.6, 11.7)], 20, (l, b, r, t), lambda p: spin(p, turn))
    turned(m, "Chrome", (x, y, z), [(2.6, 11.7), (2.6, 12.0), (2.35, 11.9), (2.25, 11.55), (0.01, 11.5)], 20)


def spin(p, a):
    return (p[0] * math.cos(a) - p[1] * math.sin(a), p[0] * math.sin(a) + p[1] * math.cos(a), p[2])


def bottle(m, x, y, z, kind, turn=0.0):
    turned(m, ("BottleClear", "BottleAmber", "BottleDark", "BottleAmber")[kind], (x, y, z), [(2.3, 0.2), (3.0, 1.0), (3.1, 3.0), (2.9, 4.6), (3.1, 6.2), (3.1, 13.2), (2.9, 15.0), (1.9, 18.2), (1.25, 19.6), (1.2, 20.6)], 20)
    turned(m, "Products", (x, y, z), [(3.16, 6.4), (3.16, 13.0)], 20, cell(kind, 1), lambda p: spin(p, turn))
    turned(m, ("CableBlue", "RedPaint", "Plastic", "AmmoGreen")[kind], (x, y, z), [(1.45, 20.3), (1.5, 20.6), (1.5, 21.9), (1.35, 22.2), (0.01, 22.2)], 18)


def bag(m, x, y, z, kind, rng):
    """A bag of chips: flat at the pressed edges, thick in the middle."""
    lean, a, b = rng.uniform(-0.6, 0.6), rng.uniform(0, 6), rng.uniform(0, 6)
    l, low, r, t = cell(kind, 2)
    for side in (1, -1):
        def spot(u, v):
            s = (math.sin(math.pi * min(max((v - 0.06) / 0.88, 0), 1)) ** 0.55) * (math.sin(math.pi * u) ** 0.5)
            fold = 0.25 * math.sin(u * 17 + a) * math.sin(v * 13 + b) * s
            wide = 12.5 - 1.2 * math.sin(math.pi * v)
            return (x + side * (2.9 * s + fold) + lean * v, y + (u - 0.5) * wide * side, z + v * 18.5)
        sheet(m, "Products", spot, 12, 12, (lambda u, v: (r - (r - l) * u, low + (t - low) * v)) if side > 0 else (lambda u, v: (l + 0.01, low + (t - low) * v)))


def sweet(m, x, y, z, kind, tall=13.0):
    pillow(m, "Plastic", (x, y, z + tall / 2), (2.0, 4.6, tall * 0.9), square=5, detail=5)
    picture(m, "Products", (x + 1.35, y, z + tall / 2), 5.4, tall, cell(kind, 3))


def spiral(m, y, z, radius, start_x, end_x, turns):
    """The wire that pushes a snack forward."""
    steps = int(turns * 12)
    tube(m, "Chrome", [(start_x + (end_x - start_x) * i / steps, y + math.cos(i / 12 * TAU) * radius, z + radius + math.sin(i / 12 * TAU) * radius) for i in range(steps + 1)], 0.16, 4)


def vending(name, snacks, seed):
    rng = random.Random(seed)
    m = Model(name, nice=True)
    body = "VendingBlue" if snacks else "VendingRed"
    half, deep, tall = 46.0, 39.0, 186.0
    left, right, low, high = -40.0, 17.0, 46.0, 160.0                            # The window.
    side = (0.5, 0, 1.0, 0.75) if snacks else (0, 0, 0.5, 0.75)
    lit = (0.5, 0.75, 1.0, 1.0) if snacks else (0, 0.75, 0.5, 1.0)

    # The cabinet, as walls around an empty space.
    m.box((-36, 0, 96), (6, 2 * half, 176), body, bevel=1.2, steps=3)
    for y, wide in ((-half + 2.6, 5.2), ((right + half) / 2 - 0.6, half - right + 1.2)):
        m.box((-1, y, 96), (2 * deep - 4, wide, 178), body, bevel=1.6, steps=4)
    m.box((-1, 0, (high + tall) / 2 + 0.5), (2 * deep - 4, 2 * half - 2, tall - high - 1), body, bevel=1.6, steps=4)
    m.box((-1, 0, (low + 8) / 2 + 0.5), (2 * deep - 4, 2 * half - 2, low - 8), body, bevel=1.6, steps=4)
    m.box((-2, 0, 5), (2 * deep - 12, 2 * half - 8, 7), "Plastic")
    for y in (-38, 38):
        for x in (-32, 28):
            m.cylinder((x, y, 1.6), 2.6, 3.2, "Metal", sides=14)
    for sign, facing in ((-1, "-y"), (1, "y")):
        picture(m, "VendingArt", (-1, sign * (half + 0.06), 96), 2 * deep - 9, 172, side, facing)
    for i in range(9):                                                           # Air slots at the bottom.
        m.box((37.1, -28 + i * 7, 13), (0.4, 5, 1.1), "Void")
        m.box((37.1, -28 + i * 7, 16), (0.4, 5, 1.1), "Void")

    # The front: a frame around the window, and the lit sign above it.
    for y in (left - 1.0, right + 1.0):
        m.box((37.6, y, (low + high) / 2), (2.4, 2.4, high - low + 4.4), "Chrome", bevel=0.5, steps=3)
    for z in (low - 1.0, high + 1.0):
        m.box((37.6, (left + right) / 2, z), (2.4, right - left + 4.4, 2.4), "Chrome", bevel=0.5, steps=3)
    m.box((37.4, 0, 173.5), (2.2, 2 * half - 7, 20), "Chrome", bevel=0.6, steps=3)
    picture(m, "VendingSign", (38.62, 0, 173.5), 2 * half - 10, 17.4, (lit[0], lit[1] + 0.02, lit[2], lit[3] - 0.015))
    picture(m, "WindowGlass", (37.2, (left + right) / 2, (low + high) / 2), right - left, high - low, (0, 0, 1, 1))

    # Inside: white walls, two light tubes, and the shelves.
    y0, y1 = left - 1, right + 1
    m.box((-32.6, (y0 + y1) / 2, (low + high) / 2), (0.6, y1 - y0, high - low + 4), "WhitePaint")
    for y in (y0 + 0.6, y1 - 0.6):
        m.box((1, y, (low + high) / 2), (68, 0.6, high - low + 4), "WhitePaint")
    for z in (low - 1.5, high + 1.5):
        m.box((1, (y0 + y1) / 2, z), (68, y1 - y0, 0.6), "WhitePaint")
    for y in (y0 + 2.6, y1 - 2.6):
        m.cylinder((33.4, y, (low + high) / 2), 1.1, high - low - 5, "LightWhite", sides=12)
        for end in (-1, 1):
            m.cylinder((33.4, y, (low + high) / 2 + end * (high - low - 4) / 2), 1.4, 3, "Chrome", sides=12)
    rows = 5 if snacks else 4
    gap = (high - low - 4) / rows
    for r in range(rows):
        z = low + 1.5 + r * gap
        m.box((-1, (y0 + y1) / 2, z), (62, y1 - y0 - 8, 0.8), "Metal")
        m.box((30.6, (y0 + y1) / 2, z + 0.6), (1.2, y1 - y0 - 8, 3.2), "Plastic", bevel=0.2)
        z += 0.5
        if snacks and r >= 2:
            for c in range(3):
                y, kind = y0 + 12.5 + c * 17, (c + r) % 4
                spiral(m, y, z, 6.2, -18, 28, 6)
                for k in range(3 if rng.random() > 0.18 else 0):
                    bag(m, 23.5 - k * 8, y + rng.uniform(-0.5, 0.5), z + 1.0, kind, rng)
                tag(m, y, z, rng)
        elif snacks:
            for c in range(6):
                y, kind = y0 + 8.2 + c * 8.7, (c // 2 + r * 2 + 1) % 4
                spiral(m, y, z, 3.6, -18, 28, 9)
                for k in range(4 if rng.random() > 0.15 else 1):
                    sweet(m, 24.8 - k * 5.1, y, z + 0.8, kind)
                tag(m, y, z, rng)
        else:
            for c in range(7):
                y, kind = y0 + 7.6 + c * 7.4, (c // 2 + r) % 4
                for k in range(rng.choice((3, 3, 3, 2, 0))):
                    turn = rng.uniform(-0.5, 0.5)
                    if r < 2:
                        bottle(m, 25.5 - k * 7.4, y, z, kind, turn + math.pi / 2)
                    else:
                        can(m, 25.5 - k * 7.2, y, z, kind, turn + math.pi / 2)
                        if k < 1 and rng.random() < 0.8:
                            can(m, 25.5 - k * 7.2, y, z + 12.1, kind, turn * 2 + math.pi / 2)
                for s in (-1, 1):
                    m.box((0, y + s * 3.7, z + 1.4), (58, 0.25, 2.2), "Chrome")
                tag(m, y, z, rng)

    # The column where you pay.
    mid = (right + half) / 2 + 0.6
    m.box((37.5, mid, 122), (2, 21, 74), "Plastic", bevel=0.7, steps=3)
    m.box((38.6, mid, 152), (1, 17, 7), "Glass", bevel=0.3)
    m.text("2:58", (39.3, mid, 151.6), 4.6, "LightGreen", depth=0.1)
    for row in range(4):
        for col in range(3):
            y, z = mid - 5.4 + col * 5.4, 142 - row * 5.2
            m.box((38.9, y, z), (1.4, 4.3, 4.0), "Metal", bevel=0.5, steps=3)
            m.text("321654987#0*"[row * 3 + col], (39.75, y, z - 0.2), 2.8, "Paper", depth=0.25)
    m.box((38.9, mid - 2, 115), (1.6, 13, 8), "Chrome", bevel=0.5, steps=3)         # Bank notes
    m.box((39.8, mid - 2, 115), (0.3, 8.4, 0.9), "Void")
    m.box((39.8, mid - 2, 117.4), (0.3, 6, 0.6), "LightGreen")
    m.box((38.9, mid + 1, 103), (1.2, 9, 9), "Chrome", bevel=0.4, steps=3)          # Coins
    m.box((39.6, mid + 1, 103), (0.3, 0.6, 4.2), "Void")
    m.cylinder((39.2, mid - 7, 103), 1.8, 1.8, "Chrome", axis="x", sides=18)
    m.box((38.8, mid, 91), (1.2, 12, 9), "Chrome", bevel=0.5, steps=3)              # Coins back
    m.box((39.45, mid, 90.6), (0.3, 8.6, 6), "Void")
    m.cylinder((38.4, mid + 6, 72), 2.2, 1.6, "Chrome", axis="x", sides=20)         # The lock
    m.box((39.3, mid + 6, 72), (0.3, 0.5, 2), "Void")

    # Where your drink falls.
    m.box((37.5, (left + right) / 2, 30), (2, 50, 20), "Plastic", bevel=0.8, steps=3)
    m.box((38.5, (left + right) / 2, 29.5), (0.4, 43, 14), "Void")
    m.box((38.9, (left + right) / 2, 31), (0.7, 42, 11.5), "Metal", turn=(0, -9, 0), bevel=0.3)
    m.text("PUSH", (40.0, (left + right) / 2, 30.6), 4.5, "Paper", depth=0.5)
    m.collide((0, 0, 93), (80, 92, 186))
    m.export()


def tag(m, y, z, rng):
    """A price on the front of the shelf."""
    m.box((31.3, y, z + 0.2), (0.3, 4.2, 2.2), "Paper")
    m.text("%d.%02d" % (rng.randint(1, 2), rng.choice((0, 25, 50, 75))), (31.5, y, z + 0.1), 1.5, "Void", depth=0.06)


# --- Water cooler ---

def water_cooler():
    m = Model("SM_WaterCooler", nice=True)
    white = "WhitePaint"
    m.box((-1, 0, 33), (31, 32, 62), white, bevel=2.2, steps=5)                     # The lower half with its door.
    m.box((15, 0, 33), (1.2, 27, 54), white, bevel=0.5, steps=3)
    m.box((15.9, 10.5, 33), (1.4, 1.6, 14), "Chrome", bevel=0.5, steps=3)
    m.box((-9, 0, 80), (15, 32, 36), white, bevel=2.2, steps=5)                     # The upper half goes around the taps.
    for side in (-1, 1):
        m.box((5, side * 14.4, 80), (21, 3.2, 36), white, bevel=1.2, steps=4)
    m.box((3, 0, 97), (28, 32, 8), white, bevel=2.2, steps=5)
    m.box((-0.6, 0, 80), (1, 26, 30), "Plastic")
    for side, slot, light in ((-1, "RedPaint", "LightRed"), (1, "CableBlue", "LightGreen")):
        y = side * 6.2
        m.cylinder((3.5, y, 86), 1.9, 8, "WhitePaint", axis="x", sides=20)
        turned(m, "WhitePaint", (6.6, y, 81.5), [(0.9, 0), (1.1, 0.3), (1.2, 3), (1.9, 5), (1.9, 6.2), (0.01, 6.3)], 18)
        m.box((9.4, y, 88.4), (7, 3, 1.3), slot, turn=(0, 12, 0), bevel=0.5, steps=3)
        m.box((6.6, y, 88.2), (1.8, 1.4, 2.2), slot, bevel=0.3)
        m.cylinder((17.1, y, 97.5), 0.5, 0.6, light, axis="x", sides=12)
    m.box((7, 0, 64.6), (17, 25, 1.4), "Plastic", bevel=0.4, steps=3)               # The drip tray.
    for i in range(11):
        m.box((7.4, -10 + i * 2, 65.6), (13.5, 0.7, 0.7), "Chrome", bevel=0.2)
    m.box((17.06, 0, 92.6), (0.2, 11, 2.6), "CableBlue")
    m.text("AQUA", (17.2, 0, 92.6), 2.0, "Paper", depth=0.1)
    # The bottle stands on its head. Rings pressed into it, the water a little below the top, and air above.
    turned(m, "Plastic", (0, 0, 100), [(11.5, 0), (12.2, 0.6), (12.2, 2.4), (8.0, 3.6), (4.4, 3.2)], 36)
    shape = [(3.2, 102.5), (3.4, 105), (6.0, 107.5), (11.5, 111), (13.2, 113.5)]
    for k in range(3):
        z = 114.5 + k * 8.2
        shape += [(13.6, z), (13.6, z + 4.6), (12.9, z + 5.6), (12.9, z + 6.6), (13.6, z + 7.6)]
    shape += [(13.6, 141), (13.2, 143.5), (11.6, 145.2), (8.5, 145.6), (7.0, 144.2), (0.01, 143.8)]
    turned(m, "BottleWater", (0, 0, 0), shape, 48)
    inside = [(r - 0.5, z) for r, z in shape if z < 132] + [(12.9, 132), (0.01, 132)]
    turned(m, "WaterInside", (0, 0, 0), inside, 40)
    # Paper cups in a tube on the side.
    turned(m, "BottleClear", (2, -19.6, 70), [(3.1, 0), (3.4, 1), (3.4, 26), (3.2, 26.4)], 24)
    for k in range(5):
        turned(m, "Paper", (2, -19.6, 62.5 + k * 2.4), [(1.9, 0), (2.7, 7), (2.9, 7.2)], 20)
    for z in (74, 92):
        m.box((2, -16.6, z), (3.4, 1.6, 1.6), "Plastic")
    tube(m, "Plastic", curve((-16, 8, 20), (-24, 8, 2), (-22, 12, 0.6), (-20, 22, 0.5)), 0.4, 6)
    m.collide((0, 0, 72), (34, 34, 146))
    m.export()


# --- Seats and desks ---

def office_chair():
    m = Model("SM_OfficeChair", nice=True)
    for i in range(5):
        a = math.radians(i * 72 + 10)
        c, s = math.cos(a), math.sin(a)
        m.loft([((c * r, s * r, z), w, h) for r, z, w, h in ((2, 11.5, 3.2, 2.6), (10, 11.2, 2.9, 2.3), (20, 9.6, 2.3, 1.8), (29, 8.0, 1.8, 1.4))], "Plastic", sides=12, square=3)
        m.cylinder((c * 28.5, s * 28.5, 6.4), 0.8, 4, "Metal", sides=10)
        turn = math.degrees(a) + (40, -70, 110, 15, 160)[i]
        for side in (-1, 1):                                                     # Two wheels with a cover in between.
            t = math.radians(turn)
            x, y = c * 28.5 - math.sin(t) * side * 1.5, s * 28.5 + math.cos(t) * side * 1.5
            m.cylinder((x, y, 2.7), 2.7, 1.9, "Rubber", turn=(90, 0, turn), sides=22)
            m.cylinder((x - math.sin(t) * side * 0.9, y + math.cos(t) * side * 0.9, 2.7), 1.5, 0.5, "Plastic", turn=(90, 0, turn), sides=16)
        m.box((c * 28.5, s * 28.5, 4.3), (4.6, 2.0, 2.2), "Plastic", turn=(0, 0, turn), bevel=0.5, steps=3)
    turned(m, "Plastic", (0, 0, 0), [(4.2, 9), (4.4, 10), (4.2, 14), (3.1, 15), (2.9, 27), (2.6, 27.4)], 28)
    m.cylinder((0, 0, 33), 1.5, 14, "Chrome", sides=24)
    m.box((0, 0, 41), (24, 17, 4), "Metal", bevel=1.0, steps=3)
    tube(m, "Plastic", curve((2, 8, 41), (2, 16, 41), (3, 20, 41), (4, 25, 40)), 0.6, 10)
    m.box((4.6, 26.5, 39.9), (2.6, 5, 1.2), "Plastic", bevel=0.4, steps=3)

    def seat(x, y, z):
        top = max(z, 0)
        return (0, 0, -3.2 * max(x, 0) ** 3 + top * (-1.6 * (1 - x * x) * (1 - y * y) + 1.3 * abs(y) ** 3 * (1 - abs(x) ** 4)))      # Front edge down, a hollow to sit in.
    pillow(m, "Fabric", (1, 0, 47.5), (49, 50, 9.5), seat, detail=24)
    pillow(m, "Plastic", (0, 0, 43.6), (43, 45, 3.6), lambda x, y, z: (0, 0, -2.5 * max(x, 0) ** 3), detail=14)

    def back(x, y, z):
        lean = -4.2 * (z + 1) - 2.4 * (1 - z * z)                                 # Leans back, and pushes into your lower back.
        return (lean + 5.0 * y * y, -y * 1.6 * z * z, 0)
    pillow(m, "Fabric", (-16, 0, 82), (8.5, 45, 54), back, detail=24)
    pillow(m, "Plastic", (-20.2, 0, 81), (3.4, 40, 48), back, detail=16)
    m.loft([((-12, 0, 41), 4.2, 1.1), ((-20, 0, 41.4), 4.2, 1.1), ((-25.4, 0, 46), 4.0, 1.1), ((-26.6, 0, 56), 3.8, 1.1), ((-26.0, 0, 72), 3.4, 1.0)], "Metal", sides=14, square=4)
    for side in (-1, 1):
        m.loft([((-5, side * 18, 42.5), 2.6, 0.9), ((-5, side * 26, 43), 2.6, 0.9), ((-5.5, side * 28.6, 47), 2.5, 0.9), ((-7, side * 28.8, 58), 2.3, 0.9), ((-6, side * 28.6, 65), 3.0, 1.0)], "Plastic", sides=14, square=4)
        pillow(m, "Rubber", (-1, side * 28.4, 67), (25, 6.6, 3.2), lambda x, y, z: (0, 0, -0.9 * abs(x) ** 3), detail=14)
    m.collide((-2, 0, 54), (54, 56, 108))
    m.export()


def drawer(m, x, y, z, wide, tall, slot):
    """A drawer front with a bent handle, a name card and a small shadow gap around it."""
    m.box((x + 0.6, y, z + tall / 2), (1.8, wide - 0.8, tall - 0.8), slot, bevel=0.45, steps=3)
    top = z + tall * 0.66
    tube(m, "Chrome", curve((x + 1.2, y - 6, top), (x + 4.4, y - 6, top), (x + 4.4, y - 6, top), (x + 3.9, y - 4.4, top), 6) + [(x + 3.9, y + 4.4, top)]
         + curve((x + 3.9, y + 4.5, top), (x + 4.4, y + 6, top), (x + 4.4, y + 6, top), (x + 1.2, y + 6, top), 6), 0.45, 10)


def filing_cabinet():
    m = Model("SM_FilingCabinet", nice=True)
    m.box((-1, 0, 66), (58, 46, 128), "Metal", bevel=0.9, steps=4)
    m.box((-1, 0, 1.4), (54, 42, 2.8), "Plastic")
    m.box((28.05, 0, 66), (0.5, 43.6, 123), "Void")
    for i in range(4):
        z = 5 + i * 30.6
        m.box((29, 0, z + 14.9), (2, 42.6, 29.6), "Metal", bevel=0.6, steps=4)
        m.box((30.1, 0, z + 19.5), (0.5, 15, 5.2), "Plastic", bevel=0.2)                  # The grip: a dark hollow with a lip.
        m.loft([((30.2, -7.6, z + 22.2), 0.9, 0.5), ((31.8, -7.2, z + 22.2), 0.9, 0.5), ((31.8, 7.2, z + 22.2), 0.9, 0.5), ((30.2, 7.6, z + 22.2), 0.9, 0.5)], "Chrome", sides=10)
        for a, b, c, d in ((0, 2.4, 10.6, 0.5), (0, -2.4, 10.6, 0.5), (5.2, 0, 0.5, 5), (-5.2, 0, 0.5, 5)):
            m.box((30.3, a, z + 10.5 + b), (0.6, c, d), "Chrome")
        m.box((30.1, 0, z + 10.5), (0.25, 10, 4.4), "Paper")
        m.text(("A - F", "G - L", "M - R", "S - Z")[3 - i], (30.3, 0, z + 10.4), 2.6, "Void", depth=0.06)
    m.cylinder((30.4, 17.5, 123.4), 1.1, 1.4, "Chrome", axis="x", sides=20)
    m.box((31.15, 17.5, 123.4), (0.2, 0.3, 1.1), "Void")
    m.collide((0, 0, 65), (62, 46, 130))
    m.export()


def top(m, center, size, slot):
    """A table top with a dark rubber edge."""
    m.box(center, (size[0] - 0.5, size[1] - 0.5, size[2]), slot, bevel=0.35, steps=3)
    m.box((center[0], center[1], center[2] - 0.1), (size[0], size[1], size[2] - 1.0), "Plastic", bevel=0.3, steps=2)


def office_desk():
    m = Model("SM_OfficeDesk", nice=True)
    top(m, (0, 0, 73.4), (70, 140, 3.2), "Wood")
    m.box((-31, 0, 46), (1.8, 128, 48), "Wood", bevel=0.3)
    m.box((-1, 47, 36.5), (60, 40, 69), "Metal", bevel=0.7, steps=3)
    for z, tall in ((4, 29), (33.2, 18.6), (52, 18.6)):
        drawer(m, 29, 47, z, 39, tall, "Metal")
    m.cylinder((30.6, 61.5, 66.5), 0.9, 1.2, "Chrome", axis="x", sides=18)
    for x in (-28, 28):
        m.box((x, -64, 36), (4.4, 4.4, 70), "Metal", bevel=0.8, steps=3)
        m.cylinder((x, -64, 0.9), 2.4, 1.8, "Plastic", sides=18)
    m.box((0, -64, 69.6), (54, 3.4, 3.4), "Metal", bevel=0.4)
    turned(m, "Plastic", (-24, -38, 74.2), [(3.4, 0), (3.4, 1.0), (3.1, 1.25), (2.5, 1.2), (2.4, 0.6), (0.01, 0.6)], 24)             # The hole for the cables.
    tube(m, "Plastic", curve((-24, -38, 75), (-24, -38, 79), (-20, -30, 76), (-18, -22, 75.4)), 0.35, 6)
    m.collide((0, 0, 37.5), (70, 140, 75))
    m.export()


def security_desk():
    """The guard sits on the +X side. The monitors stand on it as separate models."""
    m = Model("SM_SecurityDesk", nice=True)
    top(m, (0, 0, 73.2), (80, 200, 3.6), "Laminate")
    m.box((-34, 0, 36), (2, 190, 70), "Metal", bevel=0.4)
    for side in (-1, 1):
        m.box((-1, side * 78, 36), (68, 38, 70), "Metal", bevel=0.8, steps=3)
        for z, tall in ((3, 28.4), (31.6, 19.6), (51.4, 19.6)):
            drawer(m, 33, side * 78, z, 37, tall, "Metal")
        m.cylinder((34.6, side * 91.5, 67), 0.9, 1.2, "Chrome", axis="x", sides=18)
    m.box((-30, 0, 100), (17, 198, 2.6), "Laminate", bevel=0.5, steps=3)                # Raised shelf at the back.
    m.box((-31, 0, 87), (13, 194, 24), "Laminate", bevel=0.4)
    m.box((-23.6, 60, 85), (3, 46, 15), "Plastic", bevel=0.8, steps=3, turn=(0, 0, 0))     # A panel with lamps, switches and a speaker.
    for i in range(5):
        y = 44 + i * 8
        m.cylinder((-21.9, y, 89), 1.0, 0.8, "LightRed" if i == 3 else "LightGreen", axis="x", sides=18)
        m.box((-21.9, y, 85.4), (0.4, 4.4, 1.4), "Paper")
        m.box((-21.6, y, 81.6), (1.8, 1.3, 2.4), "Chrome", turn=(0, 24 if i != 3 else -24, 0), bevel=0.3, steps=2)
    m.box((-23.6, -62, 85), (3, 34, 15), "Plastic", bevel=0.8, steps=3)
    for a in range(7):
        for b in range(5):
            m.cylinder((-22.0, -72 + a * 2, 80.8 + b * 2), 0.55, 0.3, "Void", axis="x", sides=8)
    tube(m, "Plastic", curve((-21, -52, 88), (-12, -52, 90), (-8, -52, 100), (-6, -52, 108), 14), 0.45, 10)     # The microphone.
    pillow(m, "Rubber", (-5.6, -52, 110), (3.2, 3.2, 5.2), detail=10)
    m.box((22, 64, 75.4), (21, 29.7, 0.5), "Paper", turn=(0, 0, 8))
    m.box((22.6, 63, 75.8), (21, 29.7, 0.3), "Paper", turn=(0, 0, -5))
    m.collide((0, 0, 37.5), (80, 200, 75))
    m.collide((-30, 0, 88), (16, 196, 26))
    m.export()


# --- On the desks ---

def crt_monitor(name, part, broken=False):
    """broken: 9.9, shot. The glass is gone apart from a few sharp pieces in the corners, and you look into the dark tube."""
    m = Model(name, nice=True)
    turned(m, "Beige", (0, 0, 0), [(13.6, 0), (14, 0.5), (13.6, 1.8), (11, 2.8), (7.5, 4.2), (6.5, 6), (0.01, 6)], 36)
    m.loft([((13.2, 0, 22.5), 20.6, 16.6), ((8, 0, 22.5), 20.6, 16.6), ((6, 0, 22.5), 19.4, 15.4), ((-4, 0, 22.2), 18, 14), ((-14, 0, 21.4), 13.5, 10.8), ((-21, 0, 21), 12.2, 9.8), ((-22, 0, 21), 11.4, 9)], "Beige", sides=40, square=9)
    # The bezel: a frame that slopes inward to the glass, which is a little round.
    wide, tall, cz = 16.6, 12.5, 24.0

    def ring(u, k):
        a = u * TAU
        c, s = (math.copysign(abs(w) ** (2 / 11), w) for w in (math.cos(a), math.sin(a)))
        return k * c, k * s

    def slope(u, v):
        c, s = ring(u, 1)
        grow = 1 - v
        return (13.2 + 3.4 * math.sin(min(v * 3, 1) * math.pi / 2) - 1.9 * max(v - 0.34, 0) / 0.66, c * (wide + 3.9 * grow), cz - 1.5 * grow + s * (tall + 4.0 * grow))
    sheet(m, "Beige", slope, 56, 8)

    def glass(u, v):
        y, z = (u - 0.5) * 2, (v - 0.5) * 2
        return (15.9 - 1.5 * (y * y + z * z) / 2 - 0.2, y * wide * 1.015, cz + z * tall * 1.015)
    if not broken:
        sheet(m, "MonitorScreen", glass, 14, 12, lambda u, v: (1 - u, (0.5 if part == 0 else 0.0) + v * 0.5))
    else:
        rng = random.Random(13)
        m.box((13.7, 0, cz), (0.4, wide * 2, tall * 2), "Void")                 # The inside of the tube, black and burnt.
        for (y, z, sy, sz) in ((-1, -1, 1, 1), (1, -1, -1, 1), (-1, 1, 1, -1), (1, 1, -1, -1), (0, -1, 1, 1), (0, 1, -1, -1)):
            for k in range(3):
                spot = (14.4, y * wide * 0.82 + sy * rng.uniform(0, 4), z * tall * 0.78 + sz * rng.uniform(0, 4))
                m.cylinder(spot, rng.uniform(2.5, 5.5), 0.3, "Glass", axis="x", sides=3, turn=(0, -90 + rng.uniform(-8, 8), rng.uniform(-10, 10)))
    for i in range(4):
        m.box((16.9, 6 + i * 3, 8.3), (0.8, 2, 1), "Beige", bevel=0.25, steps=2)
    m.cylinder((16.9, -13.5, 8.3), 0.45, 0.6, "LightGreen", axis="x", sides=12)
    m.text("ORBITRON", (16.75, 0, 8.3), 1.4, "Plastic", depth=0.1)
    for i in range(13):                                                          # Air slots on top, where the dust gets in.
        m.box((-5.5, -12 + i * 2, 35.2 + 0.02 * i), (9, 0.8, 1.0), "Void", turn=(0, 9, 0))
    tube(m, "Plastic", curve((-21, 4, 14), (-30, 4, 12), (-30, 8, 2), (-30, 16, 0.6)), 0.45, 8)
    m.collide((0, 0, 20), (42, 42, 40))
    m.export()


def keyboard():
    m = Model("SM_Keyboard", nice=True)
    m.box((0, 0, 1.2), (17, 46, 1.9), "Beige", turn=(0, -4, 0), bevel=0.6, steps=3)
    m.box((0, 0, 2.0), (14.6, 43.6, 0.8), "Plastic", turn=(0, -4, 0), bevel=0.2)

    def key(x, y, wide, slot="WhitePaint"):
        y = -y                                  # Seen from the chair, +Y is on the left.
        z = 2.5 - x * 0.07
        w = wide / 2 - 0.1
        m.loft([((x, y, z), 0.88, w), ((x, y, z + 0.5), 0.84, w * 0.97), ((x - 0.08, y, z + 1.0), 0.62, w - 0.28)], slot, sides=12, square=7, flat=True)
    rows = ((-5.9, [1.9] * 13), (-3.2, [1.9] * 13 + [3.6]), (-1.2, [2.8] + [1.9] * 12 + [2.7]), (0.8, [3.3] + [1.9] * 11 + [4.1]), (2.8, [4.2] + [1.9] * 10 + [5.1]), (4.8, [2.6, 2.2, 2.6, 12.2, 2.6, 2.2, 3.9]))
    for x, keys in rows:
        y = -21.2
        for i, wide in enumerate(keys):
            key(x, y + wide / 2, wide, "Beige" if wide != 1.9 and wide != 12.2 else "WhitePaint")
            y += wide + (0.15 if x > -5 or i % 4 else 0.9)
    for x in (-3.2, -1.2, 0.8, 2.8, 4.8):
        for k in range(4):
            key(x, 12.0 + 1.9 * k + 1.9, 1.75)
    for k in range(3):
        m.box((-5.9, -14 - k * 2.4, 3.1), (0.5, 0.9, 0.3), "LightGreen" if k == 0 else "Plastic")
    tube(m, "Plastic", curve((-8, 4, 1.5), (-14, 4, 1.5), (-14, -2, 0.5), (-22, -3, 0.5)), 0.3, 6)
    m.export()


def phone():
    m = Model("SM_DeskPhone", nice=True)
    m.box((0, 0, 3), (22, 19, 4), "Plastic", turn=(0, -9, 0), bevel=1.3, steps=4)
    for r in range(4):
        for c in range(3):
            m.box((-3 + r * 2.8, -1.5 - c * 2.6, 5.3 - r * 0.45), (2, 1.9, 1), "WhitePaint", turn=(0, -9, 0), bevel=0.3, steps=2)
    m.box((-7, -4, 6.2), (3.6, 8.5, 0.5), "Screen", turn=(0, -9, 0))
    m.cylinder((9, -7.6, 4.2), 0.5, 0.6, "LightRed", sides=12)
    m.loft([((-9, 5.5, 8.2), 2.6, 1.5), ((-7, 5.5, 8.8), 2.6, 1.9), ((-3, 5.5, 9.4), 1.7, 1.2), ((3, 5.5, 8.7), 1.7, 1.2), ((7, 5.5, 6.9), 2.6, 1.9), ((9, 5.5, 6.0), 2.6, 1.5)], "Plastic", sides=18, square=3)
    cord = []
    for i in range(140):
        t = i / 139
        x, y, z = 10 - 4 * math.sin(t * math.pi) + 9 * math.sin(t * math.pi), -6 - 7 * math.sin(t * math.pi) + 3 * t, 4.5 * (1 - t) ** 3 + 1.0
        cord.append((x + math.cos(i * 0.95) * 0.5, -y + math.sin(i * 0.95) * 0.5, z + 0.2))
    tube(m, "Plastic", cord, 0.16, 5)
    m.export()


def mug():
    m = Model("SM_Mug", nice=True)
    turned(m, "WhitePaint", (0, 0, 0), [(3.4, 0), (3.9, 0.4), (4.1, 1), (4.1, 9.2), (3.95, 9.5), (3.75, 9.2), (3.7, 1.5), (0.01, 1.4)], 32)
    turned(m, "CoffeeBlack", (0, 0, 0), [(3.72, 6.4), (0.01, 6.4)], 28)
    tube(m, "WhitePaint", curve((0, 3.9, 7.8), (0, 8.6, 8.6), (0, 8.6, 1.6), (0, 3.9, 2.4)), 0.55, 10)
    m.box((4.12, 0, 5), (0.1, 3.4, 3.4), "RedPaint")
    m.export()


def trash_bin():
    rng = random.Random(3)
    m = Model("SM_TrashBin", nice=True)
    turned(m, "Plastic", (0, 0, 0), [(10.5, 0), (11, 0.5), (13.6, 29), (14.4, 29.6), (14.4, 30.8), (13.4, 30.6), (10.6, 2), (0.01, 1.6)], 36)
    for i in range(9):                                                              # Balls of paper, two of them missed.
        a, r = rng.uniform(0, 6.3), rng.uniform(0, 8) if i < 7 else rng.uniform(24, 34)
        size, p, q = rng.uniform(5.5, 8.5), rng.uniform(0, 6), rng.uniform(0, 6)
        pillow(m, "Paper", (math.cos(a) * r, math.sin(a) * r, 24 + rng.uniform(-3, 6) if i < 7 else size * 0.42), (size, size, size * 0.9),
               lambda x, y, z: tuple(0.7 * math.sin(w * 6 + p) * math.sin((x + y + z) * 5 + q) for w in (y, z, x)), square=2, detail=8)
    m.collide((0, 0, 15), (26, 26, 30))
    m.export()


def papers():
    rng = random.Random(8)
    m = Model("SM_PaperTray", nice=True)
    for z in (0.3, 7.5):
        m.box((0, 0, z + 0.3), (33, 25, 0.6), "Plastic", bevel=0.2)
        for side in (-1, 1):
            m.box((0, side * 12.3, z + 2), (33, 0.5, 3.6), "Plastic", bevel=0.2)
        m.box((-16.2, 0, z + 2), (0.5, 25, 3.6), "Plastic", bevel=0.2)
        for k in range(rng.randint(8, 13)):
            m.box((rng.uniform(-0.6, 1.2), rng.uniform(-0.8, 0.8), z + 0.8 + k * 0.24), (29.7, 21, 0.14), "Paper", turn=(0, 0, rng.uniform(-3, 3)))
    for x in (-15, 14):
        for y in (-12.2, 12.2):
            m.cylinder((x, y, 5), 0.45, 7, "Chrome", sides=10)
    m.export()


LABEL = {"pistol": (0, 0.5, 0.5, 1), "shells": (0.5, 0.5, 1, 1), "warning": (0, 0, 0.5, 0.5), "sheet": (0.5, 0, 1, 0.5)}


def ammo_carton(m, center, kind, turn=0):
    """A small cardboard box of rounds with its label printed on the front (+X before the turn) and the top."""
    x, y, z = center
    wide, deep, tall = (11, 6.5, 8) if kind == "pistol" else (11.5, 7.5, 7)
    m.box((x, y, z + tall / 2), (deep, wide, tall), "Cardboard", turn=(0, 0, turn), bevel=0.15)
    a = math.radians(turn)
    front = (x + math.cos(a) * (deep / 2 + 0.05), y + math.sin(a) * (deep / 2 + 0.05), z + tall / 2)
    if abs(turn) < 1:
        picture(m, "AmmoLabels", front, wide - 0.4, tall - 0.4, LABEL[kind])


def ammo_locker():
    """SM_AmmoLocker: a steel cabinet that hangs on the wall, its back on the wall (at -X), door open. 90 wide, 110 tall, bottom 70 above the floor.
    Inside: shelves of .45 and shotgun boxes. You take ammo by walking up to it (the AmmoBox C++ does the rest)."""
    rng = random.Random(1996)
    m = Model("SM_AmmoLocker", nice=True)
    bottom, tall, wide, deep = 70, 110, 90, 38
    mid = bottom + tall / 2
    # The shell: back, sides, top and bottom, all bent steel with round edges.
    m.box((-deep / 2 + 1, 0, mid), (2, wide, tall), "LockerGrey", bevel=0.4)
    for side in (-1, 1):
        m.box((0, side * (wide / 2 - 1), mid), (deep, 2, tall), "LockerGrey", bevel=0.5, steps=3)
    for z in (bottom + 1, bottom + tall - 1):
        m.box((0, 0, z), (deep, wide, 2), "LockerGrey", bevel=0.5, steps=3)
    m.box((-deep / 2 + 2.2, 0, mid), (0.3, wide - 4, tall - 4), "Void")                    # Shadowy inside back.
    # A frame around the opening.
    for side in (-1, 1):
        m.box((deep / 2 + 0.5, side * (wide / 2 - 2.5), mid), (1.2, 5, tall), "LockerGrey", bevel=0.3)
    for z in (bottom + 2.5, bottom + tall - 2.5):
        m.box((deep / 2 + 0.5, 0, z), (1.2, wide, 5), "LockerGrey", bevel=0.3)
    # Shelves with boxes of rounds.
    for shelf, z in enumerate((bottom + 3.5, bottom + 38, bottom + 72)):
        m.box((0, 0, z), (deep - 4, wide - 4, 1.2), "LockerGrey", bevel=0.2)
        m.box((deep / 2 - 2.6, 0, z + 1.8), (0.6, wide - 4, 3.6), "LockerGrey", bevel=0.1)    # A lip so nothing slides off.
        y = -wide / 2 + 9
        while y < wide / 2 - 9:
            kind = ("pistol", "shells", "pistol")[shelf]
            stack = rng.randint(1, 3)
            for k in range(stack):
                ammo_carton(m, (rng.uniform(4, 8), y + rng.uniform(-0.6, 0.6), z + 0.6 + k * (8 if kind == "pistol" else 7)), kind,
                            0 if rng.random() < 0.8 else rng.uniform(-14, 14))
            y += 12.5 + rng.uniform(0, 2)
        if shelf == 2:
            for k in range(9):                                                                    # Loose shells and a few rounds on the top shelf.
                at = (rng.uniform(-6, 10), rng.uniform(-30, 30), z + 1.6)
                m.cylinder(at, 1.15, 5.5, "RedPaint", axis="y", sides=12, turn=(90, 0, rng.uniform(0, 180)))
    # The open door: swung 110 degrees, so it stands out from the wall on the left. Inside it: a clipboard with the sign-out sheet.
    # The door turns on its hinge at +Y. Closed, it runs from the hinge toward -Y. Open 110 degrees, it points forward and a bit out.
    hinge = (deep / 2 + 1, wide / 2)
    a = math.radians(110)
    along = (math.sin(a), -math.cos(a))                  # From the hinge to the free end of the door.
    dm = (hinge[0] + along[0] * (wide / 2 - 1), hinge[1] + along[1] * (wide / 2 - 1), mid)
    yaw = math.degrees(math.atan2(along[1], along[0])) - 90
    face = (math.cos(math.radians(yaw)), math.sin(math.radians(yaw)))   # The door's inner side: the side you see from in front.
    left = (-face[1], face[0])

    def on_door(off_along, off_face, z):
        return (hinge[0] + along[0] * off_along + face[0] * off_face, hinge[1] + along[1] * off_along + face[1] * off_face, z)
    m.box(dm, (2.2, wide - 2, tall), "LockerGrey", turn=(0, 0, yaw), bevel=0.5, steps=3)
    for k in range(-3, 4):                                                                        # Air slits, pressed into the steel.
        m.box(on_door(wide / 2 - 1, -1.2, mid + 34 + k * 2.6), (0.6, 30, 1.0), "Void", turn=(0, 0, yaw))
    m.box(on_door(wide / 2 + 4, 1.4, mid - 8), (0.6, 23, 31), "WoodDark", turn=(0, 0, yaw))        # A clipboard with the sign-out sheet.
    at = on_door(wide / 2 + 4, 1.8, mid - 9.5)
    l, b, r, tp = LABEL["sheet"]
    sheet(m, "AmmoLabels", lambda u, v: (at[0] + left[0] * (u - 0.5) * 21, at[1] + left[1] * (u - 0.5) * 21, at[2] + (v - 0.5) * 26), 1, 1,
          lambda u, v: (r - (r - l) * u, b + (tp - b) * v))
    m.box(on_door(wide / 2 + 4, 2.0, mid + 6.5), (1.2, 8, 2.2), "Chrome", turn=(0, 0, yaw))
    m.box(on_door(wide - 8, -2.2, mid), (2, 2, 16), "Chrome", turn=(0, 0, yaw), bevel=0.4)            # Handle and lock outside.
    m.cylinder(on_door(wide - 8, -1.8, mid + 14), 1.3, 1.2, "Brass", turn=(0, 90, yaw), sides=20)
    # Hinges.
    for z in (bottom + 15, bottom + tall - 15):
        m.cylinder((hinge[0], hinge[1] - 0.5, z), 0.9, 10, "Chrome", sides=12)
    # The yellow warning sticker on the side the player walks past, and a red stencil number.
    picture(m, "AmmoLabels", (0, -wide / 2 - 0.06, bottom + tall - 26), 26, 26, LABEL["warning"], facing="-y")
    m.text("A-2", (0, -wide / 2 - 0.1, bottom + 18), 9, "RedPaint", yaw=-90, depth=0.08)
    # Two wall brackets it hangs from.
    for y in (-30, 30):
        m.box((-deep / 2 - 0.5, y, bottom + tall - 8), (1, 8, 12), "Metal", bevel=0.2)
    m.collide((0, 0, mid), (deep, wide, tall))
    m.collide(dm, (3, wide, tall), (0, 0, yaw))
    m.export()


MEMO = {"memo": (0, 0.293, 0.5, 1), "notice": (0.5, 0.293, 1, 1), "sticky": (0, 0, 0.293, 0.293), "roster": (0.293, 0, 1, 0.293)}


def flat_paper(m, center, wide, long, kind, yaw=0):
    """A sheet lying on a table, its top edge toward +Y before the turn."""
    cx, cy, cz = center
    a = math.radians(yaw)
    l, b, r, t = MEMO[kind]
    sheet(m, "Memos", lambda u, v: (cx + math.cos(a) * (u - 0.5) * wide - math.sin(a) * (v - 0.5) * long,
                                    cy + math.sin(a) * (u - 0.5) * wide + math.cos(a) * (v - 0.5) * long, cz), 1, 1,
          lambda u, v: (r - (r - l) * u, b + (t - b) * v))   # Read from above: +X is on the right.


def meeting_table():
    """SM_MeetingTable, 320 long along Y. 10.9: a real conference phone (three arms with microphones, a speaker grille and a
    small screen) instead of a black wedge, and a printed memo instead of a white card."""
    m = Model("SM_MeetingTable", nice=True)
    m.box((0, 0, 73), (120, 320, 5), "Laminate", bevel=1.5, steps=2)
    for y in (-105, 105):
        m.box((0, y, 36), (12, 60, 71), "Metal", bevel=0.5)
        m.box((0, y, 2), (80, 66, 4), "Metal", bevel=1)
    top = 75.5
    m.cylinder((0, 0, top + 1.8), 7.5, 3.6, "Plastic", sides=32, top_radius=6.2)
    for k in range(3):
        a = math.radians(90 + k * 120)
        m.box((math.cos(a) * 10, math.sin(a) * 10, top + 1.1), (12, 7, 2.2), "Plastic", turn=(0, 0, math.degrees(a)), bevel=0.9, steps=3)
        m.cylinder((math.cos(a) * 16, math.sin(a) * 16, top + 1.3), 3.6, 2.6, "Plastic", sides=24, top_radius=3.0)
        m.cylinder((math.cos(a) * 16, math.sin(a) * 16, top + 2.65), 1.6, 0.2, "Metal", sides=16)     # Microphone holes
    m.cylinder((0, 0, top + 3.65), 5.2, 0.15, "Metal", sides=32)                                        # Speaker grille
    m.box((0, -3.6, top + 3.4), (5, 1.8, 0.5), "Void", turn=(-25, 0, 0))                                  # Small screen
    m.box((-7, 15, top + 0.25), (0.6, 30, 0.5), "Plastic")                                                 # Its cable, off the edge
    flat_paper(m, (25, 80, top + 0.06), 21, 29.7, "memo", 12)
    flat_paper(m, (-30, -90, top + 0.06), 21, 29.7, "notice", -8)
    m.collide((0, 0, 37), (116, 316, 76))
    m.export()


def note():
    """SM_Note: a memo taped to the wall. Pivot on the wall, front along +X. SM_StickyNote and SM_Roster for desks and walls."""
    m = Model("SM_Note", nice=True)
    m.box((0.2, 0, 0), (0.3, 21, 29.7), "Paper", turn=(2, 0, 0))
    picture(m, "Memos", (0.38, 0, 0), 21, 29.7, MEMO["memo"])
    for y in (-8, 8):
        m.box((0.45, y, 14.5), (0.2, 6, 2.4), "Tape", turn=(0, 0, 0))
    m.export()
    m = Model("SM_StickyNote", nice=True)
    m.box((0.05, 0, 0), (0.1, 7.6, 7.6), "Paper")
    picture(m, "Memos", (0.11, 0, 0), 7.6, 7.6, MEMO["sticky"])
    m.export()
    m = Model("SM_Roster", nice=True)
    m.box((0.2, 0, 0), (0.3, 29.7, 12.3), "Paper")
    picture(m, "Memos", (0.38, 0, 0), 29.7, 12.3, MEMO["roster"])
    for y in (-13, 13):
        m.box((0.45, y, 6), (0.2, 4, 2), "Tape")
    m.export()


def ammo_box():
    """SM_AmmoBox: the army crate in the server room that the SMG lies on. 10.4: the boxes of rounds on its lid are real
    cartons with printed labels now (they were plain red and brown cubes)."""
    rng = random.Random(9)
    m = Model("SM_AmmoBox", nice=True)
    m.box((0, 0, 17), (38, 70, 34), "AmmoGreen", bevel=1.2, steps=3)
    m.box((0, 0, 36.5), (40, 72, 5), "AmmoGreen", bevel=1.2, steps=2)
    for y in (-24, 24):                                        # Latches
        m.box((20, y, 32), (2, 6, 10), "Metal", bevel=0.4)
    for side in (-1, 1):                                       # Rope handles in steel brackets
        m.box((0, side * 36.5, 22), (14, 3, 3), "Metal", bevel=0.3)
    for y in (-34, 34):                                        # Ribs that hold the boards together
        m.box((0, y, 17), (39, 2.5, 33), "AmmoGreen", bevel=0.4)
    m.text("AMMO", (19.4, 0, 16), 13, "Paper", depth=0.5)
    # The lid is for the gun, so the cartons stand stacked on the floor beside the crate.
    for k, (x, y, z, kind, turn) in enumerate(((26, -24, 0, "pistol", 0), (26, -12, 0, "pistol", 0), (26, -18, 8, "pistol", 0),
                                               (27, 2, 0, "shells", 0), (34, 18, 0, "pistol", rng.uniform(20, 40)))):
        ammo_carton(m, (x, y, z), kind, turn)
    m.collide((0, 0, 20), (40, 74, 40))
    m.export()


def ammo_can():
    """SM_AmmoCan: an army ammo can, lid open, full of cartons, with a strap. Stands on the ground in the lost places."""
    rng = random.Random(7)
    m = Model("SM_AmmoCan2", nice=True)
    m.box((0, 0, 14), (26, 46, 28), "AmmoGreen", bevel=1.0, steps=3)
    m.box((0, 0, 27.6), (24.4, 44.4, 0.6), "Void")
    for y in (-14, 0, 14):                                                       # Stiffening ribs.
        m.box((13.2, y, 14), (0.8, 2.4, 24), "AmmoGreen", bevel=0.3)
        m.box((-13.2, y, 14), (0.8, 2.4, 24), "AmmoGreen", bevel=0.3)
    # The lid, open and leaning back.
    m.box((-17.5, 0, 34), (3, 47, 26), "AmmoGreen", turn=(0, -20, 0), bevel=0.8, steps=2)
    m.text("CAL .45", (-15.4, 0, 37), 4.2, "Paper", yaw=0, depth=0.1)
    for k in range(3):
        y = -13 + k * 13
        for j in range(2):
            ammo_carton(m, (5 - j * 9, y, 21 + j * 0.5), "pistol" if (k + j) % 2 else "shells", rng.uniform(-6, 6) if j else 0)
    m.box((13.6, 0, 18), (0.3, 16, 8), "Paper")                               # Stencil plate.
    m.text("AMMO", (13.8, 0, 18), 4.5, "Void", depth=0.06)
    for side in (-1, 1):                                                       # Handles.
        m.loft([((0, side * 23, 22), 0.6, 0.6), ((0, side * 25.5, 20), 0.6, 0.6), ((0, side * 25.5, 14), 0.6, 0.6), ((0, side * 23, 12), 0.6, 0.6)], "Rubber", sides=8)
    m.collide((0, 0, 15), (30, 50, 30))
    m.export()


MED = {"bottle": (0, 0.5, 0.5, 1), "lid": (0.5, 0.5, 1, 1), "side": (0, 0, 0.5, 0.5), "foil": (0.5, 0, 1, 0.5)}


def flat(m, slot, center, wide, deep, box):
    """A picture lying face up. The top of the picture points away from the front (-X), so it reads from +X."""
    cx, cy, cz = center
    l, b, r, t = box
    sheet(m, slot, lambda u, v: (cx - (v - 0.5) * deep, cy + (u - 0.5) * wide, cz), 1, 1, lambda u, v: (l + (r - l) * u, b + (t - b) * v))


def pills():
    """SM_Pills: a pharmacy bottle of painkillers with a child-proof cap, and a blister strip next to it. The pivot is on the floor
    of the shelf, the label faces +X."""
    m = Model("SM_Pills", nice=True)
    # The bottle: brown-orange plastic, round shoulder, a neck with thread, the white cap with ridges.
    turned(m, "PillAmber", (0, 0, 0), [(0.0, 0.0), (2.3, 0.0), (2.45, 0.25), (2.5, 0.8), (2.5, 7.4), (2.35, 8.0), (1.9, 8.4), (1.8, 8.9)], sides=32)
    turned(m, "MedLabels", (0, 0, 0), [(2.53, 1.3), (2.53, 6.9)], sides=32, uv=MED["bottle"])
    turned(m, "WhitePaint", (0, 0, 0), [(0.0, 8.5), (2.25, 8.5), (2.35, 8.7), (2.35, 10.6), (2.2, 10.9), (0.0, 10.95)], sides=32)
    for i in range(36):
        a = i * TAU / 36
        m.box((math.cos(a) * 2.37, math.sin(a) * 2.37, 9.6), (0.12, 0.25, 1.6), "WhitePaint", turn=(0, 0, math.degrees(a)))
    # The blister strip, two rows of five, a few already pressed out.
    x, y = 1.0, 5.6
    m.box((x, y, 0.08), (4.6, 9.6, 0.16), "Chrome", turn=(0, 0, 12))
    flat(m, "MedLabels", (x, y, 0.17), 9.4, 4.4, MED["foil"])
    a = math.radians(12)
    for row in (-1, 1):
        for k in range(5):
            if (row, k) in ((1, 0), (-1, 1), (1, 1)):
                continue                                   # Used.
            px, py = row * 1.1, (k - 2) * 1.8
            px, py = x + px * math.cos(a) - py * math.sin(a), y + px * math.sin(a) + py * math.cos(a)
            m.cylinder((px, py, 0.32), 0.7, 0.32, "WhitePaint", sides=16, top_radius=0.55)
    m.collide((0.5, 2.8, 5.5), (8, 14, 11))
    m.export()


def medkit():
    """SM_Medkit: a hard first aid case lying flat, latches and handle at the front (+X). 26 deep, 36 wide, 11 tall."""
    m = Model("SM_Medkit", nice=True)
    deep, wide = 26, 36
    m.box((0, 0, 3.0), (deep, wide, 6.0), "MedkitGreen", bevel=1.4, steps=3)                 # The bottom half.
    m.box((0, 0, 6.2), (deep - 0.6, wide - 0.6, 0.5), "Rubber")                               # The seal between the halves.
    m.box((0, 0, 8.6), (deep + 0.3, wide + 0.3, 4.6), "MedkitGreen", bevel=1.6, steps=3)      # The lid.
    m.box((0, 0, 10.95), (deep - 5, wide - 5, 0.3), "MedkitGreen", bevel=0.2)                # A raised panel on the lid.
    flat(m, "MedLabels", (0, 0, 11.12), 17, 17, MED["lid"])
    picture(m, "MedLabels", (0, -wide / 2 - 0.2, 3.4), 16, 4.6, MED["side"], facing="-y")
    for y in (-11, 11):                                                                       # Two latches.
        m.box((deep / 2 + 0.5, y, 6.6), (1.2, 4.2, 4.4), "Plastic", bevel=0.4, steps=2)
        m.box((deep / 2 + 1.1, y, 7.6), (0.5, 3.0, 1.0), "Chrome", bevel=0.15)
    # The handle: two posts and a grip.
    for y in (-6.5, 6.5):
        m.box((deep / 2 + 0.6, y, 4.0), (1.4, 1.6, 2.4), "Plastic", bevel=0.3)
    m.loft([((deep / 2 + 1.0, -6.5, 4.0), 1.2, 1.2), ((deep / 2 + 2.6, -5.0, 3.6), 1.3, 1.3), ((deep / 2 + 2.9, 0, 3.5), 1.4, 1.4),
            ((deep / 2 + 2.6, 5.0, 3.6), 1.3, 1.3), ((deep / 2 + 1.0, 6.5, 4.0), 1.2, 1.2)], "Plastic", sides=12, square=2.5)
    for y in (-12, 0, 12):                                                                    # Hinges at the back.
        m.cylinder((-deep / 2 - 0.4, y, 6.3), 0.7, 5, "Plastic", axis="y", sides=12)
    m.collide((1, 0, 5.5), (deep + 6, wide + 1, 11))
    m.export()


def light_beam():
    """SM_LightBeam: the flashlight's visible cone. Tip at the pivot, 100 long along +X, 44 wide at the end, open at both ends.
    Texture v runs along it, so the material can fade it out. The guard scales it to the real length."""
    m = Model("SM_LightBeam")
    rings, sides = 12, 32

    def spot(u, v):
        x = 100 * v ** 1.0
        radius = 0.4 + 44 * v
        a = u * TAU
        return (x, math.cos(a) * radius, math.sin(a) * radius)
    sheet(m, "LightBeam", spot, sides, rings, lambda u, v: (u, 1 - v), closed=True)
    m.export()


def weapon_rack():
    """9.11: SM_WeaponRack, a steel rack on the wall with four pairs of hooks and a sign. Pivot at the bottom middle of its
    back, which touches the wall; it faces +X. 180 wide, hangs from 90 to 210 cm."""
    m = Model("SM_WeaponRack", nice=True)
    m.box((1.5, 0, 150), (3, 180, 120), "LockerGrey", bevel=0.6)                     # The back plate
    for z in (92, 208):
        m.box((3.5, 0, z), (4, 184, 4), "Trim", bevel=0.5)
    for i in range(48):                                                                 # Peg holes
        m.cylinder((3.05, -82 + (i % 12) * 15, 100 + (i // 12) * 30 + 15), 0.6, 0.2, "Void", axis="x", sides=8)
    for row in range(4):
        z = 106 + row * 27
        for y in (-45, 45):
            m.box((7, y, z), (8, 1.4, 1.4), "Metal")                                    # A hook
            m.box((10.6, y, z + 2), (1.2, 1.4, 4), "Metal")
            m.box((7, y, z), (1.6, 2.4, 2.4), "Rubber")
    m.box((3.4, 0, 214), (0.6, 70, 10), "Paper")
    m.text("ARMORY - SIGN OUT", (3.8, 0, 214), 5, "Void", depth=0.3)
    m.collide((4, 0, 150), (14, 180, 120))
    m.export()


def clipboard():
    """SM_Clipboard: the Supervisor's. The paper faces +X, the pivot is where his hand holds it (middle of the left edge)."""
    m = Model("SM_Clipboard", nice=True)
    m.box((0, 11.5, 0), (0.5, 23, 32), "WoodDark", bevel=0.2, steps=2)
    l, b, r, tp = LABEL["sheet"]
    sheet(m, "AmmoLabels", lambda u, v: (0.3, 11.5 - (u - 0.5) * 21, -1.5 + (v - 0.5) * 27.5), 1, 1, lambda u, v: (r - (r - l) * u, b + (tp - b) * v))
    for k in range(4):                                                  # More pages under the first one.
        m.box((0.27 - k * 0.012, 11.5 + k * 0.15, -1.5 - k * 0.2), (0.01, 21, 27.5), "Paper")
    m.box((0.55, 11.5, 13.2), (0.9, 9, 3.2), "Chrome", bevel=0.3, steps=2)   # The clip.
    m.cylinder((0.9, 11.5, 14.6), 0.5, 7, "Chrome", axis="y", sides=12)
    m.export()


def pen():
    """SM_Pen: a click pen, 14 long along +Z, the pivot between his fingers (4 cm from the tip)."""
    m = Model("SM_Pen", nice=True)
    m.cylinder((0, 0, 3.5), 0.55, 9, "Plastic", sides=16)
    m.cylinder((0, 0, -2.0), 0.55, 2, "Plastic", sides=16, top_radius=0.5)
    m.cylinder((0, 0, -3.6), 0.5, 1.2, "Chrome", sides=16, top_radius=0.12)
    m.cylinder((0, 0, 8.8), 0.35, 1.6, "Chrome", sides=12)               # The button he clicks.
    m.box((0.6, 0, 5.5), (0.3, 0.4, 5), "Chrome")                       # Pocket clip.
    m.export()


start()
pills()
medkit()
weapon_rack()
clipboard()
pen()
light_beam()
ammo_locker()
ammo_box()
meeting_table()
note()
ammo_can()
vending("SM_VendingMachine", False, 4)
vending("SM_VendingMachine_B", True, 6)
water_cooler()
office_chair()
filing_cabinet()
office_desk()
security_desk()
crt_monitor("SM_CRTMonitor", 0)
crt_monitor("SM_CRTMonitor_B", 1)
crt_monitor("SM_CRTMonitor_Broken", 1, broken=True)
keyboard()
phone()
mug()
trash_bin()
papers()
print("OFFICE OK")
