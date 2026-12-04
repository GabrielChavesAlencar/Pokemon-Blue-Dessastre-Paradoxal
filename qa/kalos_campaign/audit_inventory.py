"""K01: audit authored layout vs approved MapID ledger. Never read game data."""
from argparse import ArgumentParser
from collections import Counter, deque
from hashlib import sha1, sha256
import json
from inspect import signature
from pathlib import Path

from kalos_opening_bundle import ARRIVAL_DIRECTION, opening_layouts

BASE = "20205a1ef79766b783b72add9989741ad46c3888"
LEDGER_BLOB = "d226d569e872c33b6655b2b41bec30efa45ccd21"
IDS = set(range(5000, 5165))
ROLES = {"5", "7", "36"}


def require(ok, why):
    if not ok:
        raise ValueError(why)


def geometry_hash(rows):
    return sha256(json.dumps(rows, separators=(",", ":")).encode()).hexdigest()


def rows_from(raw):
    blob = sha1(f"blob {len(raw)}\0".encode("ascii") + raw).hexdigest()
    require(blob == LEDGER_BLOB, "Wrong immutable ledger bytes")
    data = json.loads(raw)
    require(data["source"] == BASE and isinstance(data["maps"], list), "Wrong authored source revision")
    return data["maps"]


def audit(rows, layouts):
    names = {r["symbol"] for r in rows}
    require(len(rows) == len(IDS) == len(names) and {r["id"] for r in rows} == IDS,
            "Missing/overlapping Maps IDs or symbols")
    require(set(layouts) == names, "Current authoring scope differs from the frozen ledger")
    require({r["id"] for r in rows if r["opening"] is True} == set(range(5000, 5011)),
            "Opening coverage changed")
    keys = {r["key"] for r in rows}
    require(len(keys) == len(rows) and all(r["key"] == "kalos:xy:" + r["symbol"].lower() for r in rows),
            "Canonical owner key differs")
    roles, pairs = Counter(), set()
    for row in rows:
        label = row["symbol"]
        spec = layouts[label]
        tiles = spec["local_tile_slots"]
        w, h = row["width"], row["height"]
        require(w > 0 and h > 0 and len(tiles) == h and all(len(line) == w for line in tiles)
                and geometry_hash(tiles) == row["geometry_sha256"],
                "Authored geometry differs: " + label)
        require(row["palette_role"] in ROLES and spec["kanto_map_role"] == row["palette_role"],
                "Tileset ownership changed: " + label)
        roles[row["palette_role"]] += 1
        used, triggers, anchors = set(), set(), set()
        for pos, (dest, port) in enumerate(sorted(spec["links"].items()), 1):
            require(dest != label and dest in names and label in layouts[dest]["links"],
                    f"Unpaired declared door {label} -> {dest}")
            t, a = tuple(port["trigger"]), tuple(port["standing"])
            require(len(t) == len(a) == 2 and all(0 <= x < w and 0 <= y < h for x, y in (t, a))
                    and tuple(b-x for x, b in zip(t, a)) in ARRIVAL_DIRECTION,
                    f"Invalid door geometry {label} -> {dest}")
            eid = port.get("event", pos)
            require(type(eid) is int and 1 <= eid < 100 and eid not in used and t not in triggers,
                    "Conflicting local portal slot: " + label)
            used.add(eid)
            triggers.add(t)
            anchors.add(a)
            pairs.add(tuple(sorted((label, dest))))
        require(not triggers.intersection(anchors), "Declared return lands on a trigger: " + label)

    graph = {label: set(spec["links"]) for label, spec in layouts.items()}
    remaining = set(graph)
    components = []
    while remaining:
        root = min(remaining)
        component = {root}
        queue = deque([root])
        while queue:
            for nxt in sorted(graph[queue.popleft()] - component):
                component.add(nxt)
                queue.append(nxt)
        remaining -= component
        components.append(sorted(component))
    return {
        "scope": "authored_map_inventory_not_playability",
        "maps_listed": len(rows),
        "same_geometry_sha": len(rows),
        "original_opening": 11,
        "distinct_ids": len(IDS),
        "outdoor_indoor_cave_counts": dict(roles),
        "reciprocal_symbolic_edges": len(pairs),
        "declared_components": [len(c) for c in components],
    }


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument("ledger", type=Path)
    args = p.parse_args()
    rows = rows_from(args.ledger.read_bytes())
    result = audit(rows, opening_layouts(**dict.fromkeys(signature(opening_layouts).parameters, True)))
    print(json.dumps(result, sort_keys=True))
    print("KALOS_K01_AUTHORED_165_IDS_AND_GEOMETRY_CONTRACT_OK")


if __name__ == "__main__":
    main()
