"""The lost places: a forest, an endless office, an old factory, the arctic and a pine wood in the rain. build_systems_level.py puts them in the level.

They lie far away from the building and 60 m lower, in the same level. That way there is no loading screen, and the
fog, which only exists down there, never reaches the building.

Each place has: a free spot in the middle for the copy of the shift room (ALostPlace makes it when the player comes), a
copy of its panel, four spots where the exit door can stand, and enemies that only wake up when the player comes.
"""
import math
import os
import random
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import terrain

import ts_common as ts
import ts_kit as kit
from ts_level import BLUEPRINTS, nav_bounds, piece, place, scatter

DEPTH = -6000
FOREST, MAZE, HALL = (0, 30000, DEPTH), (20000, 30000, DEPTH), (40000, 30000, DEPTH)
# Far apart (1.1 km): at 300 m Oscar saw the trees of the forest standing in the arctic sky.
ARCTIC, PINES = (0, 140000, DEPTH), (0, 250000, DEPTH)
PANEL = (0, -390)       # As in the shift room. The copy of that room then stands exactly around the middle of the place.
LOWER = 4               # The ground lies this much lower than the floor of the room, or the two would flicker.

# From the Fab packs. They are not on GitHub, so this only points to them.
PLACE = "/Game/OvergrownFactoryENV/"
BUILDING, PROPS, PLANTS = PLACE + "Meshes/Architecture/", PLACE + "Meshes/Props/", PLACE + "Meshes/Foliage/"
NATURE = "/Game/Advanced_Auto_Material/Models/"
SHRUBS = "/Game/GV_FreeShrubsPack/Meshes/Shrubs/Wind/Shrub_%s/GV_Vol7_Shrub_%s_full_type1%s"
OFFICE = kit.OFFICE_PACK + "VOL11_ModularOffice/Meshes/SM_OfficeModule_"


def material(name):
    return ts.load(ts.GENERATED + "/Materials/MI_TS_" + name)


def arrival(name, origin, spot, yaw, exits, back, spawners, ground=lambda x, y: 0, **more):
    """spot and yaw: the panel. exits: (x, y, yaw) of the door, whose front looks along +X. All relative to origin. ground(x, y): its height."""
    def at(x, y, z=0):
        return (origin[0] + x, origin[1] + y, origin[2] + z)
    folder = "Lost/" + name
    place("BP_NightPanelCopy", name + "_Panel", at(*spot, 140), yaw, folder)
    door = place("BP_NightExitDoor", name + "_ExitDoor", at(*exits[0][:2], ground(*exits[0][:2])), exits[0][2], folder)
    spots = [place(unreal.TargetPoint, "%s_ExitSpot_%d" % (name, i), at(x, y, ground(x, y)), turn, folder) for i, (x, y, turn) in enumerate(exits)]
    made = []
    for i, (x, y, enemy, count) in enumerate(spawners):
        made.append(place(unreal.EnemySpawner, "%s_Spawner_%d" % (name, i), at(x, y, ground(x, y)), 0, folder, max_alive=count,
                          enemy_class=ts.load(BLUEPRINTS + enemy).generated_class(),
                          spawn_on_timer=False, bosses_come_here=False, reacts_to_blackout=False))
    return place("BP_NightLostPlace", "Lost_" + name, at(*spot, 140), yaw, folder, exit_door=door, exit_spots=spots, return_point=back, spawners=made, **more)


def border(name, origin, half_x, half_y):
    """Invisible walls, so nobody walks off the edge of the world."""
    for i, (x, y, sx, sy) in enumerate(((half_x, 0, 1, half_y / 50), (-half_x, 0, 1, half_y / 50), (0, half_y, half_x / 50, 1), (0, -half_y, half_x / 50, 1))):
        wall = place(unreal.StaticMeshActor, "%s_Edge_%d" % (name, i), (origin[0] + x, origin[1] + y, origin[2] + 300), 0, "Lost/" + name)
        wall.static_mesh_component.set_static_mesh(ts.load(ts.CUBE))
        wall.set_actor_scale3d(unreal.Vector(sx, sy, 8))
        wall.set_actor_hidden_in_game(True)
        wall.static_mesh_component.set_editor_property("cast_shadow", False)


def noise(name, origin, sound):
    actor = place(unreal.AmbientSound, name + "_Sound", (origin[0], origin[1], origin[2] + 200), 0, "Lost/" + name)
    actor.get_component_by_class(unreal.AudioComponent).set_editor_property("sound", ts.load(ts.GENERATED + "/Audio/SFX_" + sound))


def fog():
    actor = place(unreal.ExponentialHeightFog, "Lost_Fog", (20000, 30000, DEPTH), 0, "Lost")
    ts.set_all(actor.get_component_by_class(unreal.ExponentialHeightFogComponent), fog_density=0.10, fog_height_falloff=1.2,
               fog_inscattering_luminance=unreal.LinearColor(0.010, 0.016, 0.022, 1), enable_volumetric_fog=True,
               volumetric_fog_scattering_distribution=0.4, volumetric_fog_extinction_scale=1.0, volumetric_fog_distance=6000.0)


