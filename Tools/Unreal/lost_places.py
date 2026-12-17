"""The lost places: a forest, an endless office and an old factory. build_systems_level.py puts them in the level.

They lie far away from the building and 60 m lower, in the same level. That way there is no loading screen, and the
fog, which only exists down there, never reaches the building.

Each place has: a free spot in the middle for the copy of the shift room (ALostPlace makes it when the player comes), a
copy of its panel, four spots where the exit door can stand, and enemies that only wake up when the player comes.
"""
import math
import random

import unreal

import ts_common as ts
import ts_kit as kit
from ts_level import BLUEPRINTS, nav_bounds, piece, place, scatter

DEPTH = -6000
FOREST, MAZE, HALL = (0, 30000, DEPTH), (20000, 30000, DEPTH), (40000, 30000, DEPTH)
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


def arrival(name, origin, spot, yaw, exits, back, spawners):
    """spot and yaw: the panel. exits: (x, y, yaw) of the door, whose front looks along +X. All relative to origin."""
    def at(x, y, z=0):
        return (origin[0] + x, origin[1] + y, origin[2] + z)
    folder = "Lost/" + name
    place("BP_NightPanelCopy", name + "_Panel", at(*spot, 140), yaw, folder)
    door = place("BP_NightExitDoor", name + "_ExitDoor", at(*exits[0][:2]), exits[0][2], folder)
    spots = [place(unreal.TargetPoint, "%s_ExitSpot_%d" % (name, i), at(x, y), turn, folder) for i, (x, y, turn) in enumerate(exits)]
    made = []
    for i, (x, y, enemy, count) in enumerate(spawners):
        made.append(place(unreal.EnemySpawner, "%s_Spawner_%d" % (name, i), at(x, y), 0, folder, max_alive=count,
                          enemy_class=ts.load(BLUEPRINTS + enemy).generated_class(),
                          spawn_on_timer=False, bosses_come_here=False, reacts_to_blackout=False))
    return place("BP_NightLostPlace", "Lost_" + name, at(*spot, 140), yaw, folder, exit_door=door, exit_spots=spots, return_point=back, spawners=made)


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
    spawners = [(1500, 1400, "BP_NightEnemy", 2), (-1700, 300, "BP_NightEnemy", 2), (300, -2000, "BP_NightEyeCarrier", 1)]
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
    plant([PLANTS + "SM_OakTrees_01"], 46, 620, (0.75, 1.15), True, deeper=10)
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
                   [(*cell(2, 8), "BP_NightMannequin", 1), (*cell(8, 8), "BP_NightMannequin", 1), (*cell(5, 9), "BP_NightEyeCarrier", 1), (*cell(1, 1), "BP_NightEnemy", 2)])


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
    spawners = [(-2700, -1900, "BP_NightEnemy", 2), (2700, 300, "BP_NightEnemy", 2), (400, 2000, "BP_NightEyeCarrier", 1)]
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
    grow([PROPS + "SM_DebrisCardBoard_01", PROPS + "SM_DebrisCardBoard_02"], 30, (0.7, 1.2), 3500, 1.0)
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


def build(back):
    fog()
    return [forest(back), maze(back), factory(back)]
