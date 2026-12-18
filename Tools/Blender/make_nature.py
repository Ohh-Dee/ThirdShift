"""Models for the arctic and the pine wood: hills, spruces, ice, a tent, a lantern, northern lights, and the falling snow and rain.

Run: blender -b --factory-startup --python-exit-code 1 -P Tools/Blender/make_nature.py
"""
import math
import os
import random
import sys

import bmesh
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import terrain
from ts_blender import TEXTURE_SIZE, Model, start


def sheet(m, slot, spot, columns, rows, picture=None):
    """A bent sheet. spot(u, v) gives the point for u and v from 0 to 1; picture(u, v) its place on the texture."""
    piece = bmesh.new()
    layer = piece.loops.layers.uv.new("Own")
    points = [[piece.verts.new(spot(c / columns, r / rows)) for c in range(columns + 1)] for r in range(rows + 1)]
    for r in range(rows):
        for c in range(columns):
            corners = ((r, c), (r, c + 1), (r + 1, c + 1), (r + 1, c))
            face = piece.faces.new([points[a][b] for a, b in corners])
            face.smooth = True
            for loop, (a, b) in zip(face.loops, corners):
                loop[layer].uv = (picture or (lambda u, v: (u, v)))(b / columns, a / rows)
    m.mesh(piece, [slot], uv="Own")


def ground(name, slot):
    m = Model("SM_Terrain_" + name)
    half, count = terrain.HALF, 140
    size = 2 * half
    sheet(m, slot, lambda u, v: (u * size - half, v * size - half, terrain.height(name, u * size - half, v * size - half)), count, count,
          lambda u, v: (u * size / TEXTURE_SIZE, v * size / TEXTURE_SIZE))
    m.export()


def spruce(name, seed, height, lowest, boughs, bark):
    """A trunk with rings of boughs. Every bough is one picture on a bent sheet with a fold along its stem."""
    rng = random.Random(seed)
    m = Model(name)
    radius = height / 62
    lean = [(rng.uniform(-9, 9), rng.uniform(-9, 9)) for _ in range(8)]

    def middle(z):
        s = min(max(z / height, 0), 1) * 6.99
        i = int(s)
        return [lean[i][k] * (1 - s + i) + lean[i + 1][k] * (s - i) if i else lean[1][k] * s for k in (0, 1)]
    m.loft([((*middle(z), z), radius * (1 - z / height) ** 0.8 * (1.45 if z < 0 else 1) + 0.6, radius * (1 - z / height) ** 0.8 * (1.45 if z < 0 else 1) + 0.6)
            for z in [-40, 12, 60] + [height * k / 9 for k in range(1, 9)] + [height * 0.985]], bark, sides=10)
    for _ in range(int(lowest / 24)):                                  # Dead stubs where the lowest boughs broke off.
        z, yaw, long = rng.uniform(70, lowest + 60), rng.uniform(0, 2 * math.pi), rng.uniform(15, 55)
        a = middle(z)
        tip = (a[0] + math.cos(yaw) * (radius + long), a[1] + math.sin(yaw) * (radius + long), z + rng.uniform(-12, 8))
        m.loft([((a[0], a[1], z), 1.7, 1.7), (tip, 0.4, 0.4)], bark, sides=5)
    z, turn = lowest, 0.0
    while z < height * 0.97:
        share = (z - lowest) / (height - lowest)
        reach = (height * 0.235 * (1 - share) ** 0.85 + 34) * min(1, 0.72 + share * 2)
        for k in range(6 if share < 0.8 else 5):
            yaw = turn + k * 2 * math.pi / 6 + rng.uniform(-0.28, 0.28)
            long = reach * rng.uniform(0.82, 1.15)
            wide = long * rng.uniform(0.80, 0.98)
            rise = math.radians(rng.uniform(-6, 8) + 34 * share ** 1.6 - 16 * (1 - share))       # Old boughs hang, young ones point up.
            sag, fold = rng.uniform(0.14, 0.26) * (1 - share * 0.8), rng.uniform(0.10, 0.22)
            base = Vector((*middle(z), z + rng.uniform(-14, 14)))
            out = Vector((math.cos(yaw), math.sin(yaw), 0))
            side = Vector((-math.sin(yaw), math.cos(yaw), 0))
            roll = rng.uniform(-0.22, 0.22)

            def spot(u, v):
                across = (u - 0.5) * wide
                drop = -sag * long * v * v * (1.6 - v * 0.75)
                return base + out * (v * long * math.cos(rise)) + side * across + Vector((0, 0, v * long * math.sin(rise) + drop - abs(across) * fold * (0.4 + v) + across * roll))
            sheet(m, boughs, spot, 2, 4)
        z += rng.uniform(30, 44) * (1 - 0.35 * share)
        turn += 0.55
    for k in range(3):                                                # The tip.
        yaw = k * math.pi / 3
        sheet(m, boughs, lambda u, v: (middle(height)[0] + math.cos(yaw) * (u - 0.5) * 46, middle(height)[1] + math.sin(yaw) * (u - 0.5) * 46, height * 0.94 + v * 95), 1, 2)
    m.collide((0, 0, height / 2), (radius * 1.8, radius * 1.8, height))
    m.export()