def free_spots(rng, half_x, half_y, amount, room, taken, keep_free):
    """Random spots that are at least "room" away from each other and from everything in taken (x, y, radius)."""
    found = []
    for _ in range(amount * 40):
        if len(found) == amount:
            break
        x, y = rng.uniform(-half_x, half_x), rng.uniform(-half_y, half_y)
        if all(math.hypot(x - a, y - b) > r + room * 0.5 for a, b, r in keep_free) and all(math.hypot(x - a, y - b) > room + r for a, b, r in taken):
            taken.append((x, y, 0))
            found.append((x, y))
    return found


def forest(back):
    """The copy of the room stands in the middle of it. The only light is the moon, and the red lamp above the exit."""
    rng = random.Random(1313)
    half = 4000
    ox, oy, oz = FOREST
    for x in (-2000, 2000):
        for y in (-2000, 2000):
            piece("Forest_Ground_%d_%d" % (x, y), "SM_Ground_4000", (ox + x, oy + y, oz - LOWER), folder="Lost/Forest")
    border("Forest", FOREST, half - 150, half - 150)

    exits = [(3100, 2700, 200), (-3200, 2500, -60), (3000, -2800, 130), (-3000, -2900, 40)]
    spawners = [(1500, 1400, "BP_NightEnemy", 3), (-1700, 300, "BP_NightEnemy", 3), (300, -2000, "BP_NightEyeCarrier", 1), (1300, -1500, "BP_NightEnemy", 3), (-900, 2300, "BP_NightEnemy", 3)]
    keep_free = [(0, 0, 680)] + [(x, y, 420) for x, y, _ in exits] + [(x, y, 130) for x, y, _, _ in spawners]
    taken, groups = [], []

    def plant(meshes, amount, room, sizes, solid, shadow=True, cull=0, deeper=0.0, where=None):
        """Spread one kind of plant. deeper: how far it sinks into the ground. where: its own list of used spots."""
        spots = free_spots(rng, half - 120, half - 120, amount, room, taken if where is None else where, keep_free)
        for i, mesh in enumerate(meshes):
            mine = [(x, y, -LOWER - deeper, rng.uniform(0, 360), rng.uniform(*sizes)) for x, y in spots[i::len(meshes)]]
            groups.append((mesh, mine, solid, shadow, cull))
        return spots
    trunks = [kit.MESHES + "SM_ForestTree_" + c for c in "ABC"]
    shrubs = [SHRUBS % (c, c, end) for c, end in (("C", ""), ("D", ""), ("E", "_A"), ("F", "_B"), ("G", "_C"), ("H", "_D"), ("I", ""))]
    rocks = [NATURE + "Rocks/SM_rock_moss_set_02_rock" + n for n in ("07", "08", "09", "13")]
    plant([PLANTS + "SM_OakTrees_01"], 46, 620, (0.75, 1.15), True, shadow=False, deeper=10)
    # 10.10: the pack's oaks are not Nanite and filled the shadow map's job queue. Our Nanite stand-ins cast their shadows.
    groups.append((kit.MESHES + "SM_OakShadow", groups[-1][1], False, True, 0, None, True))
    plant(trunks, 190, 260, (0.85, 1.2), True)
    plant(shrubs, 90, 250, (0.45, 0.9), False)
    plant(rocks, 60, 130, (0.8, 2.2), True)
    plant([NATURE + "Boulders/SM_boulder_01_1k"], 14, 200, (1.0, 2.4), True)
    plant([kit.MESHES + "SM_FallenTrunk"], 12, 200, (1, 1), True)
    plant([kit.MESHES + "SM_Stump"], 18, 110, (1, 1), True)
    low = []                                  # Small plants may stand against a tree, so they keep their own list.
    plant([SHRUBS % ("A", "A", ""), SHRUBS % ("B", "B", "")], 110, 160, (0.5, 1.0), False, where=low)
    plant([NATURE + "Bushes/shrub_02/SM_shrub_02_" + c for c in "abcd"], 260, 90, (0.5, 1.1), False, False, 4000, where=low)
    plant([PLANTS + "SM_Plant_A_0%d" % i for i in (1, 2, 3)], 260, 70, (0.5, 1.0), False, False, 3000, where=low)
    # Grass grows in tufts, so first pick the tufts.
    blades = []
    for x, y in free_spots(rng, half - 150, half - 150, 420, 110, [], [(a, b, r * 0.75) for a, b, r in keep_free]):
        for _ in range(rng.randint(6, 13)):
            blades.append((x + rng.gauss(0, 55), y + rng.gauss(0, 55), -LOWER, rng.uniform(0, 360), rng.uniform(0.7, 1.7)))
    for i in (0, 1):
        groups.append((PLANTS + "SM_B_Grass_0%d" % (i + 1), blades[i::2], False, False, 2600))
    scatter("Forest_Plants", FOREST, groups, "Lost/Forest")

    # Office things that got lost here too.
    for mesh, x, y, yaw in (("SM_OfficeDesk", 900, 1500, 30), ("SM_OfficeChair", 800, 1420, 200), ("SM_FilingCabinet", -1600, 900, 75), ("SM_WaterCooler", -900, -1900, 10), ("SM_CRTMonitor", 2100, -900, 50)):
        piece("Forest_Lost_" + mesh[3:], mesh, (ox + x, oy + y, oz - LOWER), yaw, "Lost/Forest")
    place("BP_NightPills", "Forest_Pills", (ox + 905, oy + 1495, oz - LOWER + 75), 10, "Lost/Forest")       # 11.7: on the lost desk.
    place("BP_NightMedkit", "Forest_Medkit", (ox - 1540, oy + 960, oz - LOWER), 40, "Lost/Forest")      # By the lost cabinet.
    moon = place(unreal.SpotLight, "Forest_Moon", (ox - 3500, oy - 5200, oz + 9000), 0, "Lost/Forest")
    moon.set_actor_rotation(unreal.Rotator(roll=0, pitch=-57, yaw=56), False)
    ts.set_all(moon.spot_light_component, intensity_units=unreal.LightUnits.CANDELAS, intensity=150000.0, attenuation_radius=20000.0, outer_cone_angle=38.0, inner_cone_angle=34.0,
               light_color=unreal.Color(r=150, g=185, b=255), volumetric_scattering_intensity=1.5)
    moon.spot_light_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    noise("Forest", FOREST, "Wind_Loop")
    nav_bounds((ox, oy, oz + 150), (2 * half, 2 * half, 600))
    return arrival("Forest", FOREST, PANEL, 90, exits, back, spawners)


