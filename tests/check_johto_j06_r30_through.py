"""Johto J06: test a connected R30 interior between two exact author seams.

Does not alter the source, legacy routes, controller positions, IDs, or events.
"""
import argparse
from collections import deque
import json
from pathlib import Path
import shutil

from check_johto_j19_official_terrain_receipt import AUTHOR_SHA256, LEDGER_COMMIT, SIZE, archive_member, member
from check_johto_j20d_gatehouse_donor import LEDGER_SHA, sha
from johto_j19_dry_candidates import PBS_MEMBER, DIRECTIONS, _author_edges, _step, _surface, edge_witnesses
from johto_opening import GATES, NPCS
from server.ruby_marshal import RubyObject, loads, text

CITY, ROUTE30, ROUTE31 = 80, 105, 106
MAP_IDS = {CITY: 1003, ROUTE30: 1027, ROUTE31: 1028}


def walk(surface, seed):
    parents = {seed: None}
    queue = deque(parents)
    while queue:
        current = queue.popleft()
        for side in DIRECTIONS:
            p = _step(surface, current, side)
            if p is not None and p not in parents:
                parents[p] = current
                queue.append(p)
    return parents


def lineage(parents, point):
    out = []
    while point is not None:
        out.append(point)
        point = parents[point]
    return list(reversed(out))


def seam(author, surfaces, src, dst):
    valid = []
    for a, sa, oa, b, sb, ob in author:
        if (a, b) == (dst, src):
            a, sa, oa, b, sb, ob = b, sb, ob, a, sa, oa
        if (a, b) == (src, dst):
            valid.append((sa, oa, sb, ob))
    if len(valid) != 1:
        raise ValueError("A single authoritative route seam is required")
    sa, oa, sb, ob = valid[0]
    return edge_witnesses(surfaces[src], sa, oa, surfaces[dst], sb, ob)


def receipt(archive, ledger, tool):
    if (not archive.is_file() or archive.is_symlink() or archive.stat().st_size != SIZE
        or sha(archive.read_bytes()) != AUTHOR_SHA256 or not ledger.is_file()
        or ledger.is_symlink() or ledger.stat().st_size > 64 * 1024):
        raise ValueError("No exact reviewed terrain input")
    raw = ledger.read_bytes()
    if sha(raw) != LEDGER_SHA:
        raise ValueError("The regional stable registry differs")
    rows = {r["source_id"]: r for r in json.loads(raw)["maps"]}
    infos = loads(member(tool, archive, "MapInfos.rxdata"))
    palette = loads(member(tool, archive, "Tilesets.rxdata"))
    maps, records = {}, []
    for source, stable in MAP_IDS.items():
        row = rows[source]
        raw = member(tool, archive, f"Map{source:03d}.rxdata")
        room, info = loads(raw), infos[source]
        if (row["id"] != stable or sha(raw) != row["sha256"] or not isinstance(info, RubyObject)
                or info.name != "RPG::MapInfo" or text(info.attrs.get("@name")).strip() != row["title"]
                or room.attrs.get("@tileset_id") != row["tileset"]):
            raise ValueError("Unexpected source map or owner")
        maps[source] = _surface(room, palette)
        records.append({"source": source, "id": stable, "size": maps[source].size, "sha": row["sha256"]})
    exact = _author_edges(archive_member(tool, archive, PBS_MEMBER))
    from_city, to_r31 = seam(exact, maps, CITY, ROUTE30), seam(exact, maps, ROUTE30, ROUTE31)

    course = []
    unique_reachable = {}
    for south in from_city:
        network = walk(maps[ROUTE30], south["inland_b"])
        unique_reachable[south["inland_b"]] = network
        for north in to_r31:
            if north["inland_a"] not in network:
                continue
            trace = lineage(network, north["inland_a"])
            # Independently start the traversal back; a shared map is not assumed connected.
            back = walk(maps[ROUTE30], trace[-1])
            if trace[0] not in back:
                raise ValueError("Observed route is not reversible")
            course.append((len(trace), south["inland_a"], north["inland_b"], trace, south, north, len(back)))
    course.sort(key=lambda row: row[:4])
    best = None
    if course:
        n, start, end, trace, south, north, connected_tiles = course[0]
        best = {"steps_with_borders": n + 5, "source_connected_r30_cells": connected_tiles,
                "city_inland": start, "r31_inland": end,
                "south_seam": south, "north_seam": north, "r30_route": trace}

    if len([npc for npc in NPCS if npc[-1] == "mr_pokemon"]) != 1 or len(GATES[602]) != 2:
        raise ValueError("Legacy J06 actor/gate contract unexpectedly changed")
    legacy = next(npc for npc in NPCS if npc[-1] == "mr_pokemon")
    mr = legacy[1:3]
    adjacent = [(mr[0] + dx, mr[1] + dy) for dx, dy, _, _ in DIRECTIONS.values()]
    spaces = sorted(p for p in adjacent if maps[ROUTE30].dry_mask.get(p) == 0 and
                    any(p in network for network in unique_reachable.values()))
    possible_west_r31 = sorted({p for north in to_r31 for p in walk(maps[ROUTE31], north["inland_b"]) if p[0] == 0})
    return {"marker": "JOHTO_J06_AUTHORED_ROUTE30_THROUGH_SOURCE_ONLY", "ledger_commit": LEDGER_COMMIT,
            "terrain": records, "possible_ingress_to_egress_pairs": len(from_city)*len(to_r31),
            "connected_reversible_pairs": len(course), "shortest_witness": best,
            "j06": {"mr_pokemon_legacy_event": legacy, "raw_same_coordinate_on_south_component": any(
                       mr in network for network in unique_reachable.values()),
                    "raw_same_coordinate_dry_adjacent_walkable": spaces,
                    "legacy_violet_gate_coordinates_only": GATES[602],
                    "r31_west_dry_border_tiles_from_south": possible_west_r31,
                    "legacy_coordinates_are_not_bindings": True},
            "active_events": 0, "native_playthroughs": 0, "writes": 0}


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--archive", type=Path, required=True)
    cli.add_argument("--ledger", type=Path, required=True)
    params = cli.parse_args()
    tool = shutil.which("7z") or shutil.which("7zz")
    if not tool:
        raise SystemExit("7-Zip missing")
    print(json.dumps(receipt(params.archive, params.ledger, tool), separators=(",", ":")))