def drift(name, seed, wide, deep, tall):
    """Snow that the wind piled up against something. It lies on the ground without an edge."""
    rng = random.Random(seed)
    a, b = rng.uniform(0, 6), rng.uniform(0, 6)
    m = Model(name)

    def spot(u, v):
        x, y = (u - 0.5) * 2, (v - 0.5) * 2
        r = math.hypot(x, y) * (1 + 0.16 * math.sin(3 * math.atan2(y, x) + a) + 0.08 * math.sin(5 * math.atan2(y, x) + b))
        top = max(0.0, 1 - r * r) ** 1.4 * (1 + 0.5 * x)                 # The wind comes from one side, so one side is steep.
        return (x * deep / 2, y * wide / 2, top * tall - 5)
    sheet(m, "Snow", spot, 26, 26, lambda u, v: (u * deep / TEXTURE_SIZE, v * wide / TEXTURE_SIZE))
    m.export()


def tent():
    """A dome tent with bent poles and an open door on the +X side. One pole is broken, so the back sags."""
    m = Model("SM_Tent")
    radius, tall = 135.0, 128.0

    def dome(a, b, more=0.0):
        """a: around, b: 0 at the ground, 1 at the top."""
        r = (radius + more) * math.cos(b * math.pi / 2) ** 0.82
        between = 0.06 * math.cos(4 * a) * math.sin(b * math.pi)           # The cloth is pulled in between the four poles.
        z = (tall + more) * math.sin(b * math.pi / 2) ** 0.95
        r *= 1 + between
        hurt = max(0.0, math.cos(a - 2.6)) ** 3 * math.sin(b * math.pi * 0.8)
        return (math.cos(a) * r * (1 - 0.20 * hurt), math.sin(a) * r * (1 - 0.20 * hurt), z * (1 - 0.30 * hurt))
    door = 0.42
    for slot, more in (("TentCloth", 0.0), ("TentInside", -1.2)):
        sheet(m, slot, lambda u, v: dome(door + u * (2 * math.pi - 2 * door), v, more), 56, 16, lambda u, v: (u * 4.2, v * 1.0))
        sheet(m, slot, lambda u, v: dome(-door + u * 2 * door, 0.62 + 0.38 * v, more), 10, 6, lambda u, v: (u * 0.6, v * 0.4))
    # The flap hangs open next to the door.
    sheet(m, "TentCloth", lambda u, v: (lambda p: (p[0] + 4 + 16 * u * (1 - v), p[1] + 6 * u, p[2]))(dome(door + 0.02 + u * 0.35, v * 0.60, 2.5 + 3 * math.sin(u * 9))), 8, 8, lambda u, v: (u * 0.5, v * 0.6))
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        m.loft([(dome(a, b / 12, 1.4), 0.9, 0.9) for b in range(12)] + [((0, 0, tall * 0.985), 0.9, 0.9)], "Plastic", sides=6)
    sheet(m, "TentInside", lambda u, v: ((u - 0.5) * radius * 1.5, (v - 0.5) * radius * 1.5, 1.2 + 1.2 * math.sin(u * 17) * math.sin(v * 13)), 12, 12)
    m.loft([((-70, -35, 12), 24, 10), ((0, -32, 13), 30, 12), ((55, -36, 9), 27, 8)], "Fabric", sides=14, square=2.6)          # A sleeping bag.
    m.collide((-20, 0, 45), (190, 200, 90))
    m.export()


def lantern():
    m = Model("SM_Lantern")
    m.cylinder((0, 0, 2.5), 8, 5, "RedPaint", sides=24)
    m.cylinder((0, 0, 6.5), 6.5, 3, "Metal", sides=24)
    m.cylinder((0, 0, 14), 4.2, 12, "LightWarm", sides=20)
    m.cylinder((0, 0, 21.5), 7.5, 3, "RedPaint", sides=24, top_radius=5)
    m.cylinder((0, 0, 24), 3, 3, "Metal", sides=16)
    for k in range(4):
        a = k * math.pi / 2 + 0.4
        m.cylinder((math.cos(a) * 6, math.sin(a) * 6, 14), 0.35, 14, "Metal", sides=6)
    m.loft([((0, 7.5 * math.cos(t), 21 + 11 * math.sin(t)), 0.35, 0.35) for t in [k * math.pi / 10 for k in range(11)]], "Metal", sides=5)
    m.export()


