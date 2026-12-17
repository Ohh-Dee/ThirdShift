"""The lost places: a forest, an endless office and a parking garage. build_systems_level.py puts them in the level.

They lie far away from the building and 60 m lower, in the same level. That way there is no loading screen, and the
fog, which only exists down there, never reaches the building.

Each place has: a wall with a copy of the shift room's panel (where the player arrives), four spots where the exit
door can stand, and enemies that only wake up when the player comes.
"""
import math
import random

import unreal

import ts_common as ts
import ts_kit as kit
from ts_level import BLUEPRINTS, nav_bounds, piece, place

DEPTH = -6000
FOREST, MAZE, GARAGE = (0, 30000, DEPTH), (20000, 30000, DEPTH), (40000, 30000, DEPTH)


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


def forest(back):
    rng = random.Random(1313)
    half = 4000
    ox, oy, oz = FOREST
    for x in (-2000, 2000):
        for y in (-2000, 2000):
            piece("Forest_Ground_%d_%d" % (x, y), "SM_Ground_4000", (ox + x, oy + y, oz), folder="Lost/Forest")
    border("Forest", FOREST, half - 150, half - 150)

    exits = [(3100, 2700, 200), (-3200, 2500, -60), (3000, -2800, 130), (-3000, -2900, 40)]
    keep_free = [(0, 120, 520)] + [(x, y, 420) for x, y, _ in exits]   # Where the player arrives, and the exits.

    def free(x, y, room):
        return all(math.hypot(x - a, y - b) > r for a, b, r in keep_free) and all(math.hypot(x - a, y - b) > room for a, b in taken)
    taken = []
    count = 0
    while count < 330:
        x, y = rng.uniform(-half + 60, half - 60), rng.uniform(-half + 60, half - 60)
        edge = max(abs(x), abs(y)) > half - 500
        if not free(x, y, 130 if edge else 270):
            if rng.random() < 0.002:
                break
            continue
        taken.append((x, y))
        tree = piece("Forest_Tree_%d" % count, "SM_ForestTree_" + rng.choice("AABCC"), (ox + x, oy + y, oz), rng.uniform(0, 360), "Lost/Forest")
        size = rng.uniform(0.85, 1.2)
        tree.set_actor_scale3d(unreal.Vector(size, size, size))
        count += 1
    for kind, amount, room in (("SM_Rock_A", 34, 130), ("SM_Rock_B", 14, 170), ("SM_FallenTrunk", 12, 190), ("SM_Stump", 22, 100), ("SM_Fern_A", 170, 60), ("SM_Fern_B", 170, 60)):
        for i in range(amount):
            for _ in range(30):
                x, y = rng.uniform(-half + 200, half - 200), rng.uniform(-half + 200, half - 200)
                if free(x, y, room):
                    thing = piece("Forest_%s_%d" % (kind[3:], i), kind, (ox + x, oy + y, oz), rng.uniform(0, 360), "Lost/Forest")
                    if "Fern" in kind:
                        size = rng.uniform(0.7, 1.5)
                        thing.set_actor_scale3d(unreal.Vector(size, size, size))
                        thing.static_mesh_component.set_editor_property("cast_shadow", False)
                    break
    # Office things that got lost here too.
    for mesh, x, y, yaw in (("SM_OfficeDesk", 900, 1500, 30), ("SM_OfficeChair", 800, 1420, 200), ("SM_FilingCabinet", -1600, 900, 75), ("SM_WaterCooler", -900, -1900, 10), ("SM_CRTMonitor", 2100, -900, 50)):
        piece("Forest_Lost_" + mesh[3:], mesh, (ox + x, oy + y, oz), yaw, "Lost/Forest")

    # The wall with the panel: as wide as in the shift room, so the swap does not show.
    for mesh, spot, yaw in kit.wall(-400, 0, 400, 0):
        piece("Forest_Wall_%d" % spot[0], mesh, (ox + spot[0], oy + spot[1], oz), yaw, "Lost/Forest")
    # The lamp of the shift room came along. It hangs in the air, so the light on the panel does not change.
    place("BP_NightCeilingLight", "Forest_Lamp", (ox, oy + 390, oz + kit.HEIGHT), folder="Lost/Forest")
    moon = place(unreal.SpotLight, "Forest_Moon", (ox - 3500, oy - 5200, oz + 9000), 0, "Lost/Forest")
    moon.set_actor_rotation(unreal.Rotator(roll=0, pitch=-57, yaw=56), False)
    ts.set_all(moon.spot_light_component, intensity_units=unreal.LightUnits.CANDELAS, intensity=90000.0, attenuation_radius=20000.0, outer_cone_angle=38.0, inner_cone_angle=34.0,
               light_color=unreal.Color(r=150, g=185, b=255), volumetric_scattering_intensity=1.5)
    moon.spot_light_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    noise("Forest", FOREST, "Wind_Loop")
    nav_bounds((ox, oy, oz + 150), (2 * half, 2 * half, 600))
    return arrival("Forest", FOREST, (0, 13), 90, exits, back,
                   [(1500, 1400, "BP_NightEnemy", 2), (-1700, 300, "BP_NightEnemy", 2), (300, -2000, "BP_NightEyeCarrier", 1)])


