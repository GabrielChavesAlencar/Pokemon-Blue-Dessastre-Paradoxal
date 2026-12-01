"""Read-only Johto Phase06 source audit. Does not stage/install any changed map."""
from __future__ import annotations

import argparse
from collections import deque
from copy import copy
import hashlib
import json
from pathlib import Path

from qa.unified_campaign import johto_author_connections as connections
from qa.unified_campaign import johto_author_geometry as geometry
from qa.unified_campaign import johto_route32_gate as gate
from qa.unified_campaign.johto_violet_corridor import Ground, MOVEMENT, tile_stack
from server.ruby_marshal import loads

# All numbers in this module are source IDs inside the pinned original donor;
# neither MapIDs in Blue nor suggested production reservations.
VIOLET, AZALEA, WHITEPORT, R32, R33, UNION, B1F, B2F = 81, 82, 97, 108, 109, 110, 111, 112
MAPS = (VIOLET, AZALEA, WHITEPORT, R32, R33, UNION, B1F, B2F)
WEST_DOOR, EAST_DOOR, FENCE = (13, 3), (18, 3), (19, 3)
EAST_LANDING, WEST_LANDING = (20, 3), (12, 3)
MAIN_MARK, REPEL, SOUTH_POINT = (23, 3), (22, 68), (23, 74)


def contains(g, p):
    return 0 <= p[0] < g.width and 0 <= p[1] < g.height


def surface(g, p):
    if not contains(g, p):
        return None
    # Essentials TerrainTag defines Neutral 13 as ignore_passability; Bridge
    # 15 is ignored in the unbridged starting state. All other dry tags count,
    # not just the narrow Grass/None used in the hosted V12 fixture.
    return next((g.terrain[t] for t in tile_stack(g, p)
                 if g.terrain[t] not in (0, 13, 15)), 0)


def dry(g, p):
    return contains(g, p) and surface(g, p) not in (1, 5, 6, 7, 8, 9, 12)


def allows(g, p, bit):
    if not dry(g, p):
        return False
    for tile in tile_stack(g, p):
        if g.terrain[tile] in (13, 15):
            continue
        flags = g.flags[tile] & 15
        if flags & bit or flags == 15:
            return False
        if g.priorities[tile] == 0:
            return True
    # Same as stock playerPassable? for zero useful layers.
    return True


