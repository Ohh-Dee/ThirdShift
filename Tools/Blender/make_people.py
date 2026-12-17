"""Make the realistic people (the guard Jimbo, the zombies and the bosses) with MakeHuman, on Manny's skeleton.

Every body is a MakeHuman person with clothes from MakeHuman's CC0 packs. The script moves its joints to exactly where
Manny's are and gives it Manny's bones, so all animations for Manny work on it without any change.

It needs things that are not in the project (see SourceArt/ThirdParty/MakeHuman/LICENSE.txt for the links):
    blender -b --python-exit-code 1 -P Tools/Blender/make_people.py -- <folder with the unpacked packs> <manny.fbx> [names] [--preview folder]
The MPFB add-on must be installed in Blender. manny.fbx is Unreal's export of SKM_Manny_Simple.
Output: SourceArt/Generated/People/SK_<Name>.fbx and the pictures they use (T_P_<name>.png).
"""
import json
import math
import os
import re
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "SourceArt", "Generated", "People")
args = sys.argv[sys.argv.index("--") + 1:]
PREVIEW = None
if "--preview" in args:
    i = args.index("--preview")
    PREVIEW = args[i + 1]
    del args[i:i + 2]
PACKS, MANNY, ONLY = args[0], args[1], args[2:]

import addon_utils
addon_utils.enable("bl_ext.user_default.mpfb")
from bl_ext.user_default.mpfb.services.humanservice import HumanService

SIZE = 0.1085    # MakeHuman's units to metres. Set again for every person, so that the neck is as high as Manny's.
BELT = 1.033     # Height of the belt, in metres. Set together with SIZE.

BASE = {"gender": 1.0, "age": 0.6, "muscle": 0.6, "weight": 0.55, "proportions": 0.6, "height": 0.5, "cupsize": 0.5, "firmness": 0.5,
        "race": {"asian": 0.0, "caucasian": 1.0, "african": 0.0}}

# face: targets from MPFB's own list. head False = cut off, something else goes there.
PEOPLE = {
    "Jimbo": dict(macro=dict(age=0.58, muscle=0.62, weight=0.62), skin="middleage_caucasian_male", hair="short02", suit=["male_casualsuit01", "shoes03"], guard=True),
    "ZombieA": dict(macro=dict(age=0.7, muscle=0.35, weight=0.35), skin="old_caucasian_male", hair="short01", suit=["male_casualsuit03", "shoes01"]),
    "ZombieB": dict(macro=dict(age=0.62, muscle=0.5, weight=0.75), skin="middleage_caucasian_male", hair=None, suit=["male_worksuit01", "toigo_ankle_boots_male"]),
    "ZombieC": dict(macro=dict(age=0.5, muscle=0.5, weight=0.4), skin="middleage_african_male", hair="short04", suit=["male_casualsuit06", "shoes05"]),
    "Suit": dict(macro=dict(age=0.8, muscle=0.5, weight=0.4), skin="old_caucasian_male", hair=None, suit=["male_elegantsuit01", "shoes03"]),
    "SuitHeadless": dict(macro=dict(age=0.8, muscle=0.5, weight=0.4), skin="old_caucasian_male", hair=None, suit=["male_elegantsuit01", "shoes03"], head=False),
    "CoatHeadless": dict(macro=dict(age=0.6, muscle=0.45, weight=0.5), skin="middleage_caucasian_male", hair=None, suit=["male_casualsuit05", "shoes04"], head=False),
}

FINGERS = ("thumb", "index", "middle", "ring", "pinky")


def find(name, extension):
    for folder, _, files in os.walk(PACKS):
        if os.path.basename(folder) == name:
            for f in sorted(files):
                if f.endswith(extension):
                    return os.path.join(folder, f)
    raise RuntimeError("not in the packs: %s (%s)" % (name, extension))


# --- Pictures ---

pictures = {}


