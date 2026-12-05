"""Author-drawn Striaton gym schematic. No installed map, assets, or runtime events."""
from collections import deque
from dataclasses import dataclass

WIDTH, HEIGHT = 23, 31
ENTRY = (11, 29)
GUIDE_TALK = (6, 26)
LEADER_TALK = (11, 5)
PROGRESSION = ("WATER", "GRASS")
COUNTER = {"FIRE": "WATER", "WATER": "GRASS", "GRASS": "FIRE"}

@dataclass(frozen=True)
class Room:
    curtain: str
    gate: tuple
    plates: tuple

# Model the BW1 type-advantage idea, not measured coordinates from its interior.
ROOMS = (
    Room("FIRE", (11, 18), ((6, 22), (11, 22), (16, 22))),
    Room("WATER", (11, 9), ((6, 13), (11, 13), (16, 13))),
)
PLATE_TYPES = ("FIRE", "WATER", "GRASS")


def tile_open(cell, solved):
    if type(solved) is not int or not 0 <= solved <= len(ROOMS):
        raise ValueError("invalid number of solved rooms")
    x, y = cell
    if cell == ENTRY:
        return True
    if not 2 <= x < WIDTH - 2 or not 2 <= y < HEIGHT - 2:
        return False
    for i, room in enumerate(ROOMS):
        if y == room.gate[1]:
            return x == room.gate[0] and i < solved
    return True


def walk(start, goal, solved):
    """Return the shortest walk length in this paper plan, or None."""
    if not (tile_open(start, solved) and tile_open(goal, solved)):
        return None
    paths = deque([(start, 0)])
    seen = {start}
    while paths:
        (x, y), steps = paths.popleft()
        if (x, y) == goal:
            return steps
        for dx, dy in ((0, 1), (1, 0), (0, -1), (-1, 0)):
            cell = x + dx, y + dy
            if cell not in seen and tile_open(cell, solved):
                seen.add(cell)
                paths.append((cell, steps + 1))
    return None


def step_on_plate(cell, solved):
    if type(solved) is not int or not 0 <= solved <= len(ROOMS):
        raise ValueError("invalid number of solved rooms")
    if solved == len(ROOMS) or walk(ENTRY, cell, solved) is None:
        return solved
    room = ROOMS[solved]
    selected = dict(zip(room.plates, PLATE_TYPES)).get(cell)
    return solved + int(selected == COUNTER[room.curtain])


def receipt():
    return {
        "schematic_size": [WIDTH, HEIGHT], "curtains": [r.curtain for r in ROOMS],
        "solutions": [COUNTER[r.curtain] for r in ROOMS],
        "entry_to_guide": walk(ENTRY, GUIDE_TALK, 0),
        "entry_to_leader_before": walk(ENTRY, LEADER_TALK, 0),
        "entry_to_leader_after": walk(ENTRY, LEADER_TALK, 2),
        "leader_to_exit": walk(LEADER_TALK, ENTRY, 2),
        "map_id_assigned": False, "native_events": 0, "maps_mounted": 0,
        "native_tested": False, "published": False,
    }
