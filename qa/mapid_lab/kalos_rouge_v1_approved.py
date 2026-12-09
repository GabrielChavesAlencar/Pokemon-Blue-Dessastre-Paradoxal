"""Isolated QA for the accepted Rouge annex draft; no runtime activation."""
from collections import deque
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import subprocess
import sys

PIN = "20205a1ef79766b783b72add9989741ad46c3888"
PREVIEW = "4b2a2d09b0ed53e6313b9e6d3d4dd4e56ec9db740b191631b5878fe6d7554e2d"
COLLISION = "db57fe68b306b6408e16b21b8ab3f2bafc74675b4bc399a3041ad361f87852f4"
ROUGE = "LUMIOSE_ROUGE_ISOLADA"
# id, draft contact, draft approach, original contact, original approach, return
PORTS = [
 (5048,(29,39),(29,38),(14,19),(14,18),((13,17),(13,16))),
 (5096,(24,5),(24,6),(14,3),(14,4),((9,13),(9,12))),
 (5089,(10,15),(11,15),(5,8),(6,8),((8,11),(8,10))),
 (5093,(47,15),(46,15),(23,8),(22,8),((8,11),(8,10))),
 (5090,(10,26),(11,26),(7,12),(8,12),((8,11),(8,10))),
 (5091,(47,26),(46,26),(21,12),(20,12),((8,11),(8,10))),
 (5092,(34,5),(34,6),(18,4),(17,4),((8,11),(8,10))),
]

def need(ok,msg):
    if not ok:
        raise ValueError(msg)

def distances(start,floor):
    need(start in floor,"blocked standing tile")
    queue=deque([start])
    dist={start:0}
    while queue:
        x,y=p=queue.popleft()
        for n in [(x-1,y),(x+1,y),(x,y-1),(x,y+1)]:
            if n in floor and n not in dist:
                dist[n]=dist[p]+1
                queue.append(n)
    return dist

def geometry():
    raw=Path(__file__).with_name("rouge-v1-geometry.json").read_bytes()
    need(sha256(raw).hexdigest()==COLLISION,"not the approved geometry")
    doc=json.loads(raw)
    ground={tuple(p) for p in doc["floor"]}
    triggers={p[1] for p in PORTS}
    need(doc["dimensions"]==[58,40] and len(ground)==len(doc["floor"])==411 and triggers<=ground,
         "floor or doors changed")
    need({(x,y) for x,y in ground if not (0<x<57 and 0<y<39)}=={(29,39)},"extra exterior link")
    stops=[p[2] for p in PORTS]
    views={x:distances(x,ground-triggers) for x in stops}
    expected=[51,41,40,30,29,51,22,31,33,42,12,45,17,56,32,56,15,21,47,43,32]
    for (a,b),d in zip(combinations(stops,2),expected):
        need(views[a].get(b)==views[b].get(a)==d,"bidirectional path changed")

def source(root):
    need(subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN,"wrong revision")
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as b
    import kalos_looker_first_case as l
    need(all(Path(m.__file__).resolve().is_relative_to(root) for m in (b,l)),"wrong source module")
    cat=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    owners={m["id"]:m["symbol"] for m in cat["maps"]}
    need(cat["source"]==PIN and owners[5098]==ROUGE and l.ALLEY==ROUGE,"wrong Rouge map")
    prior=b.opening_layouts(kiloude_rival_mode=True)
    need(ROUGE not in prior and ROUGE not in prior[l.STATION]["links"],"Rouge opens before Looker profile")
    view=b.opening_layouts(looker_mode=True)
    alley=view[ROUGE]
    keys={owners[p[0]] for p in PORTS}
    need(set(alley["links"])==keys and keys=={l.STATION,l.OFFICE,*l.VENUES} and
         all(ROUGE not in layout["links"] for k,layout in view.items() if k not in keys),
         "extra source destination in isolated Looker profile")
    full = b.opening_layouts(looker_mode=True,laverre_trail_mode=True)
    need(all(name in full and ROUGE not in full[name]["links"] for name in ("LUMIOSE_NORTE","R14")),
         "Rouge leaked into the city or R14 in the combined source profile")
    need(len(alley["local_tile_slots"])==20 and all(len(row)==29 for row in alley["local_tile_slots"]),
         "native rectangle changed")
    def shape(row):return tuple(row["trigger"]),tuple(row["standing"])
    for i,(mid,_,_,trigger,stand,back) in enumerate(PORTS,1):
        k=owners[mid]
        link=alley["links"][k]
        need(link["event"]==i and shape(link)==(trigger,stand) and shape(view[k]["links"][ROUGE])==back,
             f"source pair changed for {mid}")
    need(view[l.STATION]["links"][ROUGE]["event"]==2,"return station event changed")
    need(l.bind(object_with_no_event_context(), "NOT_ROUGE", set(), set(), "")==[], "binding scope changed")

def object_with_no_event_context():
    return object()

if __name__=="__main__":
    geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True))
        print("KALOS_ROUGE_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
            map=5098,preview_sha256=PREVIEW,walkable=411,dry_pairs=21,external_only=5048,
            local_doors=6,events_changed=0,native=False,published=False),sort_keys=True))
