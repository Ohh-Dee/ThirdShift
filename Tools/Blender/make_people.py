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
from bl_ext.user_default.mpfb.services.targetservice import TargetService
from PIL import Image

SIZE = 0.1085    # MakeHuman's units to metres. Set again for every person, so that the neck is as high as Manny's.
BELT = 1.033     # Height of the belt, in metres. Set together with SIZE.

BASE = {"gender": 1.0, "age": 0.6, "muscle": 0.6, "weight": 0.55, "proportions": 0.6, "height": 0.5, "cupsize": 0.5, "firmness": 0.5,
        "race": {"asian": 0.0, "caucasian": 1.0, "african": 0.0}}

# face: MakeHuman's sliders for the shape of the face, 0 to 1. head False = cut off, something else goes there.
PEOPLE = {
    "Jimbo": dict(macro=dict(age=0.66, muscle=0.66, weight=0.62), skin="middleage_caucasian_male", hair="short02",
                  suit=["male_casualsuit01", "toigo_ankle_boots_male", "toigo_gloves_short", "toigo_basic_tucked_t-shirt"], guard=True,
                  face={"head-square": 0.45, "head-scale-horiz-incr": 0.15, "chin-width-incr": 0.45, "chin-bones-incr": 0.4, "chin-cleft-incr": 0.25, "chin-prominent-incr": 0.2,
                        "l-cheek-bones-incr": 0.5, "r-cheek-bones-incr": 0.45, "l-cheek-volume-decr": 0.35, "r-cheek-volume-decr": 0.35, "nose-hump-incr": 0.4, "nose-width2-incr": 0.35,
                        "nose-point-width-incr": 0.3, "eyebrows-trans-down": 0.45, "eyebrows-trans-forward": 0.5, "l-eye-bag-incr": 0.5, "r-eye-bag-incr": 0.6, "l-eye-scale-decr": 0.25,
                        "r-eye-scale-decr": 0.25, "mouth-laugh-lines-in": 0.5, "mouth-angles-down": 0.2, "mouth-scale-horiz-incr": 0.2, "neck-scale-horiz-incr": 0.35,
                        "neck-scale-depth-incr": 0.2, "l-eye-height2-decr": 0.25, "r-eye-height2-decr": 0.3}),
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
    if os.path.dirname(source) == OUT:
        return os.path.splitext(os.path.basename(source))[0]      # We made this one ourselves.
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


def blur(a, radius):
    """Gaussian blur of a grid of numbers. The left edge continues at the right one."""
    y, x = np.fft.fftfreq(a.shape[0])[:, None], np.fft.rfftfreq(a.shape[1])[None, :]
    return np.fft.irfft2(np.fft.rfft2(a) * np.exp(-2 * (math.pi * radius) ** 2 * (x * x + y * y)), a.shape)


def skin_bumps(source):
    """The skins have no bumps of their own. The photo shows where the wrinkles are: they are darker. Pores are added everywhere."""
    out = os.path.join(OUT, "T_P_" + re.sub(r"\W+", "_", os.path.splitext(os.path.basename(source))[0]) + "_normal.png")
    grey = np.asarray(Image.open(source).convert("L").resize((2048, 2048), Image.LANCZOS), dtype=float) / 255
    wrinkles = np.clip(blur(grey, 1.2) - blur(grey, 9), -0.06, 0.06)
    rng = np.random.default_rng(5)
    pores = blur(rng.standard_normal((2048, 2048)), 1.3)
    pores = -np.clip(pores / pores.std() - 0.9, 0, 2)                                # Only the deepest points: little pits.
    height = wrinkles * 26 + pores * 0.16
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) / 2
    dy = (np.roll(height, 1, 0) - np.roll(height, -1, 0)) / 2                         # Upward, like MakeHuman's own maps.
    n = np.stack([-dx, -dy, np.ones_like(dx)], axis=2)
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    Image.fromarray(np.uint8(np.round((n * 0.5 + 0.5) * 255))).save(out)
    return out