def maze(back):
    """An office without end. First every cell gets connected, then some walls go, so there are ways around.

    The copy of the room fills the middle of the 3 x 3 cells in the center, with a way around it.
    """
    rng = random.Random(77)
    cells, size, middle = 11, 400, 5
    ox, oy, oz = MAZE[0] - cells * size / 2, MAZE[1] - cells * size / 2, MAZE[2]
    center = [(x, y) for x in (middle - 1, middle, middle + 1) for y in (middle - 1, middle, middle + 1)]
    count = 0

    def add(mesh, x, y, yaw, z=0.0):
        # Loose pieces and no scatter(): the materials of this pack do not work on mass copies.
        nonlocal count
        count += 1
        return piece("Maze_%s_%d" % (mesh.split("/")[-1][3:], count), mesh, (ox + x, oy + y, oz + z), yaw, "Lost/Maze")
    carpet = ts.load(kit.OFFICE_PACK + "VOL11_ModularOffice/Materials/MI_Carpet_01a")
    for x in range(cells):
        for y in range(cells):
            for px in (100, 300):
                for py in (100, 300):
                    add(kit.MESHES + "SM_Floor_200", x * size + px, y * size + py, 0, -LOWER).static_mesh_component.set_material(0, carpet)
            if max(abs(x - middle), abs(y - middle)) > 1:
                add(kit.OFFICE_PACK + "VOL7/Meshes/SM_Drop_Ceiling_400_01" + rng.choices("acd", (80, 12, 8))[0], x * size, y * size, 0, kit.HEIGHT)
    for x in range(-3, 3):                    # Around the room in the middle. The room brings its own ceiling.
        for y in range(-3, 3):
            if x in (-3, 2) or y in (-3, 2):
                mesh, spot, yaw = kit.ceiling(cells * size / 2 + x * 200 + 100, cells * size / 2 + y * 200 + 100, rng)
                add(mesh, *spot, yaw, kit.HEIGHT)
    opened = {frozenset((a, b)) for a in center for b in center if abs(a[0] - b[0]) + abs(a[1] - b[1]) == 1}
    seen, trail = set(center), list(center)
    while trail:
        x, y = trail[-1]
        ways = [(x + a, y + b) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)) if 0 <= x + a < cells and 0 <= y + b < cells and (x + a, y + b) not in seen]
        if not ways:
            trail.pop()
            continue
        step = rng.choice(ways)
        opened.add(frozenset((trail[-1], step)))
        seen.add(step)
        trail.append(step)
    # The wall pieces are 400 long with their pivot at one end. Some have windows: you see what is coming, and it sees you.
    inside = [OFFICE + "Wall_4m_01" + c for c in "abc"]
    for x in range(cells):
        for y in range(cells):
            for a, b, spot, yaw in ((1, 0, ((x + 1) * size, y * size), 90), (0, 1, (x * size, (y + 1) * size), 0)):
                other = (x + a, y + b)
                if other[0] >= cells or other[1] >= cells:
                    add(inside[0], *spot, yaw)
                elif frozenset(((x, y), other)) not in opened and rng.random() > 0.24:
                    add(rng.choices(inside, (5, 3, 2))[0], *spot, yaw)
    for i in range(cells):
        add(inside[0], 0, i * size, 90)
        add(inside[0], i * size, 0, 0)
    exit_cells = ((0, 10), (10, 10), (0, 3), (10, 4))
    for x in range(cells):
        for y in range(cells):
            if (x, y) in center:
                continue
            if (x + y) % 2 == 0 and rng.random() < 0.75:
                place("BP_NightCeilingLight_Broken" if rng.random() < 0.4 else "BP_NightCeilingLight", "Maze_Light_%d_%d" % (x, y),
                      (ox + (x + 0.5) * size, oy + (y + 0.5) * size, oz + kit.HEIGHT), folder="Lost/Maze")
            if rng.random() < 0.42 and (x, y) not in exit_cells:
                mesh = rng.choice(("SM_OfficeChair", "SM_OfficeDesk", "SM_WaterCooler", "SM_FilingCabinet", PROPS + "SM_CardBox_01", OFFICE + "Divider_2m_01a", OFFICE + "Divider_1m_01a"))
                piece("Maze_Thing_%d_%d" % (x, y), mesh, (ox + (x + 0.5) * size + rng.choice((-110, 110)), oy + (y + 0.5) * size + rng.choice((-110, 110)), oz - LOWER + (18 if "CardBox" in mesh else 0)),
                      rng.uniform(0, 360), "Lost/Maze")
    noise("Maze", MAZE, "Drone_Loop")
    nav_bounds((MAZE[0], MAZE[1], oz + 150), (cells * size, cells * size, 500))

    def cell(x, y):
        return ((x + 0.5) * size - cells * size / 2, (y + 0.5) * size - cells * size / 2)
    edge = cells * size / 2
    exits = [(cell(0, 10)[0], edge - 45, -90), (cell(10, 10)[0], edge - 45, -90), (-edge + 45, cell(0, 3)[1], 0), (edge - 45, cell(10, 4)[1], 180)]
    return arrival("Maze", MAZE, PANEL, 90, exits, back,
                   [(*cell(2, 8), "BP_NightMannequin", 1), (*cell(8, 8), "BP_NightMannequin", 1), (*cell(5, 9), "BP_NightEyeCarrier", 1), (*cell(1, 1), "BP_NightEnemy", 3), (*cell(9, 2), "BP_NightEnemy", 3), (*cell(1, 6), "BP_NightEnemy", 2)])


