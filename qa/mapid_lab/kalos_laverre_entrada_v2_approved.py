"""Check approved 5076 paths and service ownership without activating maps."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

PIN="20205a1ef79766b783b72add9989741ad46c3888"
SHOW="1d61556e5837053787d54da6dba5894b69ad5e18351a02ec3faf1b54b9fa72f6"
COLLISION="b2c34d31d634f30d95429a4f8c61445d188813efe92c77e78a0464fc1eb9f1dc"
ENTRY="LAVERRE_ENTRADA"
PLAZA="LAVERRE_CENTRO"
CLINIC="CENTRO_POKEMON_LAVERRE"

def need(ok, msg):
    if not ok:
        raise ValueError(msg)

def walk(start, dry):
    need(start in dry,"blocked origin")
    queue=deque([start])
    d={start:0}
    while queue:
        x,y=p=queue.popleft()
        for q in [(x-1,y),(x+1,y),(x,y-1),(x,y+1)]:
            if q in dry and q not in d:
                d[q]=d[p]+1
                queue.append(q)
    return d

def geometry():
    raw=Path(__file__).with_name("laverre-entrada-v2-geometry.json").read_bytes()
    need(sha256(raw).hexdigest()==COLLISION,"collision drift")
    doc=json.loads(raw)
    tiles={tuple(x) for x in doc["tiles"]}
    triggers={(17,29),(39,0)}
    a,b=(17,28),(39,1)
    need(doc["dims"]==[64,30] and len(tiles)==len(doc["tiles"])==219 and triggers<=tiles,"approved extent drift")
    need({(x,y) for x,y in tiles if not (0<x<63 and 0<y<29)}==triggers,"unapproved edge opening")
    need(walk(a,tiles-triggers).get(b)==walk(b,tiles-triggers).get(a)==49,"route is not walkable both ways")

def source(root):
    need(subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN,"wrong source")
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as bundle
    import kalos_laverre_services as service
    need(all(Path(m.__file__).resolve().is_relative_to(root) for m in (bundle,service)),"wrong module")
    cat=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    byid={m["id"]:m["symbol"] for m in cat["maps"]}
    need(cat["source"]==PIN and [byid[i] for i in (5076,5074,5032,5123)]==[ENTRY,PLAZA,CLINIC,"R14"],"map ownership drift")
    old=bundle.opening_layouts(laverre_trail_mode=True)
    need(set(old[ENTRY]["links"])=={"R14"} and PLAZA not in old and CLINIC not in old,"services leaked into prior profile")
    view=bundle.opening_layouts(laverre_services_mode=True)
    house=view[ENTRY]
    need(set(house["links"])=={"R14",PLAZA} and len(house["local_tile_slots"])==18 and
         all(len(row)==25 for row in house["local_tile_slots"]),"entry links or shape changed")
    def shape(link):
        return link["trigger"],link["standing"]
    for key,evt,a,b,c,d in [("R14",1,[12,17],[12,16],[17,0],[17,1]),
                             (PLAZA,2,[12,0],[12,1],[17,24],[17,23])]:
        link=house["links"][key]
        need(link.get("event",evt)==evt and shape(link)==(a,b) and shape(view[key]["links"][ENTRY])==(c,d),
             "source pair changed")
    actual=view[PLAZA]["links"][CLINIC]
    need(actual["event"]==3 and shape(actual)==([26,7],[26,8]) and
         shape(view[CLINIC]["links"][PLAZA])==([9,11],[9,10]) and
         (ENTRY,CLINIC) not in service.EDGES and (PLAZA,CLINIC) in service.EDGES,
         "Center moved or duplicated")
    data=Path(service.__file__).read_text()
    need(all(x in data for x in ('"KALOS_LAVERRE_NURSE"', '"KALOS_LAVERRE_MART"', '"KALOS_LAVERRE_PC"')),
         "Center/Mart service ownership changed")

if __name__=="__main__":
    geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True))
        print("KALOS_LAVERRE_ENTRADA_APPROVED_V2_GEOMETRY_QA_OK "+json.dumps(dict(
            map=5076,preview_sha256=SHOW,dry_each_way=49,contacts=2,center_host=5074,center_target=5032,
            events_changed=0,native=False,published=False),sort_keys=True))