def stubble(skin, eyes, source):
    """A three-day beard, painted on a copy of his skin picture. For that we need to know which pixel is where on his face."""
    size = 2048
    image = np.asarray(Image.open(source).convert("RGB").resize((size, size), Image.LANCZOS), dtype=float) / 255
    where = np.full((size, size, 3), np.nan)
    for face, uv in zip(skin.faces, skin.uvs):
        for a, b, c in ((0, i, i + 1) for i in range(1, len(face) - 1)):
            p = np.array([(uv[i][0] * size, (1 - uv[i][1]) * size) for i in (a, b, c)])
            x0, y0 = np.maximum(np.floor(p.min(axis=0)).astype(int) - 1, 0)
            x1, y1 = np.minimum(np.ceil(p.max(axis=0)).astype(int) + 1, size - 1)
            area = (p[1, 0] - p[0, 0]) * (p[2, 1] - p[0, 1]) - (p[2, 0] - p[0, 0]) * (p[1, 1] - p[0, 1])
            if abs(area) < 1e-9 or x1 <= x0 or y1 <= y0:
                continue
            xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            v = ((xs - p[0, 0]) * (p[2, 1] - p[0, 1]) - (p[2, 0] - p[0, 0]) * (ys - p[0, 1])) / area
            w = ((p[1, 0] - p[0, 0]) * (ys - p[0, 1]) - (xs - p[0, 0]) * (p[1, 1] - p[0, 1])) / area
            inside = (v > -0.08) & (w > -0.08) & (v + w < 1.08)
            spot = skin.points[face[a]] * (1 - v - w)[..., None] + skin.points[face[b]] * v[..., None] + skin.points[face[c]] * w[..., None]
            where[y0:y1 + 1, x0:x1 + 1][inside] = spot[inside]
    used = ~np.isnan(where[..., 0])
    where = np.nan_to_num(where)
    x, y, z = np.abs(where[..., 0]), where[..., 1], where[..., 2] - eyes.points[:, 2].mean()
    front = skin.points[skin.points[:, 2] > eyes.points[:, 2].mean() - 0.1][:, 1].min()
    # The upper edge of a beard: under the nose, low on the cheek, and up again to the ears.
    edge = np.interp(x, [0, 0.018, 0.036, 0.052, 0.064, 0.075], [-0.050, -0.051, -0.066, -0.060, -0.040, -0.008])
    beard = np.clip((edge - z) / 0.010, 0, 1) * np.clip((z + 0.150) / 0.030, 0, 1) * np.clip((front + 0.125 - y) / 0.02, 0, 1) * used
    red = image[..., 0] / np.maximum(image[..., 1], 0.05)
    usual = np.median(red[beard > 0.5]) if (beard > 0.5).any() else 1.4
    beard *= 1 - np.clip((blur(red, 3) - usual * 1.06) / (usual * 0.10), 0, 1) * (np.abs(z + 0.072) < 0.018) * (x < 0.034)      # Not on his lips.
    rng = np.random.default_rng(9)
    hairs = blur(rng.standard_normal((size, size)), 0.5)
    hairs = np.clip(hairs / hairs.std() + 0.5, 0, 2) / 2
    patchy = blur(rng.standard_normal((size, size)), 30)
    patchy = np.clip(0.8 + 0.25 * patchy / patchy.std(), 0.3, 1.1)
    amount = np.clip(blur(beard, 2) * patchy * (0.24 + 0.42 * hairs), 0, 0.8)[..., None]
    image = image * (1 - amount) + np.array([0.16, 0.125, 0.11]) * amount
    # Tired: darker under the eyes, and a bit redder on nose and cheeks.
    tired = np.exp(-((x - 0.032) / 0.014) ** 2 - ((z + 0.017) / 0.007) ** 2) * (y < front + 0.06) * used
    image *= 1 - 0.28 * tired[..., None] * np.array([0.8, 1.0, 0.9])
    flush = (np.exp(-(x / 0.014) ** 2 - ((z + 0.035) / 0.012) ** 2) + 0.6 * np.exp(-((x - 0.045) / 0.018) ** 2 - ((z + 0.035) / 0.014) ** 2)) * (y < front + 0.07) * used
    image *= 1 - 0.06 * flush[..., None] * np.array([0.1, 1.0, 0.9])
    image[~used] = np.median(image[used], axis=0)                                       # The rest of his body is under his clothes.
    out = os.path.join(OUT, "T_P_Jimbo_Skin.png")
    Image.fromarray(np.uint8(np.clip(image, 0, 1) * 255)).save(out)
    return out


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


