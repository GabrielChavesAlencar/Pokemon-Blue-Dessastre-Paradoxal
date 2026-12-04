"""UN02 source-only facade and approach rehearsal, no MapID allocation or live event."""
from collections import deque
from hashlib import sha256
import json

from source_inventory import opening, require, loads
from generate_sinnoh_original_j10a import GRASS, at, fill, walkable, validate_scene
from author_sinnoh_playable_j10 import build_rxdata
from un02_bianca_house_draft import ACTORS, ARRIVAL, DOOR, PLAYER_SCENE, validate_layout

SITE = (2, 15, 6, 16)
EXTERIOR_DOOR = (4, 16)
EXTERIOR_RETURN = (4, 17)
# Include both possible travel points, their search radius and the extra south step(s).
TRAVEL = {(x+dx,y+dy) for x,y in ((10,13),(25,15))
          for dx in range(-1,2) for dy in range(-2,4)}

def distance(start, target, clear):
    require(clear(*start) and clear(*target), "blocked endpoint")
    todo, seen = deque([(start,0)]), {start}
    while todo:
        (x,y), steps = todo.popleft()
        if (x,y) == target:
            return steps
        for p in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)):
            if p not in seen and clear(*p):
                seen.add(p)
                todo.append((p,steps+1))
    raise ValueError("disconnected approach")

def check_approach(scene, doors, return_tile=EXTERIOR_RETURN, threshold=EXTERIOR_DOOR):
    occupied = {tuple(d["threshold"]) for d in doors}
    reserved = occupied | TRAVEL
    require(not {threshold,return_tile} & reserved, "new door overlaps the original doors or traveler")
    require(return_tile == (threshold[0],threshold[1]+1), "return must appear one step south of threshold")
    original = {}
    for first, second in opening.LINKS:
        for (src,p,arrival),(target,_,_) in ((first,second),(second,first)):
            if src == opening.NUVEMA:
                require(any(d["destination"] == target and tuple(d["threshold"]) == p for d in doors),
                        "original threshold changed")
                original[target] = arrival
    require(set(original) == {opening.HOUSE,opening.LAB,opening.ROUTE}, "original door inventory changed")
    arrivals = set(original.values())
    def clear(x,y):
        return (x,y) not in reserved | {threshold} and walkable(scene,x,y)
    require(walkable(scene,*threshold) and clear(*return_tile), "blocked facade or return")
    for p in arrivals:
        require(p != return_tile and abs(p[0]-threshold[0])+abs(p[1]-threshold[1]) > 1,
                "new entrance occupies an original landing tile")
    # The agent occupies an unknown single spot in its bounded envelope; the strict first test
    # excludes the entire envelope. The other routes remain reachable without stepping on a trigger.
    paths = {key: distance(p,return_tile,clear) + 1 for key,p in original.items()}
    for d,p in original.items():
        require(distance(return_tile,p,clear) + 1 == paths[d], "round trip changed")
    return paths

def facade(*, geometry=False):
    original, receipt = opening.generate()
    row = receipt["maps"][opening.NUVEMA]
    data = original[row["file"]]
    scene = opening.nuvema()
    for d in row["candidate_doors"]:
        p = tuple(d["threshold"])
        scene["access"].append(p)
        at(scene, 1, *p, opening.DOOR)
    pre = tuple(tuple(layer) for layer in scene["layers"])
    xa,ya,xb,yb = SITE
    footprint = {(x,y) for x in range(xa,xb+1) for y in range(ya,yb+1)}
    require(not footprint & TRAVEL, "facade encroaches on the travel agent")
    w,h = scene["width"], scene["height"]
    require(all(pre[0][y*w+x] == GRASS and pre[1][y*w+x] == pre[2][y*w+x] == 0 for x,y in footprint),
            "facade overwrites pilot features")
    fill(scene, 1, *SITE, opening.WALL)
    for x in (3,5):
        at(scene,2,x,16,opening.WINDOW)
    at(scene,1,*EXTERIOR_DOOR,opening.DOOR)
    scene["access"].append(EXTERIOR_DOOR)
    scene["landmarks"].append(EXTERIOR_RETURN)
    validate_scene(scene)
    paths = check_approach(scene,row["candidate_doors"])
    walk = validate_layout() - set(ACTORS.values())
    steps_in = distance(ARRIVAL, PLAYER_SCENE, lambda x,y:(x,y) in walk)
    steps_out = distance(PLAYER_SCENE, DOOR, lambda x,y:(x,y) in walk)
    art = original["BlueOriginalOpening.png"]
    clone = build_rxdata({**scene,"tileset_id":1},art)
    a,b = loads(data),loads(clone)
    require(not b.attrs["@events"] and a.attrs.keys() == b.attrs.keys(), "facade must remain unmounted")
    require(all(a.attrs[k] == b.attrs[k] for k in ("@width","@height","@tileset_id")), "pilot dimensions changed")
    # Compare actual serialized terrain, not just mutable plan objects.
    a,b = a.attrs["@data"].data,b.attrs["@data"].data
    require(a[:20] == b[:20] and len(a) == len(b), "serialized terrain dimensions changed")
    for z in range(3):
        for y in range(h):
            for x in range(w):
                i = 20+2*(z*w*h+y*w+x)
                if (x,y) not in footprint:
                    require(a[i:i+2] == b[i:i+2], "tile outside facade changed")
    if geometry:
        return data, clone
    return {"nuvema_baseline_sha256":sha256(data).hexdigest(), "facade_copy_sha256":sha256(clone).hexdigest(),
            "exterior_threshold": EXTERIOR_DOOR, "exterior_return":EXTERIOR_RETURN,
            "interior_arrival":ARRIVAL, "interior_threshold":DOOR, "walk_to_threshold_steps":paths,
            "interior_steps_to_scene":steps_in, "interior_steps_scene_to_exit":steps_out,
            "mapid_allocated":False, "native_events":False, "writes_to_game":False}

if __name__ == "__main__":
    print("UNOVA_UN02_NUVEMA_FACADE_SOURCE_ROUNDTRIP_ONLY",json.dumps(facade(),sort_keys=True))