def picture(source, role, biggest=2048):
    """Copy a texture into the project, made smaller if needed. Returns its name there."""
    name = "T_P_" + re.sub(r"\W+", "_", os.path.splitext(os.path.basename(source))[0])
    if name not in pictures:
        image = bpy.data.images.load(source, check_existing=True)
        w, h = image.size
        if max(w, h) > biggest:
            image.scale(w * biggest // max(w, h), h * biggest // max(w, h))
        image.filepath_raw = os.path.join(OUT, name + ".png")
        image.file_format = "PNG"
        image.save()
        pictures[name] = role
    return name


def biggest(slot, role):
    """Faces and clothes are seen up close. The rest gets smaller pictures, because the project is on GitHub."""
    return 1024 if role == "aomapTexture" or slot.startswith(("Hair", "Brows", "Lashes", "Teeth", "Eyes", "Cloth_shoes", "Cloth_boots")) else 2048


def looks(folder_name, extension=".mhmat"):
    """The textures that MakeHuman's material file names."""
    path = find(folder_name, extension)
    found = {}
    for line in open(path, encoding="utf-8", errors="ignore"):
        part = line.strip().split(None, 1)
        if len(part) == 2 and part[0] in ("diffuseTexture", "normalmapTexture", "aomapTexture", "bumpmapTexture"):
            file = os.path.join(os.path.dirname(path), os.path.basename(part[1]))
            if os.path.exists(file):
                found[part[0]] = file
    return found


# --- Geometry ---

class Part:
    """Plain numbers: points, faces, UVs per corner, weights per bone. Easier to bend than Blender objects."""
    def __init__(self, slot, points, faces, uvs, weights):
        self.slot, self.points, self.faces, self.uvs, self.weights = slot, points, faces, uvs, weights


def read(obj, slot):
    """What you see of an object (modifiers applied), as a Part."""
    for modifier in obj.modifiers:
        if modifier.type in ("ARMATURE", "SUBSURF"):
            modifier.show_viewport = False
    evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    points = np.array([obj.matrix_world @ v.co for v in mesh.vertices], dtype=float)
    faces = [list(p.vertices) for p in mesh.polygons]
    layer = mesh.uv_layers.active.data
    uvs = [[tuple(layer[i].uv) for i in p.loop_indices] for p in mesh.polygons]
    names = [g.name for g in obj.vertex_groups]
    weights = {}
    for v in mesh.vertices:
        for g in v.groups:
            if g.weight > 0.0 and g.group < len(names):
                weights.setdefault(names[g.group], np.zeros(len(points)))[v.index] = g.weight
    evaluated.to_mesh_clear()
    return Part(slot, points, faces, uvs, weights)


def unit(v):
    return v / max(np.linalg.norm(v), 1e-9)


def turn(a, b):
    """The smallest rotation from direction a to direction b."""
    return np.array(Vector(a).rotation_difference(Vector(b)).to_matrix())


class Bend:
    """Moves points by one bone: turn, stretch along the bone, scale across it."""
    def __init__(self, start, goal, rotation=None, along=None, stretch=None, across=None):
        stretch, across = stretch or SIZE, across or SIZE
        self.start, self.goal = np.array(start), np.array(goal)
        scale = np.eye(3) * across
        if along is not None:
            d = unit(np.array(along))[:, None]
            scale = scale + (stretch - across) * (d @ d.T)
        self.matrix = (np.eye(3) if rotation is None else rotation) @ scale

    def __call__(self, points):
        return (points - self.start) @ self.matrix.T + self.goal


def bends(human, manny):
    """One Bend for every bone of MakeHuman's skeleton. human and manny: joint name -> position."""
    h, m = human, manny
    spine = [m[n] for n in ("pelvis", "spine_01", "spine_02", "spine_03", "spine_04", "spine_05", "neck_01", "neck_02", "head")]

    def depth(z):
        return np.interp(z, [p[2] for p in spine], [p[1] for p in spine])
    made = {}
    for bone in ("Root", "pelvis", "spine_01", "spine_02", "spine_03", "neck_01", "head"):
        z = h[bone][2] * SIZE
        # The body keeps its own posture, only a third of Manny's lean. The bones do not have to be in its middle.
        made[bone] = Bend(h[bone], (0, h[bone][1] * SIZE + (depth(z) - h[bone][1] * SIZE) * 0.35 if bone != "Root" else 0, z))
    for s in "lr":
        def j(n):
            return n + "_" + s
        made[j("clavicle")] = Bend(h[j("upperarm")], m[j("upperarm")])
        chains = ((("upperarm", "lowerarm"), ("lowerarm", "hand")), (("thigh", "calf"), ("calf", "foot"), ("foot", "ball")))
        for chain in chains:
            for a, b in chain:
                hd, md = h[j(b)] - h[j(a)], m[j(b)] - m[j(a)]
                made[j(a)] = Bend(h[j(a)], m[j(a)], turn(hd, md), hd, np.linalg.norm(md) / np.linalg.norm(hd))
        # Shoes must stay flat on the floor: the foot only moves and turns around the vertical axis.
        hd, md = (h[j("ball")] - h[j("foot")]) * (1, 1, 0), (m[j("ball")] - m[j("foot")]) * (1, 1, 0)
        flat = turn(hd, md)
        made[j("foot")] = Bend(h[j("foot")] * (1, 1, 0), m[j("foot")] * (1, 1, 0), flat)
        made[j("ball")] = made[j("foot")]

        def palm(p):
            """The directions of a hand: to the fingers, and from the little finger to the index finger."""
            x = unit(p[j("middle_01")] - p[j("hand")])
            z = unit(np.cross(x, p[j("index_01")] - p[j("pinky_01")]))
            return np.stack([x, np.cross(z, x), z], axis=1)
        hand = palm(m) @ palm(h).T
        reach = np.linalg.norm(m[j("middle_01")] - m[j("hand")]) / np.linalg.norm(h[j("middle_01")] - h[j("hand")])
        made[j("hand")] = Bend(h[j("hand")], m[j("hand")], hand, h[j("middle_01")] - h[j("hand")], reach)
        for finger in FINGERS:
            rotation = hand
            for i in (1, 2, 3):
                a, b = "%s_%02d_%s" % (finger, i, s), "%s_%02d_%s" % (finger, i + 1, s)
                stretch, along = SIZE, None
                if i < 3:
                    along, md = h[b] - h[a], m[b] - m[a]
                    rotation = turn(rotation @ unit(along), unit(md)) @ rotation
                    stretch = np.linalg.norm(md) / np.linalg.norm(along)
                made[a] = Bend(h[a], m[a], rotation, along, stretch)
    return made


def ramp(values, centers):
    """Share each value between the two nearest centers. Returns one column per center."""
    out = np.zeros((len(values), len(centers)))
    for i in range(len(centers)):
        peak = np.zeros(len(centers))
        peak[i] = 1.0
        out[:, i] = np.interp(values, centers, peak)
    return out


def fit(part, made, manny):
    """Bend the part to Manny's pose, and change its weights to Manny's bones."""
    known = {b: w for b, w in part.weights.items() if b in made}
    if not known:
        known = {"head": np.ones(len(part.points))}
    total = sum(known.values())
    loose = total < 1e-4
    if loose.any():
        known["head" if part.points[loose][:, 2].mean() * SIZE > 1.5 else "pelvis"] = known.get("pelvis", np.zeros(len(total))) + loose
        total = total + loose
    known = {b: w / total for b, w in known.items()}
    points = sum(w[:, None] * made[b](part.points) for b, w in known.items())

    new = {}

    def give(bone, w):
        new[bone] = new.get(bone, 0) + w
    torso = np.zeros(len(points))
    neck = np.zeros(len(points))
    for bone, w in known.items():
        if bone in ("pelvis", "spine_01", "spine_02", "spine_03", "Root"):
            torso = torso + w
        elif bone == "neck_01":
            neck = neck + w
        elif bone[:-2] in ("upperarm", "lowerarm", "thigh", "calf"):
            # Manny's twist bones spread the turning of a wrist or a hip over the whole limb, so the sleeve does not wring.
            limb, side = bone[:-2], bone[-2:]
            end = {"upperarm": "lowerarm", "lowerarm": "hand", "thigh": "calf", "calf": "foot"}[limb] + side
            a, b = manny[bone], manny[end]
            t = np.clip((points - a) @ (b - a) / np.dot(b - a, b - a), 0, 1)
            twists = [limb + "_twist_01" + side, limb + "_twist_02" + side]
            places = [np.clip((manny[n] - a) @ (b - a) / np.dot(b - a, b - a), 0.02, 0.98) for n in twists]
            order = np.argsort(places)
            share = ramp(t, [0.0] + [places[i] for i in order])
            give(bone, w * share[:, 0])
            for column, i in enumerate(order):
                give(twists[i], w * share[:, column + 1])
        else:
            give(bone, w)
    chain = ["pelvis", "spine_01", "spine_02", "spine_03", "spine_04", "spine_05"]
    tops = [manny[n][2] for n in chain] + [manny["neck_01"][2]]
    share = ramp(points[:, 2], [(tops[i] + tops[i + 1]) / 2 for i in range(6)])
    for i, bone in enumerate(chain):
        give(bone, torso * share[:, i])
    a, b, c = (manny[n][2] for n in ("neck_01", "neck_02", "head"))
    share = ramp(points[:, 2], [(a + b) / 2, (b + c) / 2])
    give("neck_01", neck * share[:, 0])
    give("neck_02", neck * share[:, 1])

    # The graphics card takes 4 bones per point well. Keep the strongest, make the sum 1.
    names = sorted(new)
    table = np.stack([new[n] for n in names], axis=1)
    weakest = np.sort(table, axis=1)[:, -4][:, None] if table.shape[1] > 4 else 0
    table = np.where(table >= np.maximum(weakest, 0.004), table, 0)
    table = table / table.sum(axis=1, keepdims=True)
    return Part(part.slot, points, part.faces, part.uvs, {n: table[:, i] for i, n in enumerate(names) if table[:, i].any()})


def keep(part, wanted):
    """Only the faces whose points are all wanted."""
    faces = [i for i, f in enumerate(part.faces) if all(wanted[v] for v in f)]
    used = sorted({v for i in faces for v in part.faces[i]})
    number = {v: i for i, v in enumerate(used)}
    return Part(part.slot, part.points[used], [[number[v] for v in part.faces[i]] for i in faces], [part.uvs[i] for i in faces],
                {b: w[used] for b, w in part.weights.items()})


def only_used(part):
    """Drop the points that no face uses."""
    used = np.zeros(len(part.points), dtype=bool)
    used[[v for f in part.faces for v in f]] = True
    return keep(part, used)


def tree(*parts):
    points, faces = [], []
    for part in parts:
        faces += [[v + len(points) for v in f] for f in part.faces]
        points += [Vector(p) for p in part.points]
    return BVHTree.FromPolygons(points, faces)


def grid(slot, function, columns, rows, closed=False):
    """A sheet: function(u, v) gives a point, u and v run from 0 to 1. closed: the last column meets the first."""
    points, faces, uvs = [], [], []
    wide = columns if closed else columns + 1
    for r in range(rows + 1):
        for c in range(wide):
            points.append(function(c / columns, r / rows))
    for r in range(rows):
        for c in range(columns):
            faces.append([r * wide + c, r * wide + (c + 1) % wide, (r + 1) * wide + (c + 1) % wide, (r + 1) * wide + c])
            uvs.append([(c / columns, r / rows), ((c + 1) / columns, r / rows), ((c + 1) / columns, (r + 1) / rows), (c / columns, (r + 1) / rows)])
    return Part(slot, np.array(points, dtype=float), faces, uvs, {})


def tied(part, bone):
    part.weights = {bone: np.ones(len(part.points))}
    return part


def like(part, cloth):
    """Take the weights of the nearest points of the cloth, so a patch moves along with it."""
    nearest = [int(np.argmin(((cloth.points - p) ** 2).sum(axis=1))) for p in part.points]
    part.weights = {b: w[nearest] for b, w in cloth.weights.items()}
    return part


def rounded_box(slot, center, size, axes, round_by=0.25, steps=10):
    """A soft box (a pouch, a radio). axes: the three directions as columns."""
    def point(u, v):
        a, b = u * 2 * math.pi, (v - 0.5) * math.pi
        d = np.array([math.cos(b) * math.cos(a), math.cos(b) * math.sin(a), math.sin(b)])
        d = np.sign(d) * np.abs(d) ** round_by      # A ball with its sides pressed flat.
        return np.array(center) + axes @ (d * np.array(size) / 2)
    return grid(slot, point, steps * 4, steps * 2, closed=True)


# --- The guard's gear ---

def patch(slot, cloth_tree, cloth, center, right, up, width, height, lift=0.0025):
    """A rectangle pressed onto the clothes. center is in the air in front of the spot, looking along right x up."""
    right, up = unit(np.array(right, dtype=float)), unit(np.array(up, dtype=float))
    inward = -np.cross(right, up)

    def point(u, v):
        start = np.array(center) + right * (u - 0.5) * width + up * (v - 0.5) * height
        hit, _, _, distance = cloth_tree.ray_cast(Vector(start), Vector(inward), 0.5)
        return np.array(hit) - inward * lift if hit else np.array([np.nan] * 3)
    made = grid(slot, point, 16, 10)
    bad = np.isnan(made.points).any(axis=1)
    if bad.any():
        raise RuntimeError("the patch %s hangs over the edge of the clothes" % slot)
    # Smooth it: embroidery is stiffer than the folds under it.
    flat = (made.points * inward).sum(axis=1)
    uu = np.array([[1, c, r, c * c, r * r, c * r, c ** 3, r ** 3] for r in np.linspace(-1, 1, 11) for c in np.linspace(-1, 1, 17)])
    curve = uu @ np.linalg.lstsq(uu, flat, rcond=None)[0]
    curve += (flat - curve).min()                       # Never below the cloth.
    made.points += np.outer(curve - flat, inward)
    return like(made, cloth)


def cap(skin, eyes):
    """A cap that follows the shape of his own head."""
    brow = eyes.points[:, 2].mean() + 0.036
    head = skin.points[skin.points[:, 2] > brow]
    middle = np.array([0.0, (head[:, 1].min() + head[:, 1].max()) / 2, brow])
    bvh = tree(skin)

    def shell(direction):
        hit = bvh.ray_cast(Vector(middle + direction * 0.4), Vector(-direction), 0.4)
        return hit[3] and 0.4 - hit[3] or 0.09
    columns, rows = 64, 18
    table = np.zeros((rows + 1, columns))
    for r in range(rows + 1):
        for c in range(columns):
            a, b = c / columns * 2 * math.pi, r / rows * math.pi / 2
            d = np.array([math.cos(b) * math.sin(a), -math.cos(b) * math.cos(a), math.sin(b)])
            table[r, c] = shell(unit(d))
    for _ in range(12):                                  # Cloth does not follow every bump.
        table = np.maximum(table, (np.roll(table, 1, 1) + np.roll(table, -1, 1) + np.vstack([table[:1], table[:-1]]) + np.vstack([table[1:], table[-1:]])) / 4)

    def low(a):
        """The edge: straight over the eyebrows, a little lower at the back."""
        return 0.018 - 0.026 * (1 - math.cos(a)) / 2

    def crown(u, v, lift):
        a = u * 2 * math.pi
        b = v * math.pi / 2
        row = v * rows
        r0, c0 = min(int(row), rows - 1), int(u * columns) % columns
        share, c1 = u * columns - int(u * columns), (c0 + 1) % columns
        ring = table[:, c0] * (1 - share) + table[:, c1] * share
        radius = ring[r0] * (1 - row + r0) + ring[r0 + 1] * (row - r0) + lift
        radius += 0.010 * math.sin(math.pi * min(v * 1.25, 1)) * (0.55 + 0.45 * math.cos(a))   # Stiffer and higher in front.
        p = middle + radius * np.array([math.cos(b) * math.sin(a), -math.cos(b) * math.cos(a), math.sin(b)])
        p[2] += low(a) * (1 - v) ** 1.5
        return p
    outside = grid("Cap", lambda u, v: crown(u, v, 0.011), columns, rows, closed=True)
    inside = grid("Cap", lambda u, v: crown(u, 0.25 * (1 - v), 0.011 - 0.004 * min(1, v * 6)), columns, 4, closed=True)   # The folded edge.

    def brim(u, v, under):
        a = (u - 0.5) * 2 * math.radians(74)
        edge = crown((a / (2 * math.pi)) % 1.0, 0.0, 0.009)
        reach = 0.068 * math.cos(a * 90 / 74) ** 0.75 if abs(u - 0.5) < 0.499 else 0.0
        p = edge + np.array([0.12 * math.sin(a), -1.0, 0.0]) * reach * v
        p[2] += -0.30 * reach * v - 1.7 * (p[0] ** 2) * min(1, v * 2) - (0.003 if under else 0.0) * math.sin(math.pi * (0.1 + 0.8 * v))
        return p
    top = grid("Cap", lambda u, v: brim(u, 1 - v, False), 40, 10)
    bottom = grid("Cap", lambda u, v: brim(u, v, True), 40, 10)
    button = rounded_box("Cap", crown(0, 1, 0.012), (0.013, 0.013, 0.007), np.eye(3), 1.0, 4)
    made = [tied(p, "head") for p in (outside, inside, top, bottom, button)]
    front = patch("Patch_Cap", tree(outside), outside, (0, middle[1] - 0.25, middle[2] + 0.050), (1, 0, 0), (0, 0, 1), 0.085, 0.032, 0.0015)
    return made + [tied(front, "head")], middle, crown


def tuck_hair(hair, middle, crown):
    """Press the hair that would stick out through the cap."""
    for i, p in enumerate(hair.points):
        d = p - middle
        radius = np.linalg.norm(d)
        a, v = math.atan2(d[0], -d[1]), math.asin(np.clip(d[2] / radius, -1, 1)) / (math.pi / 2)
        edge = crown((a / (2 * math.pi)) % 1.0, 0.0, 0.0)
        if p[2] > edge[2] - 0.004:
            most = np.linalg.norm(crown((a / (2 * math.pi)) % 1.0, max(v, 0.0), 0.004) - middle)
            hair.points[i] = middle + d / radius * min(radius, most)
    return hair


def gear(cloth, skin):
    """Belt with pouches and a radio, and everything that says he is a guard."""
    bvh = tree(cloth)
    waist = np.array([0.0, np.median(cloth.points[np.abs(cloth.points[:, 2] - BELT) < 0.02][:, 1]), BELT])
    around = 72
    radii = []
    for c in range(around):
        a = c / around * 2 * math.pi
        d = np.array([math.sin(a), -math.cos(a), 0])
        reach = []
        for dz in (-0.02, 0.0, 0.02):
            hit = bvh.ray_cast(Vector(waist + d * 0.32 + (0, 0, dz)), Vector(-d), 0.32)    # Too close for the hands to be in the way.
            if hit[3]:
                reach.append(0.32 - hit[3])
        radii.append(max(reach) if reach else 0.15)
    radii = np.array(radii)
    for _ in range(6):
        radii = np.maximum(radii, (np.roll(radii, 1) + np.roll(radii, -1)) / 2)

    def at(a, out, z):
        r = np.interp((a / (2 * math.pi) % 1.0) * around, range(around + 1), list(radii) + [radii[0]])
        return waist + np.array([math.sin(a), -math.cos(a), 0]) * (r + out) + (0, 0, z)
    profile = [(0.000, -0.024), (0.006, -0.025), (0.008, -0.022), (0.0085, 0.0), (0.008, 0.022), (0.006, 0.025), (0.000, 0.024)]

    def belt(u, v):
        i = v * (len(profile) - 1)
        out, z = (np.interp(i, range(len(profile)), [p[k] for p in profile]) for k in (0, 1))
        return at(u * 2 * math.pi, out + 0.001, z)
    made = [grid("Leather", belt, around, 12, closed=True)]

    def box(slot, degrees, size, z=0.0, round_by=0.3):
        a = math.radians(degrees)
        away = np.array([math.sin(a), -math.cos(a), 0])
        axes = np.stack([np.array([math.cos(a), math.sin(a), 0]), away, np.array([0, 0, 1.0])], axis=1)
        made.append(rounded_box(slot, at(a, 0.007 + size[1] / 2, z), size, axes, round_by))
    box("Metal", 0, (0.058, 0.008, 0.044), 0, 0.2)                       # Buckle. 0 is in front, 90 his left.
    box("Leather", 0, (0.040, 0.010, 0.026), 0, 0.2)
    for degrees in (-38, -52):
        box("Leather", degrees, (0.034, 0.026, 0.085), -0.012)           # Magazines.
        box("Metal", degrees, (0.010, 0.030, 0.010), 0.008, 0.9)
    box("Leather", 150, (0.085, 0.034, 0.075), -0.010)                   # Handcuffs.
    box("Leather", 205, (0.070, 0.032, 0.090), -0.014)
    box("Plastic", 72, (0.058, 0.034, 0.130), 0.010, 0.2)                # Radio, with its antenna.
    box("Plastic", 66, (0.011, 0.011, 0.150), 0.130, 0.5)
    for part in made:
        tied(part, "pelvis")

    # The speaker of the radio, clipped to his left shoulder.
    hit = bvh.ray_cast(Vector((0.105, -0.5, 1.425)), Vector((0, 1, 0)), 1.0)[0]
    tilt = np.array(Matrix.Rotation(math.radians(-24), 3, "X"))
    speaker = rounded_box("Plastic", np.array(hit) + (0, -0.012, 0.004), (0.046, 0.026, 0.064), tilt, 0.25)
    made.append(tied(speaker, "spine_05"))

    made.append(patch("Patch_Back", bvh, cloth, (0, 0.5, 1.365), (-1, 0, 0), (0, 0, 1), 0.27, 0.068))
    made.append(patch("Patch_Badge", bvh, cloth, (0.085, -0.5, 1.315), (1, 0, 0), (0, 0, 1), 0.058, 0.070, 0.004))
    made.append(patch("Patch_Name", bvh, cloth, (-0.088, -0.5, 1.325), (1, 0, 0), (0, 0, 1), 0.080, 0.022, 0.004))
    for side in (1, -1):
        # On the sleeve, just under the shoulder, at a right angle to the arm.
        arm = unit(manny["lowerarm_l"] * (side, 1, 1) - manny["upperarm_l"] * (side, 1, 1))
        spot = manny["upperarm_l"] * (side, 1, 1) + arm * 0.075
        out = unit(np.cross(np.array([0, 1.0, 0]), arm) * side)
        out = out if out[0] * side > 0 else -out
        made.append(patch("Patch_Sleeve", bvh, cloth, spot + out * 0.3, np.cross(-arm, out), -arm, 0.062, 0.072, 0.0025))
    return made


# --- Putting a person together ---

def slim_neck(skin, cloth):
    """Make the neck a little thinner where the collar lies on it. Otherwise the skin pokes through."""
    bvh = tree(cloth)
    zone = np.flatnonzero((np.abs(skin.points[:, 0]) < 0.12) & (skin.points[:, 2] > manny["neck_01"][2] - 0.06) & (skin.points[:, 2] < manny["head"][2] + 0.02))
    middle_y = skin.points[zone][:, 1].mean()
    away = np.zeros(len(skin.points))
    for v in zone:
        distance = bvh.find_nearest(Vector(skin.points[v]), 0.035)[3]
        if distance is not None:
            away[v] = 0.013 * (1 - np.clip((distance - 0.012) / 0.023, 0, 1))
    neighbours = [set() for _ in skin.points]
    for f in skin.faces:
        for i, v in enumerate(f):
            neighbours[v].add(f[i - 1])
            neighbours[f[i - 1]].add(v)
    for _ in range(4):                                   # Soft, without a step in the skin.
        away = np.array([0.5 * away[v] + 0.5 * np.mean([away[n] for n in neighbours[v]]) if neighbours[v] else 0 for v in range(len(away))])
    outward = skin.points[:, :2] - (0, middle_y)
    skin.points[:, :2] -= outward / np.maximum(np.linalg.norm(outward, axis=1), 1e-6)[:, None] * away[:, None]


def person(name, plan):
    for obj in [o for o in bpy.data.objects if o not in keepers]:
        bpy.data.objects.remove(obj, do_unlink=True)
    for material in list(bpy.data.materials):
        bpy.data.materials.remove(material)          # Or the next "Skin" would be called "Skin.001".
    macro = dict(BASE, **plan["macro"])
    body = HumanService.create_human(scale=1.0, macro_detail_dict=macro)
    rig = HumanService.add_builtin_rig(body, "game_engine")
    joints = {b.name: np.array(rig.matrix_world @ b.head_local) for b in rig.data.bones}
    global SIZE, BELT
    SIZE = manny["neck_01"][2] / joints["neck_01"][2]
    BELT = 9.52 * SIZE

    worn = []
    eye = os.path.join(os.path.dirname(os.path.dirname(find("high-poly", ".mhclo"))), "materials", "brown_eye.png")
    surfaces = {"Skin": looks(plan["skin"]), "Eyes": {"diffuseTexture": eye}}
    for folder in plan["suit"]:
        worn.append((HumanService.add_mhclo_asset(find(folder, ".mhclo"), body, "Clothes", subdiv_levels=0), "Cloth_" + folder))
        surfaces["Cloth_" + folder] = looks(folder)
    if plan.get("head", True):
        for folder, slot in (("high-poly", "Eyes"), ("eyebrow001", "Brows"), ("eyelashes01", "Lashes"), ("teeth_base", "Teeth"), (plan["hair"], "Hair")):
            if folder:
                worn.append((HumanService.add_mhclo_asset(find(folder, ".mhclo"), body, "Clothes", subdiv_levels=0), slot))
                if slot != "Eyes":
                    surfaces[slot] = looks(folder)
    bpy.context.view_layer.update()

    # His height depends on the numbers above, but his shoulders must end up at Manny's.
    made = bends(joints, manny)
    parts = {slot: fit(read(obj, slot), made, manny) for obj, slot in [(body, "Skin")] + worn}
    skin = parts["Skin"]
    slim_neck(skin, parts["Cloth_" + plan["suit"][0]])
    if not plan.get("head", True):
        parts["Skin"] = keep(skin, skin.points[:, 2] < manny["neck_02"][2] + 0.01)
    # Soles on the floor.
    lowest = min(p.points[:, 2].min() for p in parts.values())
    for part in parts.values():
        feet = sum(w for b, w in part.weights.items() if b.startswith(("foot", "ball")))
        part.points[:, 2] -= lowest * feet
    for slot, part in parts.items():
        if slot.startswith("Cloth_shoes") or "boots" in slot:
            for side in (1, -1):                         # What is inside the trouser leg must stay inside.
                above = (part.points[:, 2] > 0.085) & (part.points[:, 0] * side > 0)
                if above.any():
                    middle = part.points[above][:, :2].mean(axis=0)
                    squeeze = np.interp(part.points[above][:, 2], [0.085, 0.13], [1.0, 0.75])[:, None]
                    part.points[above, :2] = middle + (part.points[above][:, :2] - middle) * squeeze
    everything = list(parts.values())
    if plan.get("guard"):
        cloth = parts["Cloth_" + plan["suit"][0]]
        hat, middle, crown = cap(skin, parts["Eyes"])
        tuck_hair(parts["Hair"], middle, crown)
        everything += hat + gear(cloth, skin)
        # Shirt and trousers are one piece with one picture. As two materials they can have two colors.
        low = cloth.points[:, 2] < BELT
        everything.remove(cloth)
        trousers = [all(low[v] for v in f) for f in cloth.faces]
        for slot, wanted in (("Trousers", True), ("Shirt", False)):
            chosen = [i for i, t in enumerate(trousers) if t == wanted]
            everything.append(Part(slot, cloth.points, [cloth.faces[i] for i in chosen], [cloth.uvs[i] for i in chosen], cloth.weights))
            surfaces[slot] = surfaces["Cloth_" + plan["suit"][0]]
        everything[-2:] = [only_used(p) for p in everything[-2:]]
        del surfaces["Cloth_" + plan["suit"][0]]

    build(name, everything, surfaces)
    print("PERSON %s: %d points, %d faces, height %.3f, slots %s" % (
        name, sum(len(p.points) for p in everything), sum(len(p.faces) for p in everything), max(p.points[:, 2].max() for p in everything),
        sorted({p.slot for p in everything})))
    return surfaces


def build(name, parts, surfaces):
    """Make one Blender mesh on Manny's skeleton and export it."""
    mesh = bpy.data.meshes.new("SK_" + name)
    points, faces, uvs, slots = [], [], [], []
    order = []
    for part in parts:
        if part.slot not in order:
            order.append(part.slot)
        faces += [[v + len(points) for v in f] for f in part.faces]
        points += list(part.points)
        uvs += part.uvs
        slots += [order.index(part.slot)] * len(part.faces)
    mesh.from_pydata([tuple(p) for p in points], [], faces)
    layer = mesh.uv_layers.new(name="UVMap")
    layer.data.foreach_set("uv", [c for face in uvs for corner in face for c in corner])
    mesh.polygons.foreach_set("material_index", slots)
    mesh.polygons.foreach_set("use_smooth", [True] * len(faces))
    for slot in order:
        mesh.materials.append(preview_material(slot, surfaces.get(slot, {})))
    mesh.update()
    obj = bpy.data.objects.new("SK_" + name, mesh)
    bpy.context.collection.objects.link(obj)
    groups, start = {}, 0
    for part in parts:
        for bone, w in part.weights.items():
            group = groups.get(bone) or groups.setdefault(bone, obj.vertex_groups.new(name=bone))
            for i in np.nonzero(w)[0]:
                group.add([start + int(i)], float(w[i]), "REPLACE")
        start += len(part.points)

    # Into the space of the skeleton, which is in centimetres.
    obj.data.transform(skeleton.matrix_world.inverted())
    obj.parent = skeleton
    obj.modifiers.new("Armature", "ARMATURE").object = skeleton
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    skeleton.select_set(True)
    bpy.context.view_layer.objects.active = skeleton
    bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, "SK_%s.fbx" % name), use_selection=True, object_types={"ARMATURE", "MESH"}, add_leaf_bones=False,
                             bake_anim=False, mesh_smooth_type="FACE", use_tspace=False, path_mode="STRIP")
    if PREVIEW:
        render(name)