def smoother(part):
    """Cut every face in four and round it off, with the weights and the picture staying where they are."""
    mesh = bpy.data.meshes.new("Smooth")
    mesh.from_pydata([tuple(p) for p in part.points], [], part.faces)
    layer = mesh.uv_layers.new(name="UVMap")
    layer.data.foreach_set("uv", [c for face in part.uvs for corner in face for c in corner])
    obj = bpy.data.objects.new("Smooth", mesh)
    bpy.context.collection.objects.link(obj)
    for bone, w in part.weights.items():
        group = obj.vertex_groups.new(name=bone)
        for i in np.nonzero(w)[0]:
            group.add([int(i)], float(w[i]), "REPLACE")
    modifier = obj.modifiers.new("Round", "SUBSURF")
    modifier.levels = modifier.render_levels = 1
    evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    fine = evaluated.to_mesh()
    points = np.array([v.co for v in fine.vertices], dtype=float)
    uv = fine.uv_layers.active.data
    weights = {bone: np.zeros(len(points)) for bone in part.weights}
    names = [g.name for g in obj.vertex_groups]
    for v in fine.vertices:
        for g in v.groups:
            weights[names[g.group]][v.index] = g.weight
    made = Part(part.slot, points, [list(p.vertices) for p in fine.polygons], [[tuple(uv[i].uv) for i in p.loop_indices] for p in fine.polygons], weights)
    evaluated.to_mesh_clear()
    bpy.data.objects.remove(obj, do_unlink=True)
    return made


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
    """A baseball cap that follows the shape of his own head: six panels, seams, stitches and a bent brim."""
    brow = eyes.points[:, 2].mean() + 0.036
    head = skin.points[skin.points[:, 2] > brow]
    middle = np.array([0.0, (head[:, 1].min() + head[:, 1].max()) / 2, brow])
    bvh = tree(skin)

    def shell(direction):
        hit = bvh.ray_cast(Vector(middle + direction * 0.4), Vector(-direction), 0.4)
        return hit[3] and 0.4 - hit[3] or 0.09
    columns, rows = 72, 18
    table = np.zeros((rows + 1, columns))
    for r in range(rows + 1):
        for c in range(columns):
            a, b = c / columns * 2 * math.pi, r / rows * math.pi / 2
            table[r, c] = shell(unit(np.array([math.cos(b) * math.sin(a), -math.cos(b) * math.cos(a), math.sin(b)])))
    for _ in range(4):                                   # Cloth does not follow every bump, like the ears.
        around = (np.roll(table, 1, 1) + np.roll(table, -1, 1) + np.vstack([table[:1], table[:-1]]) + np.vstack([table[1:], table[-1:]])) / 4
        table = np.maximum(table, around) * 0.5 + around * 0.5

    def low(a):
        """The edge: straight over the eyebrows, a little lower at the back."""
        return 0.016 - 0.024 * (1 - math.cos(a)) / 2

    def crown(u, v, lift, seams=False):
        a = u * 2 * math.pi
        b = v * math.pi / 2
        row = v * rows
        r0, c0 = min(int(row), rows - 1), int(u * columns) % columns
        share, c1 = u * columns - int(u * columns), (c0 + 1) % columns
        ring = table[:, c0] * (1 - share) + table[:, c1] * share
        radius = ring[r0] * (1 - row + r0) + ring[r0 + 1] * (row - r0) + lift
        radius += 0.011 * math.sin(math.pi * min(v * 1.15, 1)) * max(0.25 + 0.75 * math.cos(a), 0.1)   # Stiffer and higher in front.
        if seams:
            away = abs((a / (math.pi / 3) + 0.5) % 1.0 - 0.5) * math.pi / 3 * max(math.cos(b), 0.05) * radius    # Metres to the nearest of the six seams.
            radius += 0.0014 * math.exp(-(away / 0.0030) ** 2) - 0.0016 * math.exp(-(away / 0.0009) ** 2) - 0.0008 * math.exp(-((away - 0.005) / 0.0008) ** 2)
            tall = v * math.pi / 2 * radius
            radius -= 0.0010 * math.exp(-((tall - 0.022) / 0.0010) ** 2) + 0.0008 * math.exp(-((tall - 0.004) / 0.0010) ** 2)
        p = middle + radius * np.array([math.cos(b) * math.sin(a), -math.cos(b) * math.cos(a), math.sin(b)])
        p[2] += low(a) * (1 - v) ** 1.5
        return p
    outside = grid("Cap", lambda u, v: crown(u, v, 0.007, True), 360, 60, closed=True)
    inside = grid("Cap", lambda u, v: crown(u, 0.25 * (1 - v), 0.007 - 0.004 * min(1, v * 6)), columns, 4, closed=True)   # The folded edge.

    def brim(u, v, under):
        a = (u - 0.5) * 2 * math.radians(68)
        edge = crown((a / (2 * math.pi)) % 1.0, 0.0, 0.005)
        reach = 0.070 * max(math.cos(a * 90 / 68), 0) ** 0.62
        p = edge + np.array([0.16 * math.sin(a), -1.0, 0.0]) * reach * v
        p[2] += -0.26 * reach * v - 2.6 * (p[0] ** 2) * min(1, v * 2)
        thick = 0.0036 * math.sin(math.pi * min(max(0.06 + 0.88 * v, 0), 1)) ** 0.4
        p[2] += -thick / 2 if under else thick / 2
        if not under:
            p[2] -= 0.0007 * math.exp(-((v * 8) % 1.0 - 0.5) ** 2 / 0.010) * (0.1 < v < 0.97)            # Eight rows of stitches.
        return p
    top = grid("Cap", lambda u, v: brim(u, 1 - v, False), 48, 72)
    bottom = grid("Cap", lambda u, v: brim(u, v, True), 48, 12)
    button = rounded_box("Cap", crown(0, 1, 0.008), (0.014, 0.014, 0.007), np.eye(3), 1.0, 5)
    made = [outside, inside, top, bottom, button]
    for k in range(6):                                   # A stitched air hole in every panel.
        spot, higher = crown((k + 0.5) / 6, 0.60, 0.0072), crown((k + 0.5) / 6, 0.62, 0.0072)
        beside = crown((k + 0.54) / 6, 0.60, 0.0072)
        side = unit(beside - spot)
        up = unit(higher - spot - side * ((higher - spot) @ side))
        out = np.cross(side, up)
        out = out if out @ (spot - middle) > 0 else -out
        made.append(grid("Webbing", lambda u, v: spot + (side * math.cos(u * 2 * math.pi) + up * math.sin(u * 2 * math.pi)) * (0.0034 + 0.0013 * math.cos(v * 2 * math.pi))
                         + out * 0.0011 * math.sin(v * 2 * math.pi), 16, 8, closed=True))
    made = [tied(p, "head") for p in made]
    front = patch("Patch_Cap", tree(outside), outside, (0, middle[1] - 0.25, middle[2] + 0.052), (1, 0, 0), (0, 0, 1), 0.078, 0.029, 0.0012)
    return made + [tied(front, "head")], middle, crown