def factory(back):
    """An old factory hall, 8 m high. Plants grow in, and the moon shines through the windows."""
    rng = random.Random(404)
    half_x, half_y = 3200, 2400
    ox, oy, oz = HALL
    for x in range(-3000, 3001, 1200):
        for y in range(-1800, 1801, 1200):
            floor = piece("Factory_Floor_%d_%d" % (x, y), "SM_Floor_1200", (ox + x, oy + y, oz - LOWER), folder="Lost/Factory")
            floor.static_mesh_component.set_material(0, ts.load(PLACE + "Material/MI_ConcreteGrunge"))
            roof = piece("Factory_Roof_%d_%d" % (x, y), "SM_Ceiling_1200", (ox + x, oy + y, oz + 800 - LOWER), folder="Lost/Factory")
            roof.static_mesh_component.set_material(0, material("RoofSheet"))
    groups = {}

    def add(mesh, x, y, z, yaw, solid=True):
        groups.setdefault((mesh, solid), []).append((x, y, z - LOWER, yaw, 1))
    # The walls: 400 x 400 pieces, two rows high. Their pivot is at the right end, so they run from there to -X.
    for row in (0, 400):
        pieces = [(x + 400, side * half_y, 0) for x in range(-half_x, half_x, 400) for side in (-1, 1)] + [(side * half_x, y + 400, 90) for y in range(-half_y, half_y, 400) for side in (-1, 1)]
        for x, y, yaw in pieces:
            add(BUILDING + ("SM_Wall_Windows_0%d" % rng.choice((1, 2)) if row and rng.random() < 0.7 else "SM_Wall_01_400CM"), x, y, row, yaw)
    for x in range(-2400, 2401, 800):
        for y in (-1200, 1200):
            for row in (0, 400):
                add(PROPS + "SM_PillerBig_400CM", x, y, row, 0)
        for y in range(-2000, 2401, 400):
            add(BUILDING + "SM_SteelBeam_01", x, y, 770, 90, False)

    exits = [(-half_x + 45, 1400, 0), (half_x - 45, 1600, 180), (-1200, half_y - 45, -90), (2000, -half_y + 45, 90)]
    spawners = [(-2700, -1900, "BP_NightEnemy", 3), (2700, 300, "BP_NightEnemy", 3), (400, 2000, "BP_NightEyeCarrier", 1), (1500, -2000, "BP_NightEnemy", 2), (-1700, 2100, "BP_NightEnemy", 3)]
    keep_free = [(0, 0, 700)] + [(x, y, 330) for x, y, _ in exits] + [(x, y, 150) for x, y, _, _ in spawners]
    taken = [(x, y, 40) for x in range(-2400, 2401, 800) for y in (-1200, 1200)]
    big = (("SM_ShippingContainer_01", 4, 360), ("SM_ShippingContainer_02", 3, 360), ("SM_ShippingContainer_03", 3, 360), ("SM_LightTruck_01", 1, 400), ("SM_DieselGenerator_01", 2, 270),
           ("SM_MetalLathe_Machinery_01", 3, 270), ("SM_Industrial_HydraulicPress_01", 3, 170), ("SM_Industrial_PumpMotorSkid_01", 2, 200), ("SM_Forklift_Diesel_01", 3, 160),
           ("SM_WoodenCableDrum_01", 4, 120), ("SM_WaterTank", 5, 90), ("SM_WoodenCrate_01", 12, 100), ("SM_Barrel_02", 18, 55), ("SM_Tyres_01", 6, 70), ("SM_TrolleyCart_01", 4, 120), ("SM_WoodCrate_01", 8, 90))
    for mesh, amount, radius in big:
        for _ in range(amount):
            for _ in range(200):
                x, y = rng.uniform(-half_x + radius, half_x - radius), rng.uniform(-half_y + radius, half_y - radius)
                # 110 cm between things, or the enemies (and you) get stuck.
                if all(math.hypot(x - a, y - b) > r + radius for a, b, r in keep_free) and all(math.hypot(x - a, y - b) > r + radius + 110 for a, b, r in taken):
                    taken.append((x, y, radius))
                    turn = rng.choice((0, 90, 180, 270)) + rng.uniform(-7, 7)
                    add(PROPS + mesh, x, y, {"SM_WoodenCableDrum_01": 86, "SM_Tyres_01": 46}.get(mesh, 0), turn)
                    if mesh == "SM_LightTruck_01":
                        break
                    if mesh == "SM_WoodCrate_01":                    # Pallets lie on a pile, with a box on top.
                        for k in (1, 2):
                            add(PROPS + mesh, x, y, 13 * k, turn + rng.uniform(-4, 4))
                        add(PROPS + "SM_CardBox_01", x, y, 57, turn + 20)
                    break
    for i in range(9):                                               # Shelves along the south wall.
        x = -2900 + i * 330
        if all(math.hypot(x + 150 - a, -half_y + 80 - b) > r + 190 for a, b, r in keep_free + taken):
            add(PROPS + "SM_Wearhouse_Shelf_01", x, -half_y + 110, 0, -90)
    solid = [(mesh, spots, blocks, True, 0) for (mesh, blocks), spots in groups.items()]

    soft = []                                                         # Plants and rubble. They do not block.
    def grow(meshes, amount, sizes, cull, z=0.0):
        spots = [(rng.uniform(-half_x + 30, half_x - 30), rng.uniform(-half_y + 30, half_y - 30)) for _ in range(amount)]
        spots = [s for s in spots if max(abs(s[0]), abs(s[1])) > 420]
        for i, mesh in enumerate(meshes):
            soft.append((mesh, [(x, y, z - LOWER, rng.uniform(0, 360), rng.uniform(*sizes)) for x, y in spots[i::len(meshes)]], False, False, cull))
    grow([PLANTS + "SM_B_Grass_01", PLANTS + "SM_B_Grass_02", PLANTS + "SM_B_Grass_Leaf_01"], 900, (0.5, 1.3), 2600)
    grow([PLANTS + "SM_Plant_A_0%d" % i for i in (1, 2, 3)], 130, (0.5, 1.1), 3500)
    grow([PROPS + "SM_Brick_01", PROPS + "SM_Brick_02"], 160, (1, 1), 2500, 3.0)
    grow([PROPS + "SM_WoodPlake01", PROPS + "SM_WoodPlake02", PROPS + "SM_Bottle_01"], 45, (0.8, 1.2), 3000, 1.0)   # 10.12: was flat cardboard.
    grow([PROPS + "SM_GarbageBud_02"], 120, (1, 1.5), 2000, 0.6)
    ivy = []
    for x in range(-half_x + 200, half_x, 400):
        for side, yaw in ((-1, 90), (1, -90)):
            if rng.random() < 0.6:
                ivy.append((x + rng.uniform(-100, 100), side * (half_y - 18), rng.uniform(250, 520), yaw, rng.uniform(1.2, 2.2)))
    soft.append((PLANTS + "SM_Ivy_01", ivy, False, False, 6000))
    scatter("Factory_Hall", HALL, solid + soft, "Lost/Factory")

    for i, (x, y) in enumerate(((-2400, -1600), (-2400, 400), (-1200, 1700), (1100, -1600), (1100, 1500), (2400, -500), (2500, 1600), (0, -1700), (-900, -900), (1000, 700), (-2500, 2000), (2500, -1900), (-1000, 600), (0, 1150))):
        place("BP_NightCeilingLight_Broken" if i in (1, 4, 5, 10) else "BP_NightCeilingLight", "Factory_Light_%d" % i, (ox + x, oy + y, oz + 440), folder="Lost/Factory") \
            .get_editor_property("light").set_editor_properties({"intensity": 11000.0, "attenuation_radius": 1500.0})      # They hang higher than in an office.
        piece("Factory_LightRod_%d" % i, PROPS + "SM_ElectricWire_01", (ox + x, oy + y, oz + 440), 0, "Lost/Factory").set_actor_scale3d(unreal.Vector(1, 1, 3.3))
    moon = place(unreal.SpotLight, "Factory_Moon", (ox - 2500, oy + 9000, oz + 5200), 0, "Lost/Factory")
    moon.set_actor_rotation(unreal.Rotator(roll=0, pitch=-29, yaw=-75), False)
    ts.set_all(moon.spot_light_component, intensity_units=unreal.LightUnits.CANDELAS, intensity=160000.0, attenuation_radius=20000.0, outer_cone_angle=30.0, inner_cone_angle=26.0,
               light_color=unreal.Color(r=150, g=185, b=255), volumetric_scattering_intensity=0.8)
    moon.spot_light_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    noise("Factory", HALL, "Drone_Loop")
    nav_bounds((ox, oy, oz + 150), (2 * half_x, 2 * half_y, 500))
    return arrival("Factory", HALL, PANEL, 90, exits, back, spawners)