def walk(g, start, blocked=(), *, overestimate_ledge_jumps=False):
    if start in blocked or not dry(g, start):
        return {}
    reached = {start: 0}
    queue = deque([start])
    while queue:
        x, y = here = queue.popleft()
        for dx, dy, bit in MOVEMENT:
            there = (x + dx, y + dy)
            if overestimate_ledge_jumps and surface(g, there) == 1:
                # This purposely grants even otherwise unavailable ledge jumps:
                # disconnection in this superset does not depend on jump rules.
                there = (x + 2*dx, y + 2*dy)
                possible = dry(g, there)
            else:
                possible = allows(g, here, bit) and allows(g, there, 8//bit)
            if possible and there not in reached and there not in blocked:
                queue.append(there)
                reached[there] = reached[here] + 1
    return reached


def edge_pairs(grids, edge):
    a, b = grids[edge["from_id"]], grids[edge["to_id"]]
    sa, sb = edge["from_edge"], edge["to_edge"]
    shift = edge["to_offset"] - edge["from_offset"]
    def point(g, side, pos):
        if side == "North": return pos, 0
        if side == "South": return pos, g.height - 1
        if side == "West": return 0, pos
        if side == "East": return g.width - 1, pos
        raise geometry.source.SourceError("Aresta de mapa desconhecida.")
    size_a = a.width if sa in ("North", "South") else a.height
    size_b = b.width if sb in ("North", "South") else b.height
    return [(point(a, sa, i), point(b, sb, i + shift))
            for i in range(size_a) if 0 <= i + shift < size_b]


def single_fence_opening(g):
    # Read-only trial against the exact door frames used in prior gatehouses.
    src = FENCE[0] + g.width * FENCE[1]
    layers = tuple(g.cells[src + z*g.width*g.height] for z in range(3))
    if (tile_stack(g, WEST_DOOR), tile_stack(g, EAST_DOOR), layers) != (
            (1977, 96), (1982, 96), (96, 1009, 0)) or (g.flags[1009] & 15) != 15:
        raise geometry.source.SourceError("Assinatura do posto mudou; reauditar a proposta.")
    trial = copy(g)
    cells = list(g.cells)
    cells[src + g.width*g.height] = 0
    trial.cells = tuple(cells)
    return trial


def report(raw_geometry: Path, input_pbs: Path) -> dict:
    manifest = geometry.reviewed()
    def member(rel):
        item = raw_geometry / rel
        if raw_geometry.is_symlink() or item.parent.is_symlink() or item.is_symlink():
            raise geometry.source.SourceError("Somente arquivos locais do estágio de geometria.")
        raw = item.read_bytes()
        if [len(raw), hashlib.sha256(raw).hexdigest()] != manifest[rel]:
            raise geometry.source.SourceError(f"Membro fora da revisão: {rel}")
        return loads(raw)
    if input_pbs.is_symlink():
        raise geometry.source.SourceError("PBS vinculado.")
    authored = connections.authored_graph(input_pbs.read_bytes())["connections"]
    tiles = member("Data/Tilesets.rxdata")
    worlds = {n: member(f"Data/Map{n:03d}.rxdata") for n in MAPS}
    grids = {n: Ground(w, tiles) for n, w in worlds.items()}
    g = grids[R32]
    start = walk(g, gate.ARRIVAL, (gate.RETURN_TRIGGER,), overestimate_ledge_jumps=True)
    main = walk(g, MAIN_MARK)
    r32_edges = [x for x in authored if R32 in (x["from_id"], x["to_id"])]
    names = dict(zip(MAPS, ("Violet", "Azalea", "Whiteport", "R32", "R33", "Union 1F", "Union B1F", "Union B2F")))
    edges = []
    for e in r32_edges:
        pair = edge_pairs(grids, e)
        a,b = e["from_id"],e["to_id"]
        sa,sb = e["from_edge"],e["to_edge"]
        dry_bits = {"North": 8, "South": 1, "East": 4, "West": 2}
        matching = [(x,y) for x,y in pair
                    if allows(grids[a],x,dry_bits[sa]) and allows(grids[b],y,dry_bits[sb])]
        side = 0 if a == R32 else 1
        edges.append({"row":[a,sa,e["from_offset"],b,sb,e["to_offset"]],
                      "maps":[names[a],names[b]],"axis_pairs":len(pair),
                      "dry_pairs":matching,
                      "north_pocket_dry_pairs":sum(p[side] in start for p in matching),
                      "main_component_dry_pairs":sum(p[side] in main for p in matching),
                      "v12_suspended":{a,b}=={VIOLET,R32}})
    trial = single_fence_opening(g)
    # Merely opening the eastern fence does not itself turn the building into
    # a passage. Both real side door thresholds and bounded scoped transfer
    # events must be accepted in a later editor/QA step.
    west = walk(trial, gate.WAYPOINT, (gate.RETURN_TRIGGER,EAST_DOOR))
    east = walk(trial, EAST_LANDING, (WEST_DOOR,))
    east_walk = walk(trial, EAST_LANDING, (WEST_DOOR,EAST_DOOR))
    west_return = walk(trial, WEST_LANDING, (WEST_DOOR,EAST_DOOR))
    cave_rows = [e for e in authored if {UNION,B1F,B2F} & {e["from_id"],e["to_id"]}]
    return {
        "status":"STATIC_BLOCKED_AUTHOR_SOURCE_NOT_IMPLEMENTED",
        "archive_sha256":geometry.source.SHA256, "connections_sha256": connections.DIGEST,
        "original_events":{names[n]:len(w.attrs["@events"]) for n,w in worlds.items()},
        "r32":{"arrival":gate.ARRIVAL,"v12_waypoint":gate.WAYPOINT,
               "reachable_without_new_events":len(start),
               "bbox_xyxy":[min(x for x,y in start),min(y for x,y in start),
                            max(x for x,y in start),max(y for x,y in start)],
               "main_seed":MAIN_MARK,"main_dry_tiles":len(main),
               "main_reachable":MAIN_MARK in start,"repel_reachable":REPEL in start,
               "northern_side_content_reachable":{label:any((x+dx,y+dy) in start for dx,dy,_ in MOVEMENT)
                    for label,(x,y) in {"old_rod":(28,8),"optional_cut":(25,8),
                                        "optional_rock_smash":(30,10)}.items()},
               "authored_edges":edges},
        "union_cave":{"geometry_present":True,"authored_pbs_rows":len(cave_rows),
                      "floor_dimensions":{names[n]:grids[n].shape for n in (UNION,B1F,B2F)},
                      "walkable_dry_tiles_under_source_flags":{names[n]:sum(allows(grids[n],(x,y),0)
                        for x in range(grids[n].width) for y in range(grids[n].height))
                        for n in (UNION,B1F,B2F)},
                      "verified_r32_entry_return":False,"verified_r33_exit_return":False},
        "gatehouse_trial":{"materialized":False,"layer_edit_proposed":[*FENCE,1,1009,0],
                           "fence_row_2_4_unchanged":all(tile_stack(g,(19,y))==tile_stack(trial,(19,y))
                                                       for y in (2,4)),
                           "west_door":WEST_DOOR,"east_door":EAST_DOOR,
                           "return_once_west_door_dual_gate_landing":WEST_LANDING,
                           "east_dual_gate_landing":EAST_LANDING,
                           "western_approach_from_v12":west.get(WEST_DOOR),
                           "eastern_approach":east.get(EAST_DOOR),
                           "main_trail_from_east_landing":east_walk.get(MAIN_MARK),
                           "repel_tile_from_east_landing":east_walk.get(REPEL),
                           "whiteport_border_from_east_landing":east_walk.get(SOUTH_POINT),
                           "violet_event_from_west_landing":west_return.get(gate.RETURN_TRIGGER),
                           "sole_tile_edit_does_not_cross_building":MAIN_MARK not in west},
        "native_execution":False,"installed":False,"can_publish":False,
    }


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--geometry", type=Path, required=True)
    parser.add_argument("--source-pbs", type=Path, required=True)
    args=parser.parse_args()
    print(json.dumps(report(args.geometry,args.source_pbs),indent=2,ensure_ascii=False))


if __name__ == "__main__":
    main()