def hair_cards(hair, crown, middle, count=2200, seed=5):
    """Hair that is more than a painted helmet: many small see-through strips, each a bunch of hairs, that start on the hair
    and lie down along it, a little lifted, every one with its own curve. Only where the cap does not cover it."""
    rng = np.random.default_rng(seed)
    triangles = [(f[0], f[k], f[k + 1]) for f in hair.faces for k in range(1, len(f) - 1)]
    corners = hair.points[np.array(triangles)]
    normal = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    area = np.linalg.norm(normal, axis=1)
    normal = normal / np.maximum(area, 1e-12)[:, None]
    outward = np.einsum("ij,ij->i", normal, corners.mean(axis=1) - middle) > 0
    normal[~outward] *= -1
    points, faces, uvs = [], [], []
    chosen = rng.choice(len(triangles), count * 3, p=area / area.sum())
    for t in chosen:
        if len(faces) >= count * 3:
            break
        a, b = rng.random(2)
        if a + b > 1:
            a, b = 1 - a, 1 - b
        root = corners[t, 0] + (corners[t, 1] - corners[t, 0]) * a + (corners[t, 2] - corners[t, 0]) * b
        d = root - middle
        edge = crown((math.atan2(d[0], -d[1]) / (2 * math.pi)) % 1.0, 0.0, 0.0)[2]
        if root[2] > edge - 0.002:                       # Under the cap: nobody sees it, and it would poke through.
            continue
        n = normal[t]
        down = np.array([0, 0, -1.0]) + (d / np.linalg.norm(d)) * 0.15 * np.array([1, 1, 0]) + rng.normal(0, 0.25, 3)
        down -= n * (down @ n)
        if np.linalg.norm(down) < 0.3:                   # The hair faces down here (under the back of the head): no way to lie down along it.
            continue
        down /= np.linalg.norm(down)
        side = np.cross(n, down)
        length, wide = rng.uniform(0.012, 0.026), rng.uniform(0.006, 0.011)
        lift, curl = rng.uniform(0.0002, 0.0010), rng.uniform(-0.001, 0.0018)
        column = rng.integers(0, 4) / 4
        base = len(points)
        for k in range(4):
            s = k / 3
            spine = root + down * length * s + n * (lift + curl * s * s)
            for e in (-0.5, 0.5):
                points.append(spine + side * wide * e * (1 - 0.45 * s))
                uvs_row = (column + (e + 0.5) * 0.25, s)
            if k:
                i = base + k * 2
                faces.append([i - 2, i - 1, i + 1, i])
                uvs.append([(column, (k - 1) / 3), (column + 0.25, (k - 1) / 3), (column + 0.25, k / 3), (column, k / 3)])
    return tied(Part("HairCards", np.array(points), faces, uvs, {}), "head")


def tuck_hair(hair, middle, crown):
    """Press the hair that would stick out through the cap."""
    for i, p in enumerate(hair.points):
        d = p - middle
        radius = np.linalg.norm(d)
        a, v = math.atan2(d[0], -d[1]), math.asin(np.clip(d[2] / radius, -1, 1)) / (math.pi / 2)
        edge = crown((a / (2 * math.pi)) % 1.0, 0.0, 0.0)
        if p[2] > edge[2] - 0.012:
            most = np.linalg.norm(crown((a / (2 * math.pi)) % 1.0, max(v, 0.0), float(np.interp(p[2] - edge[2], [-0.012, 0.004, 0.016], [0.0085, 0.0050, 0.0005]))) - middle)   # Full at the edge, or his scalp would show.
            hair.points[i] = middle + d / radius * min(radius, most)
    return hair


TORSO = ("pelvis", "spine_01", "spine_02", "spine_03", "spine_04", "spine_05", "clavicle_l", "clavicle_r")


def stiff(part, cloth, rigid=False):
    """Moves along with his chest but not with his arms. rigid: the whole part moves as one piece, like a pouch."""
    like(part, cloth)
    weights = {b: part.weights.get(b, np.zeros(len(part.points))) + 1e-6 for b in TORSO}
    if rigid:
        weights = {b: np.full(len(w), w.mean()) for b, w in weights.items()}
    names = sorted(weights, key=lambda b: -weights[b].sum())[:8]
    table = np.stack([weights[n] for n in names], axis=1)
    table[table < np.sort(table, axis=1)[:, -4][:, None]] = 0
    table /= table.sum(axis=1, keepdims=True)
    part.weights = {n: table[:, i] for i, n in enumerate(names)}
    return part


def pipe(slot, path, radius, sides=8):
    """A round cable along the points of path."""
    path = [np.array(p, dtype=float) for p in path]
    frames, up = [], np.array([0.3, 0.2, 0.93])
    for i in range(len(path)):
        ahead = unit(path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)])
        up = unit(up - ahead * (up @ ahead))
        frames.append((up, np.cross(ahead, up)))

    def point(u, v):
        i = round(v * (len(path) - 1))
        a = u * 2 * math.pi
        return path[i] + (frames[i][0] * math.cos(a) + frames[i][1] * math.sin(a)) * radius
    return grid(slot, point, sides, len(path) - 1, closed=True)