def hills(name, origin):
    """The ground, its invisible walls, and where enemies can walk."""
    ox, oy, oz = origin
    piece(name + "_Ground", "SM_Terrain_" + name, (ox, oy, oz - LOWER), folder="Lost/" + name)
    border(name, origin, terrain.WALK, terrain.WALK)
    nav_bounds((ox, oy, oz + 50), (2 * terrain.WALK, 2 * terrain.WALK, 900))
    return lambda x, y: terrain.height(name, x, y) - LOWER


def moonlight(name, origin, intensity, color, scattering):
    ox, oy, oz = origin
    moon = place(unreal.SpotLight, name + "_Moon", (ox - 3500, oy - 5200, oz + 9000), 0, "Lost/" + name)
    moon.set_actor_rotation(unreal.Rotator(roll=0, pitch=-57, yaw=56), False)
    ts.set_all(moon.spot_light_component, intensity_units=unreal.LightUnits.CANDELAS, intensity=intensity, attenuation_radius=20000.0, outer_cone_angle=38.0,
               inner_cone_angle=34.0, light_color=unreal.Color(r=color[0], g=color[1], b=color[2]), volumetric_scattering_intensity=scattering)
    moon.spot_light_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    return moon


def skylight(name, origin, candelas, color):
    """Faint light from the whole sky, without shadows. Otherwise everything the moon does not reach is black."""
    for i, (x, y) in enumerate(((-1800, 1800), (1800, -1800))):
        glow = place(unreal.PointLight, "%s_Sky_%d" % (name, i), (origin[0] + x, origin[1] + y, origin[2] + 5200), 0, "Lost/" + name)
        glow.point_light_component.set_mobility(unreal.ComponentMobility.MOVABLE)
        ts.set_all(glow.point_light_component, intensity_units=unreal.LightUnits.CANDELAS, intensity=candelas, attenuation_radius=12000.0,
                   light_color=unreal.Color(r=color[0], g=color[1], b=color[2]), cast_shadows=False, volumetric_scattering_intensity=0.0)


