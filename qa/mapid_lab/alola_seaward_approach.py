"""Author's sealed dry entrance to Seaward Cave; no files are installed."""
import json
from hashlib import sha256

from galar_postwick_pilot import HERE, dry_cells, loads, map_bytes, reachable

KEY = "alola:usum:seaward_cave"
MAPS = {6036: "alola:usum:melemele_meadow", 6037: KEY, 6038: "alola:usum:kalae_bay"}
SIZE = (34, 26)
CAPS = {"meadow": {"map":6036,"edge":[25,0],"approach":[25,1],"enabled":False},
        "lower_cave": {"edge":[12,25],"approach":[12,24],"enabled":False}}
ANCHORS = {"arrival_shelf":[25,4], "upper_bend":[21,6], "story_pocket":[11,15], "lower_ledge":[12,21]}
TILES = {"B":494, "W":505, "O":557, ".":610}
ROLES = {494:[15,0,0],505:[15,0,4],557:[15,0,0],610:[0,0,0]}


def need(ok, cause):
    if not ok:
        raise ValueError(cause)


def read(name):
    return json.loads((HERE / name).read_bytes())


def ownership(registry, candidate):
    for mid, key in MAPS.items():
        matches = [(k, r) for k,r in registry["maps"].items() if r.get("id") == mid]
        plans = [r for r in candidate["maps"] if r["id"] == mid or r["key"] == key]
        need(len(matches)==len(plans)==1 and matches[0][0]==key and
             matches[0][1]["owner"]=="alola" and matches[0][1]["state"]=="reserved" and
             plans[0]["key"]==key and plans[0]["id"]==mid and plans[0]["state"]=="reference_only",
             "reserved Alola map identity changed")


def stage_in_memory(doc, receipt):
    w,h=SIZE
    need(doc["schema"]==1 and doc["key"]==KEY and doc["reference_id"]==6037 and
         tuple(doc["size"])==SIZE and doc["caps"]==CAPS and doc["anchors"]==ANCHORS,
         "opening identities or sealed approaches changed")
    rows=doc["rows"]
    need(len(rows)==h and all(len(r)==w and set(r)<=set(TILES) for r in rows),
         "not a rectangular Kanto cave grid")
    border={(x,y) for x in range(w) for y in range(h) if x in (0,w-1) or y in (0,h-1)}
    need({(x,y) for y,r in enumerate(rows) for x,c in enumerate(r) if c=="B"}==border,
         "boundary is not completely sealed")
    observed={i:receipt["roles"].get(str(i)) for i in TILES.values()}
    need(receipt["kanto_reference_source_map_id"]==36 and receipt["source_palette_slot"]==6 and
         observed==ROLES,"pinned Mt. Moon tile roles changed")
    cells=[TILES[c] for r in rows for c in r]+[0]*(w*h*2)
    passage=[0]*(max(ROLES)+1)
    for n,v in ROLES.items():
        passage[n]=v[0]
    dry=dry_cells(w,h,cells,passage)
    arrivals={tuple(c["approach"]) for c in CAPS.values()}
    points=arrivals|{tuple(xy) for xy in ANCHORS.values()}
    a=tuple(CAPS["meadow"]["approach"])
    b=tuple(CAPS["lower_cave"]["approach"])
    need(points<=dry and reachable(a,dry)==dry and 120<=len(dry)<=300,
         "an intended chamber or approach is cut off")
    need(b not in reachable(a,dry-{(x,22) for x in range(w)}),"lower shelf has a bypass")
    blob=map_bytes(w,h,cells,6)
    game=loads(blob).attrs
    need(game["@events"]=={} and game["@encounter_list"]==[] and
         game["@autoplay_bgm"] is False and game["@autoplay_bgs"] is False,
         "the sealed candidate must not contain gameplay")
    return {"reference_id":6037,"dry_cells":len(dry),"maps_written":0,
            "caps_sealed":2,"story_events":0,"integrated":False,"native":False,
            "shape_sha256":sha256(blob).hexdigest()}


if __name__=="__main__":
    ownership(read("extended_registry.json"), read("alola_lab_candidate.json"))
    print(json.dumps(stage_in_memory(read("alola_seaward_approach_layout.json"),
                                   read("galar_mine01_source_roles.json")), sort_keys=True))