def weather(name, slot, shells):
    """Round walls of falling snow around the camera. The near ones move faster over the screen, and that gives depth."""
    m = Model(name)
    for radius, repeats in shells:
        tall = 1400
        sheet(m, slot, lambda u, v: (math.cos(u * 2 * math.pi) * radius, math.sin(u * 2 * math.pi) * radius, (v - 0.5) * tall), 32, 1,
              lambda u, v: (u * repeats, v * repeats * tall / (2 * math.pi * radius)))
    m.export()


def weather_room(name, slot, shells, tall=300):
    """Snow that falls inside one shift room (8 x 8 m, 3 m high), never through its walls. The rings stand around the
    middle of the room, the widest one just inside the walls. Pivot on the floor in the middle."""
    m = Model(name)
    for radius, repeats in shells:
        sheet(m, slot, lambda u, v: (math.cos(u * 2 * math.pi) * radius, math.sin(u * 2 * math.pi) * radius, v * tall), 24, 1,
              lambda u, v: (u * repeats, v * repeats * tall / (2 * math.pi * radius)))
    m.export()


def oak_shadow():
    """SM_OakShadow: never seen, only its shadow. 10.10: the factory pack's oak (SM_OakTrees_01) is not Nanite, and 46 of them
    in the moonlight filled the shadow map's job queue ("[VSM] Non-Nanite Marking Job Queue overflow"). The oaks stop casting
    shadows and this Nanite stand-in, with the same size (13 m wide, 15.6 m high), casts them instead: a trunk, a few big
    branches, and a crown of many small balls, so the moonlight still comes through in spots."""
    rng = random.Random(31)
    m = Model("SM_OakShadow")
    m.cylinder((0, 0, 330), 45, 700, "Bark", sides=10, top_radius=28)
    for k in range(5):
        a = k * 72 + rng.uniform(-20, 20)
        x, y = math.cos(math.radians(a)) * 220, math.sin(math.radians(a)) * 220
        m.cylinder((x, y, 800), 16, 520, "Bark", sides=6, top_radius=8, turn=(0, -50, a))
    for _ in range(70):
        u, v, w = rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1)
        if u * u + v * v + w * w > 1:
            continue
        piece = bmesh.new()
        bmesh.ops.create_icosphere(piece, subdivisions=1, radius=rng.uniform(110, 190))
        bmesh.ops.translate(piece, verts=piece.verts, vec=Vector((u * 560, v * 560, 1050 + w * 420)))
        m.mesh(piece, ["Bark"])
    m.export()


def aurora():
    """Long curtains of northern light. Their pivot is below their middle, on the ground."""
    m = Model("SM_Aurora")
    rng = random.Random(5)
    for k in range(3):
        a, b, c = rng.uniform(0, 6), rng.uniform(0, 6), rng.uniform(-900, 900)

        def spot(u, v):
            x = (u - 0.5) * 17000
            bend = 750 * math.sin(u * 9 + a) + 330 * math.sin(u * 23 + b) + 120 * math.sin(u * 51 + a)
            return (k * 1500 + bend + v * 500, x, 3300 + k * 500 + 420 * math.sin(u * 5 + b) + v * (2600 + c))
        sheet(m, "Aurora", spot, 150, 4, lambda u, v: (u * 2 + k * 0.37, v))
    m.export()


start()
ground("Arctic", "Snow")
ground("Pines", "WetGround")
for letter, seed, height, lowest in (("A", 1, 1150, 285), ("B", 2, 900, 265), ("C", 3, 1400, 320), ("D", 4, 420, 35)):
    spruce("SM_Spruce_" + letter, seed, height, lowest + (45 if height > 800 else 0), "Spruce", "Bark")
    spruce("SM_SpruceSnow_" + letter, seed + 10, height, lowest, "SpruceSnow", "BarkSnow")
drift("SM_SnowDrift_A", 1, 420, 260, 75)
drift("SM_SnowDrift_B", 2, 240, 190, 48)
tent()
lantern()
aurora()
oak_shadow()
weather_room("SM_SnowfallRoom", "Snowfall", ((110, 5), (230, 8), (370, 12)))   # Many repeats = small flakes, not blobs.
weather("SM_Snowfall", "Snowfall", ((150, 3), (330, 5), (700, 7), (1400, 9)))
weather("SM_Rainfall", "Rainfall", ((120, 3), (240, 4), (420, 6), (800, 9)))   # 10.1: one more ring, near ones slower over the screen.
m = Model("SM_LakeIce")
m.box((0, 0, -2), (2900, 2400, 4), "Ice")
m.collide((0, 0, -10), (2900, 2400, 20))
m.export()
print("NATURE OK")