def vest(cloth):
    """A duty vest over his shirt. Returns its parts, where the shirt is hidden under it, and the outside as a tree."""
    bvh = tree(cloth)
    bottom, around, rows = BELT + 0.040, 96, 30
    top_most = 1.46
    ring = cloth.points[(np.abs(cloth.points[:, 2] - 1.2) < 0.1) & (np.abs(cloth.points[:, 0]) < 0.12)]
    center = np.array([0.0, (ring[:, 1].min() + ring[:, 1].max()) / 2, 0.0])

    def way(a):
        return np.array([math.sin(a), -math.cos(a), 0.0])

    def rim(a):
        """How high the vest goes: 0 is in front, 90 under his arms, 180 at the back."""
        return float(np.interp(abs((math.degrees(a) + 180) % 360 - 180), [0, 20, 34, 52, 72, 90, 108, 128, 146, 160, 180], [1.372, 1.376, 1.392, 1.350, 1.262, 1.245, 1.262, 1.350, 1.418, 1.424, 1.420]))
    table = np.zeros((rows + 1, around))
    for r in range(rows + 1):
        z = bottom + (top_most - bottom) * r / rows
        for c in range(around):
            a = c / around * 2 * math.pi
            hit = bvh.ray_cast(Vector(center + (0, 0, z)), Vector(way(a)), 0.5)
            table[r, c] = hit[3] if hit[3] and z < rim(a) + 0.03 else np.nan
    for c in range(around):                                # Above its edge: go on as it was.
        for r in range(1, rows + 1):
            if np.isnan(table[r, c]):
                table[r, c] = table[r - 1, c]
    for _ in range(10):
        near = (np.roll(table, 1, 1) + np.roll(table, -1, 1) + np.vstack([table[:1], table[:-1]]) + np.vstack([table[1:], table[-1:]])) / 4
        table = np.maximum(table, near)

    def radius(a, z):
        r = min(max((z - bottom) / (top_most - bottom) * rows, 0), rows - 0.001)
        c = (a / (2 * math.pi) % 1.0) * around
        r0, c0 = int(r), int(c) % around
        c1, s, q = (c0 + 1) % around, r - r0, c - int(c)
        return (table[r0, c0] * (1 - q) + table[r0, c1] * q) * (1 - s) + (table[r0 + 1, c0] * (1 - q) + table[r0 + 1, c1] * q) * s

    def spot(a, z, out):
        x = math.sin(a) * radius(a, z)
        plate = np.interp(abs(x), [0.105, 0.130], [1, 0]) * np.interp(z, [1.10, 1.125, 1.345, 1.37], [0, 1, 1, 0.3])     # The stiff plate in front and at the back.
        return center + (0, 0, z) + way(a) * (radius(a, z) + 0.012 + 0.007 * plate + out)

    def body(u, v):
        a = u * 2 * math.pi
        high = rim(a)
        tall = (high - bottom) * v
        edge = min(tall, high - bottom - tall)
        quilt = -0.0012 * math.exp(-((edge - 0.016) / 0.0016) ** 2)                                       # A seam along the edge.
        return spot(a, bottom + tall, -0.012 * max(1 - edge / 0.010, 0) ** 2.2 + quilt)
    shell = grid("Vest", body, 192, 72, closed=True)
    made = [shell]

    def strip(slot, a0, a1, z0, z1, out, columns=24, lines=3, stitch=0.0):
        """A band of webbing on the vest, from angle a0 to a1 (degrees)."""
        def point(u, v):
            a = math.radians(a0 + (a1 - a0) * u)
            press = 1 - math.exp(-((u * (a1 - a0) / stitch + 0.5) % 1.0 - 0.5) ** 2 / 0.006) if stitch else 1
            side = min(v, 1 - v, u * 8, (1 - u) * 8)
            return spot(a, z0 + (z1 - z0) * v, out * press * min(side * 8, 1) + 0.0004)
        made.append(grid(slot, point, columns, max(lines, 8)))
    for z in (1.118, 1.160, 1.202):
        for a0, a1 in ((-64, -6), (6, 64), (128, 232)):
            strip("Webbing", a0, a1, z, z + 0.024, 0.0028, int(abs(a1 - a0) * 1.5), 8, 13)
    strip("Webbing", -2.6, 2.6, bottom + 0.002, 1.366, 0.0030, 8, 60)                                     # The zip.
    for i in range(86):
        z = bottom + 0.006 + i * (1.362 - bottom - 0.006) / 86
        made.append(rounded_box("Metal", spot(0.006 * (1 if i % 2 else -1), z, 0.0036), (0.0046, 0.0022, 0.0018), np.eye(3), 0.5, 2))
    for side in (-1, 1):                                                                                   # Straps on his sides, with buckles.
        for z in (1.105, 1.185):
            strip("Webbing", side * 70, side * 112, z, z + 0.030, 0.0040, 20, 8)
            a = math.radians(side * 74)
            made.append(box_on(spot, a, z + 0.015, "Plastic", (0.036, 0.011, 0.038), 0.22))
            made.append(box_on(spot, a, z + 0.015, "Webbing", (0.022, 0.014, 0.024), 0.22))

    # Over the shoulders.
    for side in (-1, 1):
        x0 = side * 0.092

        def over(u, v, lift=0.0):
            b = math.radians(-12 + 204 * v)                                                                # From the front over the top to the back.
            x = x0 + side * 0.012 * math.sin(math.pi * v) + (u - 0.5) * 0.062 * side
            start = Vector((x, center[1], 1.352))
            d = Vector((0, -math.cos(b), math.sin(b)))
            hit = bvh.ray_cast(start, d, 0.4)
            reach = hit[3] if hit[3] else 0.1
            edge = min(u, 1 - u) * 0.062
            return np.array(start + d * reach) + np.array(d) * (0.011 + lift - 0.010 * max(1 - edge / 0.008, 0) ** 2.2 - 0.0012 * math.exp(-((edge - 0.011) / 0.0014) ** 2))
        strap = grid("Vest", over, 20, 56)
        points = strap.points.reshape(57, 21, 3)
        for _ in range(8):                                                                                  # Firm cloth: without the folds of the shirt.
            points[1:-1] = 0.5 * points[1:-1] + 0.25 * (points[:-2] + points[2:])
        strap.points = points.reshape(-1, 3)
        made.append(strap)
    hidden = np.zeros(len(cloth.points), dtype=bool)
    for i, p in enumerate(cloth.points):
        if bottom + 0.030 < p[2] < 1.40:
            d = p - center
            a = math.atan2(d[0], -d[1])
            hidden[i] = p[2] < rim(a) - 0.035 and math.hypot(d[0], d[1]) < radius(a, p[2]) + 0.012
    for part in made:
        stiff(part, cloth, rigid=part.slot in ("Metal", "Plastic"))
    return made, hidden, shell, spot


def box_on(spot, a, z, slot, size, round_by=0.22, out=0.0, steps=8):
    """A soft box that stands on the vest. size: wide, deep, tall."""
    p, side, up = spot(a, z, 0), spot(a + 0.05, z, 0) - spot(a - 0.05, z, 0), spot(a, z + 0.03, 0) - spot(a, z - 0.03, 0)
    side = unit(side)
    up = unit(up - side * (up @ side))
    away = np.cross(up, side) * -1
    away = away if away @ np.array([math.sin(a), -math.cos(a), 0]) > 0 else -away
    return rounded_box(slot, p + away * (size[1] / 2 + out - 0.002), size, np.stack([side, away, up], axis=1), round_by, steps)


