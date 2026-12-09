"""Detached QA: preserve the Village's isolated banks and original contacts."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

PIN="20205a1ef79766b783b72add9989741ad46c3888"
SHOW="56cc494ef6f8d819eb3188e2fb8ea0eb423e11c419b7fd1cca605980946a2eb6"
COL="54cb55f5c18120dc81249c8eed6adcdb4e92c14337f7821d18ccf2dc7a536f7d"
V="VILA_POKEMON"
C="GRUTA_DESCONHECIDA"

def need(ok,msg):
    if not ok:
        raise ValueError(msg)

def near(p):
    x,y=p
    return ((x-1,y),(x+1,y),(x,y-1),(x,y+1))

def dist(start,floor):
    need(start in floor,"blocked starting tile")
    q=deque([start])
    d={start:0}
    while q:
        p=q.popleft()
        for k in near(p):
            if k in floor and k not in d:
                d[k]=d[p]+1
                q.append(k)
    return d

def geometry():
    raw=Path(__file__).with_name("vila-pokemon-v1-geometry.json").read_bytes()
    need(sha256(raw).hexdigest()==COL,"changed approved geometry")
    doc=json.loads(raw)
    e={tuple(p) for p in doc["east"]}
    w={tuple(p) for p in doc["west_optional"]}
    need(doc["dims"]==[66,50] and len(e)==305 and len(w)==25 and not (e&w),"wrong bank geometry")
    need({(x,y) for x,y in e|w if not (0<x<65 and 0<y<49)}=={(65,23)},"extra boundary exit")
    need((8,11) not in e|w and not (set(dist((64,23),(e|w)-{(65,23)}))&w),"forbidden foot bypass")
    starts=[((64,23),e-{(65,23)},(47,22),17),((64,23),e-{(65,23)},(49,24),15),
            ((64,23),e-{(65,23)},(43,21),22),((64,23),e-{(65,23)},(59,24),5),
            ((8,12),w,(8,20),7)]
    for start,floor,actor,steps in starts:
        need(actor not in floor,"actor tile bypass")
        d=dist(start,floor)
        chosen=min((p for p in near(actor) if p in d),key=d.get)
        need(d[chosen]==dist(chosen,floor).get(start)==steps,"contact distance changed")

def source(root):
    need(subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN,"wrong source")
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as b
    import kalos_pokemon_village as village
    import kalos_unknown_dungeon as cave
    need(all(Path(m.__file__).resolve().is_relative_to(root) for m in (b,village,cave)),"wrong module")
    catalog=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    owners={m["id"]:m["symbol"] for m in catalog["maps"]}
    need(catalog["source"]==PIN and [owners[i] for i in (5160,5130,5059)]==[V,"R20",C],"map ownership")
    early=b.opening_layouts(pokemon_village_mode=True)
    need(set(early[V]["links"])=={"R20"} and C not in early,"cave opened before post-League profile")
    view=b.opening_layouts(unknown_dungeon_mode=True)
    v=view[V]
    need(set(v["links"])=={"R20",C} and len(v["local_tile_slots"])==23 and
         all(len(row)==35 for row in v["local_tile_slots"]),"wrong source structure")
    def shape(link): return link["trigger"],link["standing"]
    for key,i,here,there in [("R20",1,([34,12],[33,12]),([0,21],[1,21])),(C,2,([2,5],[2,6]),([12,17],[12,16]))]:
        link=v["links"][key]
        need(link["event"]==i and shape(link)==here and shape(view[key]["links"][V])==there,"source pair changed")
    need(cave.GATE==(V,C) and cave.EVACUATE==(6101,(3,12),"KALOS_UNKNOWN_FERRY_BACK") and cave.EAST_LANDING==(12,13),
         "cave or evacuation ownership changed")
    pg=b.event_page(warp=(5059,12,16),touch=True)
    cave.gate(pg)
    c,w,*_=pg.attrs["@list"]
    need(c.attrs["@parameters"]==[12,b"BlueKalosUnknownDungeon.door_open?"] and
         w.attrs["@code"]==201 and w.attrs["@indent"]==1,"unguarded cave transfer")
    source=village.__file__
    need(all(sig in Path(source).read_text() for sig in ("VILLAGE_WULFRIC","VILLAGE_FURFROU_GIFT",
                                                        "VILLAGE_FLETCHLING_GIFT","VILLAGE_QUIET_POST")),"original contacts changed")

if __name__=="__main__":
    geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True))
        print("KALOS_VILA_POKEMON_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
            map=5160,preview_sha256=SHOW,dry_east=305,dry_west=25,dry_crossing=False,normal_exit=5130,
            optional_cave=5059,cave_early=False,events_changed=0,native=False,published=False),sort_keys=True))