def maze(back):
    """A maze of office walls. First every cell gets connected, then some walls go, so there are ways around."""
    rng = random.Random(77)
    cells, size = 9, 400
    ox, oy, oz = MAZE[0] - cells * size / 2, MAZE[1] - cells * size / 2, MAZE[2]
    for i in range(3):
        for k in range(3):
            middle = (ox + 600 + i * 1200, oy + 600 + k * 1200)
            piece("Maze_Floor_%d_%d" % (i, k), "SM_Floor_1200", (*middle, oz), folder="Lost/Maze")
            piece("Maze_Ceiling_%d_%d" % (i, k), "SM_Ceiling_1200", (*middle, oz + kit.HEIGHT), folder="Lost/Maze")
    opened, seen, trail = set(), {(4, 0)}, [(4, 0)]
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
    walls = []
    for x in range(cells):
        for y in range(cells):
            for a, b, spot, yaw in ((1, 0, ((x + 1) * size, (y + 0.5) * size), 0), (0, 1, ((x + 0.5) * size, (y + 1) * size), 90)):
                other = (x + a, y + b)
                outside = other[0] >= cells or other[1] >= cells
                if outside or (frozenset(((x, y), other)) not in opened and rng.random() > 0.22):
                    walls.append((spot, yaw))
    for i in range(cells):
        walls += [((0, (i + 0.5) * size), 0), (((i + 0.5) * size, 0), 90)]
    for i, ((x, y), yaw) in enumerate(walls):
        piece("Maze_Wall_%d" % i, "SM_Wall_400", (ox + x, oy + y, oz), yaw, "Lost/Maze")
    for x in range(cells):
        for y in range(cells):
            if (x, y) == (4, 0) or (x + y) % 2 == 0 and rng.random() < 0.75:  # Always one above the panel.
                place("BP_NightCeilingLight_Broken" if rng.random() < 0.4 and (x, y) != (4, 0) else "BP_NightCeilingLight", "Maze_Light_%d_%d" % (x, y),
                      (ox + (x + 0.5) * size, oy + (y + 0.5) * size, oz + kit.HEIGHT), folder="Lost/Maze")
            if rng.random() < 0.3 and (x, y) not in ((4, 0), (0, 8), (8, 8), (0, 3), (8, 4)):
                mesh = rng.choice(("SM_OfficeChair", "SM_OfficeDesk", "SM_WaterCooler", "SM_FilingCabinet"))
                piece("Maze_Thing_%d_%d" % (x, y), mesh, (ox + (x + 0.5) * size + rng.choice((-110, 110)), oy + (y + 0.5) * size + rng.choice((-110, 110)), oz), rng.uniform(0, 360), "Lost/Maze")
    noise("Maze", MAZE, "Drone_Loop")
    nav_bounds((MAZE[0], MAZE[1], oz + 150), (cells * size, cells * size, 500))

    def cell(x, y):
        return ((x + 0.5) * size - cells * size / 2, (y + 0.5) * size - cells * size / 2)
    edge = cells * size / 2
    exits = [(cell(0, 8)[0], edge - 40, -90), (cell(8, 8)[0], edge - 40, -90), (-edge + 40, cell(0, 3)[1], 0), (edge - 40, cell(8, 4)[1], 180)]
    return arrival("Maze", MAZE, (0, -edge + 10), 90, exits, back,
                   [(*cell(2, 5), "BP_NightMannequin", 1), (*cell(6, 6), "BP_NightMannequin", 1), (*cell(4, 7), "BP_NightEyeCarrier", 1)])