def gear(cloth, skin, eyes):
    """The vest, the belt with pouches, the radio with its earpiece, and everything that says he is a guard."""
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
    profile = [(0.000, -0.024), (0.005, -0.0255), (0.008, -0.023), (0.0085, -0.0205), (0.0078, -0.0195), (0.0085, -0.0185), (0.0088, 0.0),
               (0.0085, 0.0185), (0.0078, 0.0195), (0.0085, 0.0205), (0.008, 0.023), (0.005, 0.0255), (0.000, 0.024)]      # With a row of stitches at both edges.

    def belt(u, v):
        out, z = profile[round(v * (len(profile) - 1))]
        return at(u * 2 * math.pi, out + 0.001, z)
    made = [grid("Leather", belt, 120, len(profile) - 1, closed=True)]

    def on_belt(a, z, out):
        return at(a, 0.009 + out, z)

    def box(slot, degrees, size, z=0.0, round_by=0.22, out=0.0):
        made.append(box_on(on_belt, math.radians(degrees), z, slot, size, round_by, out))

    def pouch(place, slot, degrees, z, size, keep_list):
        """A pouch with a flap over it and a press stud."""
        a, (wide, deep, tall) = math.radians(degrees), size
        keep_list.append(box_on(place, a, z, slot, size, 0.2))
        keep_list.append(box_on(place, a, z + tall * 0.36, slot, (wide + 0.005, deep + 0.005, tall * 0.34), 0.2))
        keep_list.append(box_on(place, a, z + tall * 0.27, "Webbing", (wide * 0.34, deep + 0.009, tall * 0.30), 0.2))
        keep_list.append(box_on(place, a, z + tall * 0.20, "Metal", (0.011, deep + 0.012, 0.011), 0.9, 0, 5))
    box("Metal", 0, (0.060, 0.010, 0.046), 0, 0.18)                      # Buckle. 0 is in front, 90 his left.
    box("Leather", 0, (0.042, 0.012, 0.028), 0, 0.2)
    box("Metal", 3, (0.005, 0.015, 0.030), 0, 0.5)
    for degrees in (24, -24, 58, -60, 118, 180):                         # Loops that hold the belt.
        box("Leather", degrees, (0.015, 0.0045, 0.056), 0, 0.25)
    pouch(on_belt, "Leather", 150, -0.012, (0.085, 0.034, 0.078), made)  # Handcuffs.
    pouch(on_belt, "Leather", 206, -0.014, (0.070, 0.032, 0.090), made)
    pouch(on_belt, "Leather", 92, -0.020, (0.050, 0.034, 0.105), made)   # A folding knife and gloves.
    for part in made:
        tied(part, "pelvis")

    parts, hidden, shell, spot = vest(cloth)
    chest = []
    for degrees in (-47, -27):                                           # Magazines.
        pouch(spot, "Vest", degrees, 1.135, (0.066, 0.032, 0.125), chest)
    pouch(spot, "Vest", 24, 1.130, (0.082, 0.030, 0.105), chest)
    # The radio in its holder, high on his left.
    a = math.radians(55)
    chest.append(box_on(spot, a, 1.150, "Vest", (0.066, 0.040, 0.100), 0.2))
    chest.append(box_on(spot, a, 1.205, "Plastic", (0.056, 0.032, 0.120), 0.16, 0.004))
    chest.append(box_on(spot, a, 1.225, "Webbing", (0.040, 0.035, 0.040), 0.2, 0.004))
    for k, shift in enumerate((-0.10, 0.06)):
        chest.append(box_on(spot, a + shift, 1.272, "Plastic", (0.013, 0.013, 0.020), 0.5, 0.012, 5))
    chest.append(box_on(spot, a + 0.13, 1.318, "Plastic", (0.010, 0.010, 0.110), 0.5, 0.013, 5))
    # The loose microphone on his strap.
    strap = tree(*[p for p in parts if p.slot == "Vest"])
    hit, normal, _, _ = strap.ray_cast(Vector((0.094, -0.5, 1.415)), Vector((0, 1, 0)), 1.0)
    normal = np.array(normal) * (-1 if normal[1] > 0 else 1)
    up = unit(np.array([0, 0, 1.0]) - normal * normal[2])
    axes = np.stack([np.cross(up, normal) * -1, normal, up], axis=1)
    mic = np.array(hit) + normal * 0.012
    chest.append(rounded_box("Plastic", mic, (0.046, 0.026, 0.066), axes, 0.2, 8))
    for k in range(5):
        chest.append(rounded_box("Leather", mic + normal * 0.0125 + up * (0.020 - k * 0.0065), (0.030, 0.004, 0.0030), axes, 0.4, 3))
    chest.append(rounded_box("Metal", mic - up * 0.022 + normal * 0.012, (0.014, 0.005, 0.014), axes, 0.9, 4))
    # The chest lamp on his right strap: the flashlight shines from here, so his hands and gun are never in its way.
    hit, normal, _, _ = strap.ray_cast(Vector((-0.094, -0.5, 1.395)), Vector((0, 1, 0)), 1.0)
    normal = np.array(normal) * (-1 if normal[1] > 0 else 1)
    up = unit(np.array([0, 0, 1.0]) - normal * normal[2])
    axes = np.stack([np.cross(up, normal) * -1, normal, up], axis=1)
    body = np.array(hit) + normal * 0.020
    chest.append(rounded_box("Webbing", np.array(hit) + normal * 0.003, (0.036, 0.008, 0.070), axes, 0.3, 4))       # The clip on the strap.
    chest.append(rounded_box("Plastic", body, (0.042, 0.036, 0.062), axes, 0.25, 8))
    for k in range(4):                                                                                              # Cooling ribs.
        chest.append(rounded_box("Plastic", body + up * (0.026 - k * 0.006) + axes[:, 0] * 0.022, (0.004, 0.028, 0.0035), axes, 0.5, 3))
    head = body + normal * 0.006 + up * 0.002
    chest.append(rounded_box("Metal", head + normal * 0.017, (0.040, 0.008, 0.040), axes, 0.9, 6))                 # Bezel.
    lens = head + normal * 0.0215
    chest.append(rounded_box("LampLens", lens, (0.031, 0.002, 0.031), axes, 0.95, 6))
    chest.append(rounded_box("Plastic", body - up * 0.024 + normal * 0.019, (0.012, 0.006, 0.008), axes, 0.6, 4))  # The switch.
    print("LAMP AT (Unreal, cm): %.1f %.1f %.1f" % (lens[0] * 100, -lens[1] * 100, lens[2] * 100))
    for part in chest:
        stiff(part, cloth, rigid=True)
    # The curly cable from the microphone to the radio.
    start, end = mic - up * 0.034, spot(a - 0.10, 1.275, 0.018)
    coil = []
    for i in range(221):
        s = i / 220
        p = start * (1 - s) + end * s + np.array([0.035, -0.022, -0.018]) * math.sin(math.pi * s)
        coil.append(p + np.array([math.cos(i * 0.9), 0.5 * math.sin(i * 0.9), math.sin(i * 0.9) * 0.5]) * 0.0042 * min(1, s * 12, (1 - s) * 12))
    chest.append(stiff(pipe("Plastic", coil, 0.0016, 5), cloth))
    made += parts + chest

    outside = tree(shell)
    back = patch("Patch_Back", outside, shell, (0, 0.5, 1.330), (-1, 0, 0), (0, 0, 1), 0.225, 0.056, 0.0015)
    badge = patch("Patch_Badge", outside, shell, (0.074, -0.5, 1.307), (1, 0, 0), (0, 0, 1), 0.052, 0.062, 0.003)
    plate = patch("Patch_Name", outside, shell, (-0.072, -0.5, 1.315), (1, 0, 0), (0, 0, 1), 0.084, 0.024, 0.002)
    made += [back, badge, plate]
    for side in (1, -1):
        # On the sleeve, just under the shoulder, at a right angle to the arm.
        arm = unit(manny["lowerarm_l"] * (side, 1, 1) - manny["upperarm_l"] * (side, 1, 1))
        place = manny["upperarm_l"] * (side, 1, 1) + arm * 0.085
        out = unit(np.cross(np.array([0, 1.0, 0]), arm) * side)
        out = out if out[0] * side > 0 else -out
        made.append(patch("Patch_Sleeve", bvh, cloth, place + out * 0.3, np.cross(-arm, out), -arm, 0.062, 0.072, 0.0025))

        # A big pocket on the outside of the leg, with a flap.
        thigh, knee = manny["thigh_l"] * (side, 1, 1), manny["calf_l"] * (side, 1, 1)
        leg = unit(knee - thigh)
        outward = unit(np.array([side, 0, 0]) - leg * leg[0] * side)
        ahead = unit(np.cross(leg, outward)) * side                           # To the front or the back: that does not matter for a rectangle.
        for share, wide, tall, thick in ((0.56, 0.130, 0.165, 0.013), (0.43, 0.138, 0.055, 0.018)):
            middle = thigh + (knee - thigh) * share

            def pocket(u, v):
                start = middle + outward * 0.3 + ahead * (u - 0.5) * wide - leg * (v - 0.5) * tall
                hit = bvh.ray_cast(Vector(start), Vector(-outward), 0.4)[0]
                if hit is None:
                    return np.array([np.nan] * 3)
                edge = min(min(u, 1 - u) * wide, min(v, 1 - v) * tall)
                puff = thick * (1 - max(1 - edge / 0.012, 0) ** 2.5) - 0.0015 * math.exp(-((edge - 0.016) / 0.0016) ** 2)
                fold = abs(u - 0.5) * wide
                puff -= 0.004 * math.exp(-((fold - 0.018) / 0.003) ** 2) if thick < 0.015 else 0
                return np.array(hit) + outward * (puff - 0.002)
            sheet = grid("Cargo", pocket, 40, 44 if tall > 0.1 else 20)
            bad = np.isnan(sheet.points).any(axis=1)
            if bad.any():
                raise RuntimeError("the pocket hangs over the edge of his leg")
            made.append(like(sheet, cloth))

    # A clear tube from his left ear into his collar: every guard has one.
    z_eye = eyes.points[:, 2].mean()
    ear = skin.points[(np.abs(skin.points[:, 2] - z_eye + 0.012) < 0.012)]
    ear = ear[np.argmax(ear[:, 0])]
    skin_tree = tree(skin)
    knots = [ear + (-0.016, -0.016, -0.004), ear + (-0.004, -0.010, -0.010), ear + (-0.004, 0.004, -0.030), ear + (-0.022, 0.012, -0.055)]
    for z in (1.56, 1.53, 1.50):
        hit = skin_tree.ray_cast(Vector((0.3, ear[1] + 0.020, z)), Vector((-1, 0, 0)), 0.4)[0]
        if hit:
            knots.append(np.array(hit) + (0.005, 0, 0))
    knots = np.array(knots)
    steps = np.linspace(0, len(knots) - 1, 200)
    line = np.stack([np.interp(steps, range(len(knots)), knots[:, k]) for k in range(3)], axis=1)
    for _ in range(40):
        line[1:-1] = 0.5 * line[1:-1] + 0.25 * (line[:-2] + line[2:])
    for i in range(200):
        line[i] += np.array([0.3 * math.cos(i * 0.8), math.sin(i * 0.8), 0.5 * math.cos(i * 0.8)]) * 0.0030 * np.interp(i, [50, 80, 185, 199], [0, 1, 1, 0])
    tube = pipe("Earpiece", line, 0.0013, 6)
    tube.weights = {}
    made.append(like(tube, skin))
    made.append(tied(rounded_box("Earpiece", knots[0] + (0.004, 0, 0), (0.013, 0.011, 0.012), np.eye(3), 0.8, 6), "head"))
    return made, hidden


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
    for target, amount in plan.get("face", {}).items():
        TargetService.load_target(body, TargetService.target_full_path(target), weight=amount, name=target)
    rig = HumanService.add_builtin_rig(body, "game_engine")
    joints = {b.name: np.array(rig.matrix_world @ b.head_local) for b in rig.data.bones}
    global SIZE, BELT
    SIZE = manny["neck_01"][2] / joints["neck_01"][2]
    BELT = 9.52 * SIZE

    worn = []
    skin_picture = looks(plan["skin"])
    skin_picture["normalmapTexture"] = skin_bumps(skin_picture["diffuseTexture"])
    eye = os.path.join(os.path.dirname(os.path.dirname(find("high-poly", ".mhclo"))), "materials", "brown_eye.png")
    surfaces = {"Skin": skin_picture, "Eyes": {"diffuseTexture": eye}}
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
        under = parts["Cloth_" + plan["suit"][3]]             # Only his collar shows. The rest would poke through the shirt.
        everything.remove(under)
        everything.append(Part("Undershirt", *[getattr(keep(under, (under.points[:, 2] > 1.30) & (np.abs(under.points[:, 0]) < 0.095) & (under.points[:, 1] < under.points[:, 1].max() - 0.05)), n)
                                               for n in ("points", "faces", "uvs", "weights")]))
        shirt = tree(cloth)
        for i, p in enumerate(everything[-1].points):           # Behind the shirt, wherever there is shirt in front of it.
            hit = shirt.ray_cast(Vector((p[0], p[1] - 0.3, p[2])), Vector((0, 1, 0)), 0.6)[0]
            if hit and hit[1] - 0.020 < p[1] < hit[1] + 0.006 and p[2] < 1.46:      # Not where his collar is open: there the ray hits his back.
                everything[-1].points[i, 1] = hit[1] + 0.006
        surfaces["Undershirt"] = surfaces.pop("Cloth_" + plan["suit"][3])
        everything.remove(skin)
        fine = smoother(only_used(skin))
        everything.append(fine)
        surfaces["Skin"]["diffuseTexture"] = stubble(fine, parts["Eyes"], surfaces["Skin"]["diffuseTexture"])
        hat, middle, crown = cap(fine, parts["Eyes"])
        tuck_hair(parts["Hair"], middle, crown)
        hat.append(hair_cards(parts["Hair"], crown, middle))
        surfaces["HairCards"] = {"diffuseTexture": os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                                                                "SourceArt", "Generated", "People", "T_P_HairStrands.png")}
        extra, hidden = gear(cloth, fine, parts["Eyes"])
        everything += hat + extra
        # Shirt and trousers are one piece with one picture. As two materials they can have two colors.
        low = cloth.points[:, 2] < BELT
        everything.remove(cloth)
        trousers = [all(low[v] for v in f) for f in cloth.faces]
        for slot, wanted in (("Trousers", True), ("Shirt", False)):
            chosen = [i for i, t in enumerate(trousers) if t == wanted and not all(hidden[v] for v in cloth.faces[i])]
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
    plain = {"Leather": (0.015, 0.013, 0.012), "Metal": (0.5, 0.48, 0.45), "Plastic": (0.02, 0.02, 0.022), "Cap": (0.012, 0.016, 0.03), "Vest": (0.014, 0.015, 0.018), "Webbing": (0.02, 0.021, 0.025), "Cargo": (0.02, 0.022, 0.03)}
    tint = {"Undershirt": (0.03, 0.03, 0.035), "Cloth_toigo_gloves_short": (0.2, 0.2, 0.2), "Cloth_toigo_ankle_boots_male": (0.15, 0.13, 0.12), "Trousers": (0.25, 0.25, 0.28), "Shirt": (0.5, 0.55, 0.65)}.get(slot)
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
        if slot == "Skin" and "normalmapTexture" in textures:
            bumps, normal = nodes.new("ShaderNodeTexImage"), nodes.new("ShaderNodeNormalMap")
            bumps.image = bpy.data.images.load(textures["normalmapTexture"], check_existing=False)
            bumps.image.colorspace_settings.name = "Non-Color"
            links.new(bumps.outputs["Color"], normal.inputs["Color"])
            links.new(normal.outputs["Normal"], shader.inputs["Normal"])
            shader.inputs["Roughness"].default_value = 0.45
        if slot in ("Hair", "HairCards", "Brows", "Lashes", "Eyes"):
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
    for view, (spot, target, lens) in {"front": ((0.9, -3.2, 1.2), (0, 0, 0.93), 50), "back": ((-1.0, 3.2, 1.4), (0, 0, 0.93), 50), "face": ((0.25, -0.95, 1.68), (0, 0, 1.64), 70), "chest": ((-0.35, -1.5, 1.45), (0, 0, 1.27), 62)}.items():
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
