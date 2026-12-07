"""Author Map6027's detached blocking/layout plane; no game assets or warps."""
from collections import deque
import json
from pathlib import Path
from al00_baseline import LAB, ROLES, check, require

PATH = Path(__file__).with_name("alola_home_layout.json")
FURNITURE = {"b": "bed", "p": "desk", "l": "shelf", "k": "counter",
             "t": "table", "s": "sofa", "v": "television"}


def walk(start, floor):
    seen, todo = {start}, deque([start])
    while todo:
        x, y = todo.popleft()
        for nxt in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if nxt in floor and nxt not in seen:
                seen.add(nxt)
                todo.append(nxt)
    return seen


def compose(doc):
    require(doc["map_id"] == ROLES["new_game_start"][1]
            and doc["registry_key"] == "alola:usum:player_home", "unowned home reference")
    require(doc["pending_port"] == {"map_id": 6010, "key": "alola:usum:route_01", "enabled": False},
            "unverified Route 1 port must stay sealed")
    rows = doc["grid"]
    require(len(rows) == 16 and all(len(r) == 22 for r in rows), "invalid map dimensions")
    require(set("".join(rows)) == set("#.") | FURNITURE.keys(), "unexpected or missing layout symbol")
    floor = {(x, y) for y, row in enumerate(rows) for x, c in enumerate(row) if c == "."}
    require(all(rows[y][x] == "#" for x in range(22) for y in range(16)
                if x in (0, 21) or y in (0, 15)), "perimeter unsealed")
    roles = doc["anchor"]
    require(roles.keys() == {"bedroom_spawn", "bedroom_exit", "family_room",
                            "kitchen_approach", "front_door_approach"}, "missing or extra roles")
    anchors = {key: tuple(value) for key, value in roles.items()}
    require(len(set(anchors.values())) == len(anchors), "overlapping door/spawn positions")
    spawn, exit_pt, entrance = (anchors[k] for k in ("bedroom_spawn", "bedroom_exit", "front_door_approach"))
    require(set(anchors.values()) <= floor, "an anchor is obstructed")
    require(walk(spawn, floor) == floor and walk(entrance, floor) == floor,
            "interior has an inaccessible pocket or lacks round trip")
    require(entrance not in walk(spawn, floor - {exit_pt}),
            "bedroom can be skipped through a second unintended opening")
    return {"size": [22, 16], "walkable_cells": len(floor), "roles": list(anchors),
            "native": False, "installed": False, "enabled_ports": 0, "tileset_validated": False}


if __name__ == "__main__":
    read = lambda p: json.loads(p.read_text(encoding="utf-8"))
    check(read(LAB / "alola_lab_candidate.json"), read(LAB / "extended_registry.json"))
    print(json.dumps(compose(read(PATH))))
    print("ALOLA_AL01C_HOME_6027_LAYOUT_ROUNDTRIP_OK")
