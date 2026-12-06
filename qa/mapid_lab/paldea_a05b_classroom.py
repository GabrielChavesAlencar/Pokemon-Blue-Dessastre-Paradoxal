"""An original 2D adaptation of Classroom 1-A, isolated in memory.

The original footage gives spatial relationships, not RPG Maker tile coordinates.
No map ID, event, landing point, or route is authored by this module.
"""
from collections import deque
from hashlib import sha256

import paldea_academy_foyer as foyer

cabo = foyer.cabo
WIDTH, HEIGHT = 23, 18
ROOM = "homeroom_1a"
MARKER = "MAPID_PALDEA_A05B_CLASSROOM_DETACHED_TERRAIN_OK"
FLOOR = (387, 395, 396, 397, 398)
WALL = foyer.WALL
TEACHER_DESK = ((451, 452, 453, 454), (459, 460, 461, 462))
STUDENT_DESK = ((525, 526),)
DESKS = (((9, 4), TEACHER_DESK),) + tuple(
    ((x, y), STUDENT_DESK) for y in (8, 11, 14) for x in (3, 10, 17)
)
# Walking witness points only; not authored spawn coordinates, actor positions, or warps.
POINTS = {
    "rear_circulation": (11, 16),
    "front_teaching_aisle": (11, 6),
    "first_row": (11, 9),
    "second_row": (11, 12),
    "third_row": (11, 15),
    "left_aisle": (2, 8),
    "right_aisle": (20, 8),
}
EDGE = frozenset(
    (x, y) for y in range(HEIGHT) for x in range(WIDTH)
    if x in (0, WIDTH - 1) or y <= 2 or y == HEIGHT - 1
)


def ownership(school):
    row = school["rooms"][ROOM]
    cabo.need(school["mode"] == "reference_only" and not school["contents_installed"]
              and not school["writes_game_state"]
              and row == {"reserved_map_id": None, "physical_school_binding": False},
              "classroom cannot acquire an ID or physical binding in this proof")
    homeroom = school["graph"]["first_homeroom"]
    cabo.need(homeroom["at"] == ROOM and homeroom["after"] == ["entrance_greeting"]
              and set(homeroom["roles"]) == {"jacq", "nemona"},
              "classroom ownership differs from A05a")
    cabo.need(school["roles"]["jacq"]["status"] == "exact_actor_not_bound",
              "reassess room proof before binding Jacq")


def geometry():
    p = [[0] * (WIDTH * HEIGHT) for _ in range(3)]
    for y in range(HEIGHT):
        for x in range(WIDTH):
            i = x + y * WIDTH
            p[0][i] = FLOOR[(x + 3 * y) % len(FLOOR)]
            if (x, y) in EDGE:
                p[1][i] = WALL
    for (x0, y0), desk in DESKS:
        for dy, row in enumerate(desk):
            for dx, tile in enumerate(row):
                i = x0 + dx + (y0 + dy) * WIDTH
                cabo.need(p[1][i] == 0, "classroom furniture overlaps")
                p[1][i] = tile
    return p


def verify(p, passages, priorities):
    cabo.need(len(p) == 3 and all(len(layer) == WIDTH * HEIGHT for layer in p),
              "unexpected classroom dimensions")
    cabo.need(all(tile in FLOOR and passages[tile] & 15 == 0 and priorities[tile] == 0 for tile in p[0])
              and not any(p[2]), "unauthorized floor or upper layer")

    def clear(pos, bit):
        x, y = pos
        return 0 <= x < WIDTH and 0 <= y < HEIGHT and all(
            not layer[x + y * WIDTH] or not passages[layer[x + y * WIDTH]] & bit for layer in p
        )

    def visit(start):
        found, queue = {start}, deque([start])
        while queue:
            x, y = here = queue.popleft()
            for dx, dy, out, into in cabo.DIR:
                there = x + dx, y + dy
                if there not in found and clear(here, out) and clear(there, into):
                    found.add(there)
                    queue.append(there)
        return found

    solid = set(EDGE)
    for x, y in EDGE:
        cabo.need(p[1][x + y * WIDTH] == WALL and all(not clear((x, y), b) for b in (1, 2, 4, 8)),
                  "classroom perimeter must remain sealed")
    for (x0, y0), desk in DESKS:
        for dy, row in enumerate(desk):
            for dx, tile in enumerate(row):
                pos = x0 + dx, y0 + dy
                solid.add(pos)
                cabo.need(p[1][pos[0] + pos[1] * WIDTH] == tile and
                          all(not clear(pos, b) for b in (1, 2, 4, 8)),
                          "classroom furniture must be solid")
    start = POINTS["rear_circulation"]
    expected = {(x, y) for x in range(WIDTH) for y in range(HEIGHT)} - solid
    seen = visit(start)
    cabo.need(seen == expected, "classroom floor disconnected or extra obstacles/paths")
    for name, waypoint in POINTS.items():
        cabo.need(waypoint in seen and all(clear(waypoint, b) for b in (1, 2, 4, 8))
                  and start in visit(waypoint), f"no two-way classroom path for {name}")
    return len(seen)


def compose(school, passages, priorities):
    ownership(school)
    planes = geometry()
    count = verify(planes, passages, priorities)
    raw = cabo.pack({"width": WIDTH, "height": HEIGHT}, foyer.SLOT, planes)
    attrs = cabo.loads(raw).attrs
    cabo.need(attrs["@width"] == WIDTH and attrs["@height"] == HEIGHT and attrs["@tileset_id"] == foyer.SLOT
              and not attrs["@events"] and not attrs["@encounter_list"]
              and not attrs["@autoplay_bgm"] and not attrs["@autoplay_bgs"],
              "detached room may not carry gameplay bindings")
    return raw, {
        "marker": MARKER, "room": ROOM, "map_id": None, "width": WIDTH, "height": HEIGHT,
        "walkable_cells": count, "walk_points": len(POINTS), "student_desks": len(DESKS) - 1,
        "map_sha256": sha256(raw).hexdigest(), "mapinfos_written": False,
        "live_events": 0, "transfers": 0, "native": False, "installed": False,
    }
