"""The hills of the arctic and the pine wood, as a formula. No Unreal and no Blender in here, because both need it:
Blender makes the ground from it, and the level script asks how high the ground is where it puts a tree.
All numbers in cm, from the middle of the place.
"""
import math

HALF = 4200          # The ground reaches this far.
WALK = 3650          # The invisible wall. Behind it the ground climbs, so you never see the end of the world.

# exits: (x, y, yaw of the door). spawners: (x, y, enemy, most alive). flat: (x, y, radius) kept level for things that stand there.
PLACES = {
    "Arctic": dict(seed=3, exits=[(3000, 2500, 215), (-3100, 2300, -40), (2900, -2700, 140), (-2700, -3000, 50)],
                   spawners=[(1700, 1500, "BP_NightEnemy", 3), (-1900, 900, "BP_NightEnemy", 3), (400, -2400, "BP_NightEnemy", 3), (2600, -600, "BP_NightEnemy", 2), (-1000, 2700, "BP_NightEyeCarrier", 1)],
                   flat=[(1750, -1750, 620), (-900, 1500, 160)], lake=(-1950, -1350, 900)),
    "Pines": dict(seed=11, exits=[(3050, -2400, 140), (-2900, -2600, 45), (2500, 3000, -125), (-3150, 2100, -30)],
                  spawners=[(1800, -1300, "BP_NightEnemy", 3), (-1800, -1100, "BP_NightEnemy", 3), (300, 2500, "BP_NightEnemy", 3), (-2500, 600, "BP_NightMannequin", 1), (2700, 900, "BP_NightEyeCarrier", 1)],
                  flat=[(1300, 1500, 480), (-900, -1900, 160)], lake=None),
}
WAVES = ((62, 2700, 0.4, 1.1), (44, 1550, 2.1, 2.3), (30, 1900, 4.4, 0.2), (13, 620, 1.3, 5.1), (9, 430, 3.5, 3.9))     # height, length, direction, start


def _smooth(x, a, b):
    t = min(max((x - a) / (b - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)


def _hills(plan, x, y):
    return sum(h * math.sin(2 * math.pi / length * (x * math.cos(d + plan["seed"]) + y * math.sin(d + plan["seed"])) + s * plan["seed"])
               for h, length, d, s in WAVES)


def height(name, x, y):
    plan = PLACES[name]
    z = _hills(plan, x, y) * _smooth(math.hypot(x, y), 650, 1300)            # Level in the middle: the copy of the room stands there.
    for a, b, radius in [(a, b, 200) for a, b, _ in plan["exits"]] + [(a, b, 130) for a, b, _, _ in plan["spawners"]] + plan["flat"]:
        near = 1 - _smooth(math.hypot(x - a, y - b), radius, radius + 330)
        z += (_hills(plan, a, b) - z) * near
    if plan["lake"]:
        a, b, radius = plan["lake"]
        away = math.hypot(x - a, (y - b) * 1.25) * (1 + 0.10 * math.sin(3 * math.atan2(y - b, x - a)) + 0.06 * math.sin(7 * math.atan2(y - b, x - a)))
        z += (-75 - z) * (1 - _smooth(away, radius - 60, radius + 420))
    edge = max(abs(x), abs(y))
    rough = 1 + 0.35 * math.sin(x / 310 + 1) * math.sin(y / 270) + 0.2 * math.sin(x / 130) * math.sin(y / 170 + 2)
    return z + 640 * _smooth(edge, WALK - 120, HALF) * rough


LAKE_ICE = -62       # Height of the ice. The ground of the lake lies a little lower.