def preview_material(slot, textures):
    material = bpy.data.materials.new(slot)
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    shader = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    shader.inputs["Roughness"].default_value = 0.6
    plain = {"Leather": (0.015, 0.013, 0.012), "Metal": (0.5, 0.48, 0.45), "Plastic": (0.02, 0.02, 0.022), "Cap": (0.012, 0.016, 0.03)}
    tint = {"Trousers": (0.25, 0.25, 0.28), "Shirt": (0.5, 0.55, 0.65)}.get(slot)
    shader.inputs["Base Color"].default_value = (*plain.get(slot, (0.5, 0.4, 0.1)), 1)
    if slot == "Metal":
        shader.inputs["Metallic"].default_value = 1
    if "diffuseTexture" in textures:
        node = nodes.new("ShaderNodeTexImage")
        node.image = bpy.data.images.load(textures["diffuseTexture"], check_existing=True)
        color = node.outputs["Color"]
        if tint:
            mix = nodes.new("ShaderNodeMix")
            mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
            mix.inputs[0].default_value, mix.inputs[7].default_value = 1, (*tint, 1)
            links.new(color, mix.inputs[6])
            color = mix.outputs[2]
        links.new(color, shader.inputs["Base Color"])
        if slot in ("Hair", "Brows", "Lashes", "Eyes"):
            links.new(node.outputs["Alpha"], shader.inputs["Alpha"])
    return material


