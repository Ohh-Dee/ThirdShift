"""Build walls from the room kit. Works for levels and for Blueprints: it only returns what goes where."""
import ts_common as ts

MESHES = ts.GENERATED + "/Meshes/"
HEIGHT = 300


def wall(x1, y1, x2, y2, doors=(), blocked=False):
    """Pieces for a straight wall along X or Y, as (mesh name, (x, y, z), yaw).

    doors: positions of 200 cm door pieces along the wall. blocked: fill those doors in.
    Every stretch between doors must be a multiple of 100 cm.
    """
    along_x = y1 == y2
    start, end = sorted((x1, x2) if along_x else (y1, y2))
    yaw = 90 if along_x else 0  # A kit wall runs along Y, so turn it for a wall along X.

    def spot(position):
        return (position, y1, 0) if along_x else (x1, position, 0)

    pieces, position = [], start
    for door in list(sorted(doors)) + [None]:
        stop = end if door is None else door - 100
        while position < stop:
            size = next((s for s in (400, 200, 100) if position + s <= stop), None)
            if size is None:
                ts.fail("a wall piece of %s cm does not exist" % (stop - position))
            pieces.append(("SM_Wall_%d" % size, spot(position + size / 2), yaw))
            position += size
        if door is not None:
            pieces.append(("SM_WallDoor_200", spot(door), yaw))
            if blocked:
                pieces.append(("SM_DoorBlocker", spot(door), yaw))
            position = door + 100
    return pieces
