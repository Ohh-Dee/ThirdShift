"""Build walls from the room kit. Works for levels and for Blueprints: it only returns what goes where."""
import ts_common as ts

MESHES = ts.GENERATED + "/Meshes/"
HEIGHT = 300


# Suspended ceilings from a Fab pack: 200 x 200, pivot in the corner. Plain, with an air vent, and with a broken tile.
OFFICE_PACK = "/Game/BUILDINGS/"
CEILINGS = [OFFICE_PACK + "VOL7/Meshes/SM_Drop_Ceiling_200_01" + c for c in "acd"]


def ceiling(x, y, rng, upside_down=False):
    """One ceiling piece around the middle (x, y), as (mesh, (x, y), yaw). Mostly plain ones, each turned at random."""
    turn = rng.randrange(4)
    corner = [(-100, -100), (100, -100), (100, 100), (-100, 100)][turn]
    if upside_down:                          # Rolled over, its Y runs the other way.
        corner = [(-100, 100), (-100, -100), (100, -100), (100, 100)][turn]
    return rng.choices(CEILINGS, (86, 8, 6))[0], (x + corner[0], y + corner[1]), turn * 90


def wall(x1, y1, x2, y2, doors=(), blocked=False, windows=()):
    """Pieces for a straight wall along X or Y, as (mesh name, (x, y, z), yaw).

    doors, windows: positions of 200 cm door and window pieces along the wall. blocked: fill the doors in.
    Every stretch between them must be a multiple of 100 cm.
    """
    along_x = y1 == y2
    start, end = sorted((x1, x2) if along_x else (y1, y2))
    yaw = 90 if along_x else 0  # A kit wall runs along Y, so turn it for a wall along X.

    def spot(position):
        return (position, y1, 0) if along_x else (x1, position, 0)

    pieces, position = [], start
    for door in sorted([*doors, *windows]) + [None]:
        stop = end if door is None else door - 100
        while position < stop:
            size = next((s for s in (400, 200, 100) if position + s <= stop), None)
            if size is None:
                ts.fail("a wall piece of %s cm does not exist" % (stop - position))
            pieces.append(("SM_Wall_%d" % size, spot(position + size / 2), yaw))
            position += size
        if door is not None:
            pieces.append(("SM_WallWindow_200" if door in windows else "SM_WallDoor_200", spot(door), yaw))
            if blocked and door in doors:
                pieces.append(("SM_DoorBlocker", spot(door), yaw))
            position = door + 100
    return pieces