def render(name):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 24
    scene.cycles.use_denoising = False
    scene.render.resolution_x, scene.render.resolution_y = 560, 900
    if not scene.world:
        scene.world = bpy.data.worlds.new("World")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0.25, 0.27, 0.3, 1)
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy, sun.rotation_euler = 3.0, (math.radians(50), 0, math.radians(-30))
    camera = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    for o in (sun, camera):
        scene.collection.objects.link(o)
    scene.camera = camera
    for view, (spot, target, lens) in {"front": ((0.9, -3.2, 1.2), (0, 0, 0.93), 50), "back": ((-1.0, 3.2, 1.4), (0, 0, 0.93), 50), "face": ((0.25, -0.95, 1.68), (0, 0, 1.64), 70)}.items():
        camera.location, camera.data.lens = spot, lens
        camera.rotation_euler = (Vector(target) - Vector(spot)).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(PREVIEW, "%s_%s.png" % (name, view))
        bpy.ops.render.render(write_still=True)


bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("bl_ext.user_default.mpfb")
bpy.ops.import_scene.fbx(filepath=MANNY)
skeleton = next(o for o in bpy.data.objects if o.type == "ARMATURE")
bpy.context.view_layer.update()
world = skeleton.matrix_world.copy()
skeleton.parent = None
skeleton.matrix_world = world
for obj in [o for o in bpy.data.objects if o is not skeleton]:
    bpy.data.objects.remove(obj, do_unlink=True)
bpy.context.view_layer.update()
keepers = [skeleton]
manny = {b.name: np.array(skeleton.matrix_world @ b.head_local) for b in skeleton.data.bones}

os.makedirs(OUT, exist_ok=True)
table_file = os.path.join(OUT, "people.json")
table = json.load(open(table_file)) if os.path.exists(table_file) else {}
for person_name, plan in PEOPLE.items():
    if ONLY and person_name not in ONLY:
        continue
    used = person(person_name, plan)
    table[person_name] = {slot: {role: picture(file, role, biggest(slot, role)) for role, file in files.items()} for slot, files in used.items()}
json.dump(table, open(table_file, "w"), indent=1, sort_keys=True)
print("PEOPLE OK")