def garage(back):
    rng = random.Random(404)
    half_x, half_y = 3000, 1800
    ox, oy, oz = GARAGE
    for x in range(-2400, 2401, 1200):
        for y in range(-1200, 1201, 1200):
            floor = piece("Garage_Floor_%d_%d" % (x, y), "SM_Floor_1200", (ox + x, oy + y, oz), folder="Lost/Garage")
            floor.static_mesh_component.set_material(0, material("Asphalt"))
            roof = piece("Garage_Ceiling_%d_%d" % (x, y), "SM_Ceiling_1200", (ox + x, oy + y, oz + kit.HEIGHT), folder="Lost/Garage")
            roof.static_mesh_component.set_material(0, material("Concrete"))
    walls = kit.wall(-half_x, -half_y, half_x, -half_y) + kit.wall(-half_x, half_y, half_x, half_y) \
        + kit.wall(-half_x, -half_y, -half_x, half_y) + kit.wall(half_x, -half_y, half_x, half_y)
    for i, (mesh, spot, yaw) in enumerate(walls):
        wall = piece("Garage_Wall_%d" % i, mesh, (ox + spot[0], oy + spot[1], oz), yaw, "Lost/Garage")
        # The wall with the panel stays an office wall, or the swap would show at once.
        if not (spot[1] == -half_y and abs(spot[0]) < 600):
            for k, slot in enumerate(wall.static_mesh_component.get_material_slot_names()):
                if str(slot) in ("Wall", "WallLower"):
                    wall.static_mesh_component.set_material(k, material("Brick"))
    for x in range(-2400, 2401, 800):
        for y in (-900, 0, 900):
            piece("Garage_Column_%d_%d" % (x, y), "SM_GarageColumn", (ox + x, oy + y, oz), folder="Lost/Garage")
    for i, x in enumerate(range(-2600, 2601, 400)):
        for y, yaw in ((-450, 90), (450, -90), (1400, 90)):
            if x % 800 != 600 and rng.random() < 0.42:
                car = piece("Garage_Car_%d_%d" % (x, y), "SM_Car", (ox + x, oy + y, oz), yaw + rng.uniform(-6, 6), "Lost/Garage")
                paint = rng.choice(("CarPaint", "Beige", "RedPaint", "Trim"))
                car.static_mesh_component.set_material(0, material(paint))
    for i, (x, y) in enumerate(((0, -1400), (-1200, -1300), (-2400, -1200), (1200, -1300), (2400, -1200), (-2400, 0), (-1200, 0), (0, 0), (1200, 0), (2400, 0), (-2000, 1200), (-700, 1200), (700, 1200), (2000, 1200))):
        place("BP_NightCeilingLight_Broken" if i in (2, 4, 8, 10, 13) else "BP_NightCeilingLight", "Garage_Light_%d" % i, (ox + x, oy + y, oz + kit.HEIGHT), folder="Lost/Garage")
    noise("Garage", GARAGE, "Drone_Loop")
    nav_bounds((ox, oy, oz + 150), (2 * half_x, 2 * half_y, 500))
    exits = [(-half_x + 40, 1000, 0), (half_x - 40, 1000, 180), (-1200, half_y - 40, -90), (1600, half_y - 40, -90)]
    return arrival("Garage", GARAGE, (0, -half_y + 10), 90, exits, back,
                   [(-2400, 200, "BP_NightEnemy", 1), (2300, 300, "BP_NightEnemy", 2), (300, 1500, "BP_NightEyeCarrier", 1)])


def build(back):
    fog()
    return [forest(back), maze(back), garage(back)]