class Garden:
    """Spreads things over the hills of one place, never on top of each other, the room, an exit or a spawner."""

    def __init__(self, name, seed, ground, also_free=()):
        plan = terrain.PLACES[name]
        self.rng, self.ground, self.groups, self.taken = random.Random(seed), ground, [], []
        self.keep_free = [(0, 0, 690)] + [(x, y, 430) for x, y, _ in plan["exits"]] + [(x, y, 270) for x, y, _, _ in plan["spawners"]] + list(also_free)

    def plant(self, meshes, amount, room, sizes, solid, shadow=True, cull=0, deeper=0.0, own_list=False, half=terrain.WALK - 60, skin=None):
        spots = free_spots(self.rng, half, half, amount, room, [] if own_list else self.taken, self.keep_free)
        self.add(meshes, spots, sizes, solid, shadow, cull, deeper, skin)

    def add(self, meshes, spots, sizes, solid, shadow=True, cull=0, deeper=0.0, skin=None):
        for i, mesh in enumerate(meshes):
            mine = [(x, y, self.ground(x, y) - deeper, self.rng.uniform(0, 360), self.rng.uniform(*sizes)) for x, y in spots[i::len(meshes)]]
            self.groups.append((mesh, mine, solid, shadow, cull, skin))

    def rim(self, meshes, amount, sizes):
        """Trees on the slope behind the invisible wall. They hide the end of the world. Nobody gets there, so they do not block."""
        spots = []
        while len(spots) < amount:
            x, y = self.rng.uniform(-terrain.HALF, terrain.HALF), self.rng.uniform(-terrain.HALF, terrain.HALF)
            if terrain.WALK + 40 < max(abs(x), abs(y)) < terrain.HALF - 60 and all(math.hypot(x - a, y - b) > 150 for a, b in spots):
                spots.append((x, y))
        self.add(meshes, spots, sizes, False, deeper=25)


def put(name, origin, ground, label, mesh, x, y, yaw=0, z=0.0, size=1.0):
    actor = piece("%s_%s" % (name, label), mesh, (origin[0] + x, origin[1] + y, origin[2] + ground(x, y) + z), yaw, "Lost/" + name)
    if size != 1.0:
        actor.set_actor_scale3d(unreal.Vector(size, size, size))
    return actor


def lamp(name, origin, ground, label, x, y, z, intensity, radius, color):
    light = place(unreal.PointLight, "%s_%s" % (name, label), (origin[0] + x, origin[1] + y, origin[2] + ground(x, y) + z), 0, "Lost/" + name)
    light.point_light_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    ts.set_all(light.point_light_component, intensity=intensity, attenuation_radius=radius, light_color=unreal.Color(r=color[0], g=color[1], b=color[2]), volumetric_scattering_intensity=0.5)


def weather(actor, mesh):
    actor.get_editor_property("weather").set_editor_property("static_mesh", ts.load(kit.MESHES + mesh))
    return actor


