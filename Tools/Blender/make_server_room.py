"""Detailed models for the server room, and the lamp with pipes above a breaker box.

Run: blender -b --factory-startup --python-exit-code 1 -P Tools/Blender/make_server_room.py

A real rack is 42 "units" of 4.445 cm high. Every machine fills one or more units, so the script stacks them the same way.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ts_blender import Model, start

UNIT = 4.445
FRONT = 38.0            # X of the front of the machines.
WIDE = 45.0             # Between the rails.


def led(m, rng, y, z, chance_red=0.08):
    m.box((FRONT + 0.75, y, z), (0.3, 0.45, 0.45), "LightRed" if rng.random() < chance_red else "LightGreen")


def face(m, z, units, slot="PanelDark"):
    """The front of one machine, with the two ears that screw it to the rails."""
    tall = units * UNIT - 0.25
    m.box((FRONT - 0.4, 0, z), (2, WIDE - 0.4, tall), slot, bevel=0.15)
    for side in (-1, 1):
        m.box((FRONT - 0.2, side * (WIDE / 2 + 1.0), z), (0.5, 2.2, tall), slot)
        m.cylinder((FRONT + 0.2, side * (WIDE / 2 + 1.2), z), 0.35, 0.4, "Metal", axis="x", sides=6)


def handles(m, z, units):
    for side in (-1, 1):
        tall = units * UNIT * 0.55
        m.box((FRONT + 1.9, side * 20.6, z), (0.6, 0.8, tall), "Metal", bevel=0.15)
        for end in (-1, 1):
            m.box((FRONT + 1.1, side * 20.6, z + end * (tall / 2 - 0.3)), (1.6, 0.6, 0.6), "Metal")


def server(m, rng, z, units):
    face(m, z, units)
    handles(m, z, units)
    for i in range(24 if units == 1 else 22):                  # Air slots.
        m.box((FRONT + 0.62, -6 + i * 0.95, z), (0.1, 0.5, units * UNIT * 0.62), "Void")
    for i in range(3):
        led(m, rng, -18 + i * 1.1, z + units * 1.0)
    m.box((FRONT + 0.7, -13, z), (0.25, 5, 1.6), "Plastic", bevel=0.1)
    m.box((FRONT + 0.8, 18.0, z - 0.4), (0.15, 1.8, 1.0), "Paper")


def storage(m, rng, z):
    """Two units high, with twelve drives that you can pull out."""
    face(m, z, 2, "Plastic")
    for row in (-1, 1):
        for col in range(6):
            y = -17.6 + col * 7.05
            m.box((FRONT + 0.9, y, z + row * 2.05), (0.9, 6.7, 3.7), "PanelDark", bevel=0.2)
            m.box((FRONT + 1.5, y + 0.8, z + row * 2.05), (0.5, 4.2, 1.1), "Metal", bevel=0.12)
            for k in range(5):
                m.box((FRONT + 1.38, y - 1 + k * 0.9, z + row * 2.05 - 1.2), (0.1, 0.45, 0.6), "Void")
            m.box((FRONT + 1.45, y - 2.7, z + row * 2.05 + 1.0), (0.25, 0.4, 0.4), "LightGreen" if rng.random() < 0.85 else "LightRed")


def cable(m, start_point, end_point, sag, slot, radius=0.28):
    """A cable that leaves straight forward, hangs, and goes back in."""
    (x1, y1, z1), (x2, y2, z2) = start_point, end_point
    rings = []
    for i in range(9):
        t = i / 8
        out = math.sin(t * math.pi)
        rings.append(((x1 + (x2 - x1) * t + out * 3.4, y1 + (y2 - y1) * t, z1 + (z2 - z1) * t - out * sag), radius, radius))
    m.loft(rings, slot, sides=6)


def switch(m, rng, z, below):
    """A network switch, with cables to the patch panel under it."""
    face(m, z, 1, "Metal")
    face(m, z - UNIT, 1, "Plastic")
    for col in range(24):
        y = -17.2 + col * 1.5
        for height in (0.85, -0.85):
            m.box((FRONT + 0.68, y, z + height), (0.15, 1.1, 1.1), "Void")
            m.box((FRONT + 0.72, y, z - UNIT + height * 0.8), (0.15, 1.1, 1.0), "Void")
        led(m, rng, y, z + 1.75, 0.04)
        if rng.random() < 0.72:
            there = min(max(y + rng.uniform(-6, 6), -17), 17)
            cable(m, (FRONT + 0.6, y, z + rng.choice((0.85, -0.85))), (FRONT + 0.6, there, z - UNIT), rng.uniform(1, 6),
                  rng.choice(("CableBlue", "CableBlue", "CableYellow", "CableGrey", "CableGrey")))


def blank(m, rng, z, units):
    face(m, z, units)


def power(m, rng, z):
    """The big battery at the bottom."""
    face(m, z, 3, "Plastic")
    m.box((FRONT + 0.7, -9, z + 1.5), (0.4, 14, 5.5), "PanelDark", bevel=0.2)
    m.box((FRONT + 0.95, -9, z + 1.5), (0.1, 11, 3.6), "Screen")
    for i in range(14):
        m.box((FRONT + 0.65, 4 + i * 1.2, z), (0.1, 0.6, 8), "Void")


def rack(name, seed):
    rng = random.Random(seed)
    m = Model(name)
    for side in (-1, 1):
        m.box((-2, side * 29.4, 106), (84, 1.2, 204), "PanelDark", bevel=0.3)       # Side panels.
        for x in (39, -43):
            m.box((x, side * 28.0, 106), (4, 4, 206), "Metal", bevel=0.3)           # Posts.
        m.box((FRONT - 1.4, side * 24.4, 104), (1.2, 3.4, 190), "Metal")            # Rails with square holes.
        for i in range(84):
            m.box((FRONT - 0.75, side * 24.4, 10.5 + i * UNIT / 2), (0.15, 0.9, 0.9), "Void")
    m.box((-2, 0, 207), (86, 60, 6), "PanelDark", bevel=0.6)
    m.box((-2, 0, 4), (86, 60, 8), "PanelDark", bevel=0.6)
    m.box((-5, 0, 106), (78, 55, 194), "Void")                                      # Dark inside.
    for i in range(16):                                                             # Holes in the roof.
        m.box((-30 + i * 3.6, 0, 210.1), (1.6, 40, 0.2), "Void")
    for side in (-1, 1):
        for x in (32, -36):
            m.cylinder((x, side * 24, 0.5), 2.2, 1.2, "Rubber", sides=10)

    z = 10.0
    power(m, rng, z + 1.5 * UNIT)
    z += 3 * UNIT
    while z < 10 + 38 * UNIT:
        kind = rng.choices(("server1", "server2", "storage", "switch", "blank", "gap"), (4, 4, 4, 2.4, 1.2, 1.4))[0]
        units = {"server1": 1, "blank": rng.choice((1, 2)), "gap": rng.choice((1, 2))}.get(kind, 2)
        middle = z + units * UNIT / 2
        if kind.startswith("server"):
            server(m, rng, middle, units)
        elif kind == "storage":
            storage(m, rng, middle)
        elif kind == "switch":
            switch(m, rng, z + 1.5 * UNIT, z)
        elif kind == "blank":
            blank(m, rng, middle, units)
        z += units * UNIT
    # A bundle of cables up the side and out of the roof.
    for i in range(7):
        y, x = 25.6 + (i % 3) * 0.7, FRONT + 1.0 + (i // 3) * 0.7
        ring = [((x + math.sin(k * 0.9 + i) * 0.4, y + math.cos(k * 0.7 + i) * 0.4, 30 + k * 20), 0.32, 0.32) for k in range(9)]
        m.loft(ring, rng.choice(("CableBlue", "CableGrey", "CableGrey", "Plastic")), sides=6)
    m.collide((-1, 0, 105), (88, 60, 210))
    m.export()


def cable_tray():
    """A ladder of steel under the ceiling, full of cables. 200 long along Y, pivot on the ceiling."""
    rng = random.Random(5)
    m = Model("SM_CableTray_200")
    for side in (-1, 1):
        m.box((side * 20, 0, -38), (1.2, 200, 8), "Metal")
        for y in (-70, 70):
            m.cylinder((side * 20, y, -17), 0.5, 34, "Metal", sides=8)
    for i in range(8):
        m.box((0, -87.5 + i * 25, -41), (40, 3, 1.5), "Metal")
    for i in range(22):
        x, z = rng.uniform(-16, 16), -39 + rng.uniform(0, 4)
        radius = rng.choice((0.5, 0.6, 1.1))
        a, b = rng.uniform(0, 6), rng.uniform(0, 6)
        # Starts and ends at the same spot, so the pieces join up.
        rings = [((x + math.sin(a) * 0 + math.sin(k / 8 * math.pi) * math.sin(a) * 2.5, -100 + k * 25, z + math.sin(k / 8 * math.pi) * math.sin(b) * 1.2), radius, radius) for k in range(9)]
        m.loft(rings, rng.choice(("CableBlue", "CableGrey", "CableGrey", "Plastic", "Plastic", "CableYellow")), sides=6)
    m.export()


def panel_lamp():
    """Sits on top of the breaker box of BP_NightPanel. LightStatus turns green or red. Pivot: the middle of that box, on the wall."""
    m = Model("SM_PanelLamp")
    m.box((6, 0, 57), (9, 15, 9), "PanelDark", bevel=0.8)
    m.cylinder((15, 0, 57), 5.2, 9, "LightStatus", axis="x", sides=20, top_radius=4.2)
    m.cylinder((11.5, 0, 57), 6.2, 2.5, "Metal", axis="x", sides=20)
    for turn in (0, 90):                                                  # The cage around it.
        m.box((20.2, 0, 57), (0.5, 12, 0.6), "Metal", turn=(turn, 0, 0))
        for side in (-1, 1):
            y, z = (side * 5.8, 0) if turn == 0 else (0, side * 5.8)
            m.box((16, y, 57 + z), (9, 0.6, 0.6), "Metal")
    for side in (-1, 1):                                                  # Pipes to the ceiling. The box hangs at 140.
        m.cylinder((5, side * 23, 105), 2.2, 110, "Metal", sides=14)
        for z in (54, 100, 146):
            m.cylinder((5, side * 23, z), 3.2, 4, "Trim", sides=14)
            m.box((1.2, side * 23, z), (2.4, 10, 2.4), "Metal")
    m.box((4, 0, -66), (7, 40, 5), "Metal", bevel=0.4)                    # Cable duct to the floor.
    m.box((4, 0, -103), (6, 9, 74), "Metal", bevel=0.4)
    m.box((5, 0, -54), (5, 12, 8), "Metal", bevel=0.4)
    m.export()


start()
for i, letter in enumerate(("", "_B", "_C")):
    rack("SM_ServerRack" + letter, 8 + i * 31)
cable_tray()
panel_lamp()
print("SERVER ROOM OK")
