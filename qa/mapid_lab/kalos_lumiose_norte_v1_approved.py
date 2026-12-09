"""Detached approved North Boulevard geometry and pinned gate checks."""
from collections import deque
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import subprocess
import sys

PIN = "20205a1ef79766b783b72add9989741ad46c3888"
PREVIEW = "1a32ed6407f63f615069bf8b764efe205b1ee3039e3bd98d5a2d92257f3b5219"
COLLISION = "1058112a4b3ad1ab3c94a56b63de60168572f072ff975eb2eadef782285e6ee5"
NORTH = "LUMIOSE_NORTE"
PORTS = {
    "R13_SUL": (1, 5122, (4,0), (4,1), (27,22), (27,21), (7,0), (7,1)),
    "LUMIOSE_SUL": (2, 5099, (21,28), (21,27), (21,0), (21,1), (53,65), (53,64)),
    "CENTRO_LUMIOSE_NORTE": (3, 5028, (30,8), (30,9), (7,10), (7,9), (65,23), (65,24)),
    "TORRE_PRISMA_ENTRADA": (4, 5154, (18,8), (18,9), (9,14), (9,13), (39,49), (39,50)),
    "R14": (5, 5123, (25,0), (25,1), (17,28), (17,27), (49,0), (49,1)),
}

def check(ok, reason):
    if not ok:
        raise ValueError(reason)

def distances(start, floor):
    check(start in floor, "blocked starting point")
    queue, result = deque([start]), {start:0}
    while queue:
        x,y = position = queue.popleft()
        for neighbor in [(x-1,y),(x+1,y),(x,y-1),(x,y+1)]:
            if neighbor in floor and neighbor not in result:
                result[neighbor] = result[position]+1
                queue.append(neighbor)
    return result

def geometry():
    raw = Path(__file__).with_name("lumiose-norte-v1-geometry.json").read_bytes()
    check(sha256(raw).hexdigest() == COLLISION, "changed approved collision")
    doc = json.loads(raw)
    rows = doc["floor_runs"]
    cells = [(x,y) for y,xs in rows for x in xs]
    floor = set(cells)
    check(doc["dims"] == [82,66] and [y for y,_ in rows] == list(range(66)) and
          len(cells) == len(floor) == 1179 and all(0<=x<82 for x,_ in floor), "floor extent or count changed")
    triggers = {p[-2] for p in PORTS.values()}
    stops = [p[-1] for p in PORTS.values()]
    check(triggers <= floor and {p for p in floor if p[0] in (0,81) or p[1] in (0,65)} == {(7,0),(53,65),(49,0)},
          "unapproved border opening")
    check(not ({(12,50),(12,34),(53,40),(43,20),(72,55),(79,29),(39,48)} & floor),
          "decorative or duplicate access opened")
    main = set(distances(stops[0],floor))
    check(len(main)==1171 and floor-main=={(31,44),(31,45),(33,49),(34,49),(34,50),(47,43),(47,44),(47,45)},
          "approved isolated ornamental pockets changed")
    views = {start:distances(start,floor-triggers) for start in stops}
    expected = [165,109,187,78,68,28,107,90,51,129]
    for (left,right), steps in zip(combinations(stops,2),expected):
        check(views[left].get(right) == views[right].get(left) == steps, "bidirectional dry path changed")

def source(root):
    check(subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip() == PIN, "wrong source")
    sys.path[:0] = [str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as b
    import kalos_lumiose_north as n
    import kalos_prism_tower as prism
    import kalos_laverre_trail as trail
    check(all(Path(m.__file__).resolve().is_relative_to(root) for m in (b,n,prism,trail)), "wrong module")
    catalog = json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    byid = {m["id"]:m["symbol"] for m in catalog["maps"]}
    check(catalog["source"] == PIN and byid[5097] == NORTH and all(byid[p[1]] == key for key,p in PORTS.items()),
          "map ID ownership changed")
    prior = dict(route13_fly_mode=True,power_plant_mode=True,power_generator_mode=True,lumiose_north_mode=True)
    view = b.opening_layouts(**prior)
    check(set(view[NORTH]["links"]) == set(list(PORTS)[:3]), "late gate opened in earlier profile")
    view = b.opening_layouts(**prior,prism_tower_mode=True,r13_dust_mode=True,laverre_trail_mode=True)
    north = view[NORTH]
    check(set(north["links"]) == set(PORTS) and len(north["local_tile_slots"]) == 29 and
          all(len(row)==41 for row in north["local_tile_slots"]), "source links or shape changed")
    def shape(row):
        return tuple(row["trigger"]),tuple(row["standing"])
    for key,(eid,_,here,stand,back,backstand,*_) in PORTS.items():
        link = north["links"][key]
        check(link["event"]==eid and shape(link)==(here,stand) and shape(view[key]["links"][NORTH])==(back,backstand),
              f"native pair changed: {key}")
    check(n.GATED == {("R13_SUL",NORTH),("LUMIOSE_SUL",NORTH)} and
          prism.GATES[(NORTH,"TORRE_PRISMA_ENTRADA")][0] == "entry" and trail.GATE == (NORTH,"R14"),
          "native gate ownership changed")
    for cb, pred in [(n.gate,b"BlueKalosLumioseNorth.north_open?"),
                     (lambda page:prism.gate(page,"entry"),b"BlueKalosPrismTower.entry_open?"),
                     (trail.gate,b"BlueKalosLaverreTrail.route_open?")]:
        page = b.event_page(warp=(5097,4,1),touch=True)
        cb(page)
        guard, warp, *_ = page.attrs["@list"]
        check(guard.attrs["@parameters"]==[12,pred] and warp.attrs["@code"]==201 and warp.attrs["@indent"]==1,
              "generated original gate changed")

if __name__=="__main__":
    geometry()
    if sys.argv[1:] != ["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True))
        print("KALOS_LUMIOSE_NORTE_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
            map=5097,preview_sha256=PREVIEW,reachable=1171,isolated_floor=8,dry_pairs=10,torre_target=5154,
            events_changed=0,native=False,published=False),sort_keys=True))
