"""Original detached Academy cafeteria geometry; the stock game state is never read."""
from collections import deque
from hashlib import sha256

import paldea_academy_foyer as foyer

cabo = foyer.cabo
ROOM, W, H = "cafeteria", 31, 21
MARKER = "MAPID_PALDEA_A05C_CAFETERIA_PUBLIC_SERVICE_SEPARATION_OK"
FLOOR = (387, 395, 396, 397, 398)
WALL = foyer.WALL
# Serve from the north side of the rear counter; the room mock is sealed and
# does not spawn staff, audience, entrances, windows as passage, or actors.
BACK_COUNTER = {(x, 6): 459 + ((x - 8) % 4) for x in range(8, 22)}
SERVICE = {(x, y) for x in range(9, 21) for y in (4, 5)}
DIVIDER = {(x, 3) for x in range(8, 22)} | {
    (x, y) for x in (8, 21) for y in (4, 5)
}
TABLES = {(x + dx, y): (525, 526)[dx % 2]
          for x in (4, 22) for y in (9, 12, 15) for dx in range(4)}
EDGE = {(x, y) for x in range(W) for y in range(H)
        if x in (0, W - 1) or y <= 2 or y == H - 1}
POINTS = {"southern_circulation": (15, 18), "center_aisle": (15, 12),
          "counter_public_side": (15, 7), "near_back_corner": (23, 6),
          "left_tables": (6, 16), "right_tables": (24, 16)}
PUBLIC_SEED = POINTS["southern_circulation"]


def ownership(s):
    cabo.need(s["mode"] == "reference_only" and not s["contents_installed"]
              and not s["writes_game_state"]
              and s["rooms"][ROOM] == {"reserved_map_id": None, "physical_school_binding": False},
              "cafeteria cannot acquire an ID or room binding in this proof")
    expected = (("legends_briefing", "first_homeroom", "arven"),
                ("starfall_call_early", "legends_briefing", "cassiopeia"))
    for event, earlier, role in expected:
        cabo.need(s["graph"][event] == {"at": ROOM, "after": [earlier], "roles": [role]},
                  "cafeteria handoff differs from A05a")
    cabo.need(s["roles"]["arven"]["status"] == "exact_actor_not_bound" and
              s["roles"]["cassiopeia"]["status"] == "remote_anonymous_no_actor_sprite_required",
              "cafeteria actor identity must remain unresolved or remote")


def geometry():
    fixed = {p: WALL for p in EDGE | DIVIDER}
    cabo.need(not fixed.keys() & BACK_COUNTER.keys() and not fixed.keys() & TABLES.keys() and
              not BACK_COUNTER.keys() & TABLES.keys(), "cafeteria furniture overlaps")
    fixed.update(BACK_COUNTER)
    fixed.update(TABLES)
    base = [FLOOR[(x + 2 * y) % len(FLOOR)] for y in range(H) for x in range(W)]
    decor = [fixed.get((x, y), 0) for y in range(H) for x in range(W)]
    return [base, decor, [0] * (W * H)]


def verify(p, passages, priorities):
    cabo.need(len(p) == 3 and all(len(layer) == W * H for layer in p),
              "wrong cafeteria dimensions")
    cabo.need(not any(p[2]) and all(tile in FLOOR and passages[tile] & 15 == 0
                                  and priorities[tile] == 0 for tile in p[0]),
              "unreviewed floor or upper layer")

    def is_passable(pos, bit):
        x, y = pos
        return 0 <= x < W and 0 <= y < H and all(
            not layer[x + y * W] or not passages[layer[x + y * W]] & bit for layer in p
        )

    def visit(start):
        found, queue = {start}, deque([start])
        while queue:
            x, y = here = queue.popleft()
            for dx, dy, out, into in cabo.DIR:
                there = x + dx, y + dy
                if there not in found and is_passable(here, out) and is_passable(there, into):
                    found.add(there)
                    queue.append(there)
        return found

    def check_solid(group, message):
        for pos, tile in group.items():
            x, y = pos
            cabo.need(p[1][x + y * W] == tile and all(not is_passable(pos, b) for b in (1,2,4,8)), message)

    check_solid({point: WALL for point in EDGE}, "cafeteria perimeter must remain sealed")
    check_solid({point: WALL for point in DIVIDER} | BACK_COUNTER, "service barrier was breached")
    check_solid(TABLES, "cafeteria tables must be solid")
    public, private = visit(PUBLIC_SEED), visit((10, 4))
    expected = {(x, y) for x in range(W) for y in range(H)} - EDGE - DIVIDER - BACK_COUNTER.keys() - TABLES.keys() - SERVICE
    cabo.need(public == expected and private == SERVICE and not public & private,
              "public aisle disconnected or service area reachable")
    for name, point in POINTS.items():
        cabo.need(point in public and PUBLIC_SEED in visit(point), f"no two-way cafeteria path: {name}")
    return len(public), len(private)


def compose(school, passages, priorities):
    ownership(school)
    planes = geometry()
    public, private = verify(planes, passages, priorities)
    raw = cabo.pack({"width": W, "height": H}, foyer.SLOT, planes)
    attrs = cabo.loads(raw).attrs
    cabo.need((attrs["@width"], attrs["@height"], attrs["@tileset_id"]) == (W, H, foyer.SLOT)
              and not attrs["@events"] and not attrs["@encounter_list"]
              and not attrs["@autoplay_bgm"] and not attrs["@autoplay_bgs"],
              "isolated cafeteria may not carry gameplay bindings")
    return raw, {"marker": MARKER, "room": ROOM, "map_id": None, "dimensions": [W, H],
                 "public_cells": public, "isolated_service_cells": private, "points": len(POINTS),
                 "map_sha256": sha256(raw).hexdigest(), "installed": False, "native": False,
                 "mapinfos_written": False, "transfer_count": 0, "event_count": 0}