def arctic(back):
    """Snowy hills under the northern lights, with a frozen lake and a research station that nobody answers from."""
    name, origin, plan = "Arctic", ARCTIC, terrain.PLACES["Arctic"]
    ox, oy, oz = origin
    ground = hills(name, origin)
    lx, ly, lake = plan["lake"]
    sx, sy, _ = plan["flat"][0]
    piece("Arctic_Ice", "SM_LakeIce", (ox + lx, oy + ly, oz + terrain.LAKE_ICE - LOWER), folder="Lost/Arctic")
    for label, x, yaw in (("Arctic_Lights", 4600, 0), ("Arctic_Lights_2", -4600, 180)):
        lights = piece(label, "SM_Aurora", (ox + x, oy, oz - 1300), yaw, "Lost/Arctic")
        # The engine draws everything, however far. Without a limit the lights hung in the forest's sky, 1.1 km away.
        lights.static_mesh_component.set_editor_property("ld_max_draw_distance", 40000.0)
        lights.static_mesh_component.set_editor_property("cast_shadow", False)

    # The station: three containers around a yard, a radio mast, a generator, and one lamp that still works.
    for label, mesh, x, y, yaw, z in (("Container_0", "SM_ShippingContainer_01", -60, -430, 4, 0), ("Container_1", "SM_ShippingContainer_02", -470, 60, 93, 0), ("Container_2", "SM_ShippingContainer_03", 330, 330, -24, 0),
                                      ("Generator", "SM_DieselGenerator_01", 420, -260, 82, 0), ("Barrel_0", "SM_Barrel_02", 250, -120, 0, 0), ("Barrel_1", "SM_Barrel_02", 320, -80, 70, 0),
                                      ("Barrel_2", "SM_Barrel_02", -310, -250, 30, 0), ("Crate_0", "SM_WoodenCrate_01", -250, 290, 15, 0), ("Crate_1", "SM_WoodenCrate_01", -110, 330, 50, 0),
                                      ("Crate_2", "SM_WoodenCrate_01", -190, 300, 32, 86), ("Drum", "SM_WoodenCableDrum_01", 80, 420, 10, 86)):
        put(name, origin, ground, label, PROPS + mesh, sx + x, sy + y, yaw, z)
    put(name, origin, ground, "Mast", PROPS + "SM_NetworkTower_01", sx + 480, sy + 120, 30)
    put(name, origin, ground, "Lantern", "SM_Lantern", sx - 190, sy + 300, 0, 172)
    lamp(name, origin, ground, "LanternLight", sx - 150, sy + 260, 215, 500.0, 900.0, (255, 150, 70))
    lamp(name, origin, ground, "MastLight", sx + 480, sy + 120, 1400, 1500.0, 900.0, (255, 50, 40))
    place("BP_NightAmmoCan", "Arctic_Ammo", (ox + sx + 120, oy + sy + 60, oz + ground(sx + 120, sy + 60)), 200, "Lost/Arctic")
    place("BP_NightMedkit", "Arctic_Medkit", (ox + sx + 60, oy + sy - 20, oz + ground(sx + 60, sy - 20)), 120, "Lost/Arctic")   # 11.7
    for i, (x, y, yaw, mesh) in enumerate(((-60, -270, 90, "A"), (-330, 80, 0, "A"), (250, 170, 60, "A"), (320, -330, 170, "B"), (-210, 410, 20, "B"), (-640, 20, 180, "A"), (430, 470, 70, "A"), (480, 60, 10, "B"))):
        put(name, origin, ground, "Drift_%d" % i, "SM_SnowDrift_" + mesh, sx + x, sy + y, yaw)

    garden = Garden(name, 1911, ground, [(sx, sy, 760), (lx, ly, lake + 130)])
    trees = [kit.MESHES + "SM_SpruceSnow_" + c for c in "ABC"]
    garden.plant(trees, 120, 330, (0.8, 1.2), True, deeper=8)
    garden.plant([kit.MESHES + "SM_SpruceSnow_D"], 70, 200, (0.5, 1.15), False, deeper=4)
    garden.plant([NATURE + "Rocks/SM_rock_moss_set_02_rock" + n for n in ("07", "08", "09", "13")], 70, 160, (0.8, 2.6), True, skin=material("RockSnow"))
    garden.plant([NATURE + "Boulders/SM_boulder_01_1k"], 26, 240, (1.2, 3.4), True, deeper=12, skin=material("RockSnow"))
    garden.plant([kit.MESHES + "SM_SnowDrift_A", kit.MESHES + "SM_SnowDrift_B"], 150, 150, (0.6, 1.6), True, shadow=False, own_list=True)   # Solid: you walk up and over them.
    garden.rim(trees, 150, (0.9, 1.3))
    scatter("Arctic_Plants", origin, garden.groups, "Lost/Arctic")
    for i, (mesh, x, y, yaw) in enumerate((("SM_OfficeDesk", 900, 850, 25), ("SM_OfficeChair", 800, 900, 190), ("SM_FilingCabinet", -1200, 500, 70), ("SM_WaterCooler", lx + 300, ly + 200, 120))):
        put(name, origin, (lambda a, b: terrain.LAKE_ICE - LOWER) if mesh == "SM_WaterCooler" else ground, "Lost_%d" % i, mesh, x, y, yaw, -6)

    moonlight(name, origin, 95000.0, (150, 190, 255), 0.7)
    skylight(name, origin, 2800.0, (105, 200, 255))
    noise(name, origin, "SnowWind_Loop")
    return weather(arrival(name, origin, PANEL, 90, plan["exits"], back, plan["spawners"], ground), "SM_Snowfall")


