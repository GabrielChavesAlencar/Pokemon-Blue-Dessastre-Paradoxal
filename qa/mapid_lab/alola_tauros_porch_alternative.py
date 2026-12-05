"""Detached terrain alternative, with no event, battle state, receipt or file writes."""
from collections import deque
from copy import deepcopy
from hashlib import sha256
import json
from struct import pack

from alola_iki_stage import GRASS, HOUSE, TREE, cells, plans, verify_walk
from alola_tauros_source_audit import inspect_iki, require, shortest, steps

MARKER = "MAPID_ALOLA_AL01AM_IKI_TAUROS_POCKET_SEALED_OK"
HALA_STAND = (14, 15)
HALA_ACTOR = (15, 15)


def connected(anchor, allowed):
    require(anchor in allowed, "unreachable start")
    seen = {anchor}
    work = deque(seen)
    while work:
        for nxt in steps(work.popleft()):
            if nxt in allowed and nxt not in seen:
                seen.add(nxt)
                work.append(nxt)
    return seen


def digest(layers):
    return sha256(b"".join(pack("<H",t) for layer in layers for t in layer)).hexdigest()


def alternative():
    preflight = inspect_iki()
    doc, _ = plans()
    orig_layers, walls = cells(doc)
    w, h = doc["size"]
    ground = {(x,y) for y in range(h) for x in range(w)}
    native_open = ground-walls
    pocket = preflight["side_probe"]
    x,y = pocket
    # USUM capture shows the house west, planted ground east/back, a charge
    # north from the lower plaza. Grid coordinates belong only to this remake.
    west, eastern_bed, back_bed = (x-1,y), (x+1,y), (x,y-1)
    gate, approach = (x,y+1), (x,y+2)
    beds = {eastern_bed,back_bed}
    require(west in walls and beds | {gate,approach,pocket} <= native_open,
            "authored southwest scene changed; do not infer placement")
    require(len(HOUSE[-1])==5 and len(HOUSE)==4, "re-review form of the lower house")
    by_index=lambda p: p[1]*w+p[0]
    result=deepcopy(orig_layers)
    for point in sorted(beds):
        i=by_index(point)
        require(result[1][i]==0 and result[2][i]==0, "would overlap existing decoration")
        result[0][i],result[1][i]=GRASS,TREE
    # Only the botanical boundaries are alternative terrain. The rock is a
    # hypothetical extra blocker in the graph, not a tile, actor or event.
    open_dry=native_open-beds
    closed_dry=open_dry-{gate}
    verify_walk(doc,open_dry)
    require({n for n in steps(pocket) if n in open_dry}=={gate}, "not a single opening")
    require(connected(approach,closed_dry)==closed_dry-{pocket},
            "bypass or extra dry cells became disconnected")
    require(shortest(approach,pocket,closed_dry) is None
            and shortest(approach,pocket,open_dry)==shortest(pocket,approach,open_dry)==2,
            "closed gate accessible or opening not reciprocal")
    require(shortest(approach,pocket,native_open-{gate}) is not None,
            "expected existing layout to be bypassable")
    s=tuple(doc["south"])
    n=tuple(doc["north"])
    stage=tuple(doc["ceremonial_platform"])
    for target in (HALA_STAND,n,stage):
        require(shortest(s,target,native_open-{HALA_ACTOR}) ==
                shortest(s,target,closed_dry-{HALA_ACTOR}), "main route length changed")
    actual_diff={p for p in ground if any(a[by_index(p)] != b[by_index(p)]
                      for a,b in zip(orig_layers,result,strict=True))}
    require(actual_diff==beds and digest(orig_layers)==digest(cells(doc)[0]),"out of scope edits")
    return result, walls | beds, {"scope":"detached_terrain_analysis", "map":6000,
        "existing_layout_sha256":digest(orig_layers), "alternative_sha256":digest(result),
        "pocket":pocket, "virtual_obstacle":gate, "charge_from":approach,
        "approach_facing":"north", "changed_cells":len(actual_diff),
        "closed_porch_reachable":False, "open_distance_each_way":2,
        "optional_only":True,"hala_path_unchanged":True,
        "events":0,"warps":0,"grants":0,"saves":0,"akala_open":False}


if __name__ == "__main__":
    print(json.dumps(alternative()[2]))
    print(MARKER)
