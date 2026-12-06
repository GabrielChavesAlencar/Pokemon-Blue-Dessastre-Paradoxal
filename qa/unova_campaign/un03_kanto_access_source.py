"""Round-trip three proposed UN03 links as isolated event records, not installed maps."""
from collections import deque
import json
from pathlib import Path
import sys

from source_inventory import ROOT, REGISTRY, loads, require, source_json
from stage import serialize
from build_johto_events import EVENT_CLASSES, event_page, ruby
from generate_sinnoh_original_j10a import walkable
from un02_route2_draft import NORTH_CLOSED_EDGE, NORTH_STOP, SOUTH, SOUTH_LANDING, route_drawing
from un03_kanto_corridor_draft import source_cases as corridor
from un03_kanto_gym_source import source_cases as gym
from un03_striaton_gym_floorplan import ENTRY, GUIDE_TALK
from un03_striaton_dreamyard_preview import CITY_E, CITY_E_IN, CITY_S, CITY_S_IN, YARD_STOP, YARD_W, YARD_W_IN

IDS = {
    "route": ("unova:bw:route_02", 4047),
    "city": ("unova:bw:striaton_city", 4066),
    "yard": ("unova:bw:dreamyard", 4018),
    "gym": ("unova:bw:striaton_gym", 4067),
}
# Face into each receiving map. The gym exit is on its interior apron,
# leaving the building perimeter fully blocked. No decorative facade touched.
LINKS = (
    (("route", NORTH_CLOSED_EDGE, NORTH_STOP, 2), ("city", CITY_S, CITY_S_IN, 8)),
    (("city", CITY_E, CITY_E_IN, 4), ("yard", YARD_W, YARD_W_IN, 6)),
    (("city", (22, 7), (22, 8), 2), ("gym", ENTRY, (11, 28), 8)),
)


def mask_from(case):
    raw, mask, *_ = case
    m = loads(raw)
    w,h = m.attrs["@width"],m.attrs["@height"]
    require(not m.attrs["@events"], "attached map must not feed access proof")
    return {(x,y) for y in range(h) for x in range(w) if mask[x+y*w]}


def distance(mask, start, target):
    require(start in mask and target in mask, f"not walkable: {start}, {target}")
    q = deque([(start,0)])
    seen = {start}
    while q:
        (x,y), d = q.popleft()
        if (x,y) == target:
            return d
        for c in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
            if c in mask and c not in seen:
                seen.add(c)
                q.append((c,d+1))
    return None


def proof(archive):
    registry = (ROOT / REGISTRY).read_bytes()
    claims = source_json(registry)["maps"]
    for key,num in (*IDS.values(), ("unova:bw:ns_castle",4040)):
        require(claims[key]["id"] == num and claims[key]["state"] == "reserved" and
                claims[key]["owner"] == "unova", "registry claim drifted")
    require(len({v["id"] for v in claims.values() if v["id"] in {n for _,n in IDS.values()}})==len(IDS)
            and all(sum(v["id"]==n for v in claims.values())==1 for _,n in IDS.values()),
            "registry ID collision")
    outside, inside = {}, {}
    corridor(archive, detached_output=outside)
    gym(archive, detached_output=inside)
    route = route_drawing()
    def baseline_closed():
        return not walkable(route,*NORTH_CLOSED_EDGE) and route["access"] == [SOUTH]
    require(baseline_closed(), "Route 2 baseline must not transfer north")
    # Preserve the proven Route 2 raster. Its existing north stays blocked;
    # this detached shape models the single would-be changed tile only.
    route_mask={(x,y) for x in range(route["width"]) for y in range(route["height"]) if walkable(route,x,y)}
    masks={"route": route_mask | {NORTH_CLOSED_EDGE}, "city": mask_from(outside["striaton"]),
           "yard": mask_from(outside["dreamyard"]), "gym": mask_from(inside["0"])}
    triggers={(n,p) for pair in LINKS for n,p,_,_ in pair}
    require(len(triggers)==6, "duplicate portal")
    records=[]
    for pair in LINKS:
        for ((src, threshold, landing, _), (dst, peer, arrival, face)) in (pair, pair[::-1]):
            require((src,landing) not in triggers and (dst,arrival) not in triggers and
                    distance(masks[src],threshold,landing)==1 and distance(masks[dst],peer,arrival)==1,
                    "blocked transfer or return loop")
            page=event_page(warp=(IDS[dst][1],*arrival), touch=True)
            page.attrs["@list"][0].attrs["@parameters"][4]=face
            event=ruby("RPG::Event",id=1,name=b"UN03 detached candidate access",
                       x=threshold[0],y=threshold[1],pages=[page])
            recovered=loads(serialize(event,EVENT_CLASSES))
            a=recovered.attrs
            pg=a["@pages"]
            cmd=pg[0].attrs["@list"]
            require((a["@x"],a["@y"])==threshold and len(pg)==1 and pg[0].attrs["@trigger"]==1
                    and [c.attrs["@code"] for c in cmd]==[201,0] and
                    cmd[0].attrs["@parameters"][:5]==[0,IDS[dst][1],*arrival,face],
                    "transfer command changed in RGSS serialization")
            records.append([src, threshold, dst, arrival, face])
    tests=(("route",SOUTH_LANDING,NORTH_STOP,37),("city",CITY_S_IN,CITY_E_IN,38),
           ("city",CITY_S_IN,(22,8),None),("city",(22,8),CITY_E_IN,None),
           ("yard",YARD_W_IN,YARD_STOP,25),("gym",(11,28),GUIDE_TALK,None))
    walks=[]
    for name,a,b,expect in tests:
        # Never traverse another transfer trigger when walking to a landing.
        walk_mask=masks[name]-{p for n,p in triggers if n==name}
        steps=distance(walk_mask,a,b)
        require(steps is not None and steps>0 and distance(walk_mask,b,a)==steps and
                (expect is None or steps==expect), "broken untriggered return corridor")
        walks.append([name,a,b,steps])
    require(baseline_closed() and registry == (ROOT / REGISTRY).read_bytes(), "baseline was altered")
    return {"reciprocal_pairs":3, "detached_commands":records, "round_trip_walks":walks,
            "existing_route_north_closed":True, "map_ids_added":0, "maps_or_events_mounted":0,
            "archive_images_emitted":0, "engine_tested":False, "published":False}


if __name__ == "__main__":
    print("UNOVA_UN03_KANTO_ACCESS_CONTRACT_SOURCE_ONLY",
          json.dumps(proof(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True))