def pines(back):
    """A pine wood in a thunderstorm. Somebody camped here. Their lantern still burns."""
    name, origin, plan = "Pines", PINES, terrain.PLACES["Pines"]
    ox, oy, oz = origin
    ground = hills(name, origin)
    cx, cy, _ = plan["flat"][0]
    for i, (x, y, yaw) in enumerate(((-250, -180, 35), (210, -230, 130), (60, 300, -80))):
        put(name, origin, ground, "Tent_%d" % i, "SM_Tent", cx + x, cy + y, yaw)
    for i in range(9):                                                 # Stones around the dead campfire.
        a = i * 2 * math.pi / 9
        put(name, origin, ground, "FireStone_%d" % i, NATURE + "Rocks/SM_rock_moss_set_02_rock08", cx + math.cos(a) * 48, cy + math.sin(a) * 48, i * 70, 4, 0.2)
    for i in range(3):
        put(name, origin, ground, "Seat_%d" % i, "SM_FallenTrunk", cx + math.cos(i * 2.1 + 0.4) * 165, cy + math.sin(i * 2.1 + 0.4) * 165, math.degrees(i * 2.1 + 0.4), -3, 0.45)
    put(name, origin, ground, "Crate", PROPS + "SM_WoodenCrate_01", cx - 60, cy - 330, 20)
    put(name, origin, ground, "Lantern", "SM_Lantern", cx - 50, cy - 320, 0, 85)
    lamp(name, origin, ground, "LanternLight", cx - 30, cy - 280, 125, 420.0, 1000.0, (255, 150, 60))
    put(name, origin, ground, "Lantern_2", "SM_Lantern", cx - 900, cy - 620, 0)
    lamp(name, origin, ground, "LanternLight_2", cx - 900, cy - 620, 45, 220.0, 600.0, (255, 150, 60))
    place("BP_NightAmmoCan", "Pines_Ammo", (ox + cx + 110, oy + cy + 30, oz + ground(cx + 110, cy + 30)), 160, "Lost/Pines")
    place("BP_NightPills", "Pines_Pills", (ox + cx - 85, oy + cy - 340, oz + ground(cx - 60, cy - 330) + 86), 30, "Lost/Pines")   # 11.7: on the crate.

    garden = Garden(name, 1986, ground, [(cx, cy, 520), (cx - 900, cy - 620, 60)])
    trees = [kit.MESHES + "SM_Spruce_" + c for c in "ABC"]
    garden.plant(trees, 185, 290, (0.85, 1.25), True, deeper=8)
    garden.plant([kit.MESHES + "SM_Spruce_D"], 60, 190, (0.4, 1.0), False, deeper=4)
    garden.plant([kit.MESHES + "SM_FallenTrunk"], 14, 200, (0.8, 1.1), True, deeper=4)
    garden.plant([kit.MESHES + "SM_Stump"], 22, 110, (0.8, 1.1), True, deeper=4)
    garden.plant([NATURE + "Rocks/SM_rock_moss_set_02_rock" + n for n in ("07", "08", "09", "13")], 80, 130, (0.7, 2.4), True)
    garden.plant([NATURE + "Boulders/SM_boulder_01_1k"], 16, 220, (1.2, 2.8), True, deeper=12)
    garden.plant([NATURE + "Bushes/shrub_02/SM_shrub_02_" + c for c in "abcd"], 200, 100, (0.4, 0.9), False, False, 4000, own_list=True)
    garden.plant([PLANTS + "SM_Plant_A_0%d" % i for i in (1, 2, 3)], 320, 70, (0.45, 0.95), False, False, 3000, own_list=True)
    tufts = []
    for x, y in free_spots(garden.rng, terrain.WALK - 100, terrain.WALK - 100, 380, 120, [], [(a, b, r * 0.75) for a, b, r in garden.keep_free]):
        tufts += [(x + garden.rng.gauss(0, 60), y + garden.rng.gauss(0, 60)) for _ in range(garden.rng.randint(5, 11))]
    garden.add([PLANTS + "SM_B_Grass_01", PLANTS + "SM_B_Grass_02", PLANTS + "SM_B_Grass_Leaf_01"], tufts, (0.6, 1.5), False, False, 2600)
    garden.rim(trees, 170, (0.95, 1.35))
    scatter("Pines_Plants", origin, garden.groups, "Lost/Pines")
    for i, (mesh, x, y, yaw) in enumerate((("SM_VendingMachine", -1300, 1500, 35), ("SM_OfficeChair", -700, -1000, 110), ("SM_FilingCabinet", 1000, -900, 15))):
        put(name, origin, ground, "Lost_%d" % i, mesh, x, y, yaw, -8)

    skylight(name, origin, 6500.0, (130, 180, 255))
    moon = moonlight(name, origin, 190000.0, (165, 195, 255), 0.9)
    noise(name, origin, "Rain_Loop")
    return weather(arrival(name, origin, PANEL, 90, plan["exits"], back, plan["spawners"], ground, lightning_light=moon), "SM_Rainfall")


def build(back):
    fog()
    return [forest(back), maze(back), factory(back), arctic(back), pines(back)]
