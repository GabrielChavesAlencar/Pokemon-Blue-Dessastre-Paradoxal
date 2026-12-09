"""Detached check for the approved factory yard; no RPG map or save writes."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

PIN="20205a1ef79766b783b72add9989741ad46c3888"
SHOW="0e4c8fc631cf9e59e2f430f03a9c8f1effa72cd39fc1b2772e0816085d263205"
COL="d5361e2a7db5776be3903eac2b7c73aa63d1cdb395d259af3c4eec2e8572dae3"
YARD="FABRICA_POKEBOLAS_PATIO"
FACTORY="FABRICA_POKEBOLAS_PRODUCAO"
CITY="LAVERRE_CENTRO"

def need(ok,msg):
    if not ok:
        raise ValueError(msg)

def walk(start,floor):
    need(start in floor,"blocked starting step")
    queue=deque([start])
    d={start:0}
    while queue:
        x,y=p=queue.popleft()
        for q in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)):
            if q in floor and q not in d:
                d[q]=d[p]+1
                queue.append(q)
    return d

def geometry():
    raw=Path(__file__).with_name("fabrica-patio-v1-geometry.json").read_bytes()
    need(sha256(raw).hexdigest()==COL,"not the approved geometry")
    doc=json.loads(raw)
    f={tuple(x) for x in doc["field"]}
    doors={(35,29),(35,71)}
    a,b=(35,30),(35,70)
    need(doc["dims"]==[70,72] and len(f)==len(doc["field"])==286 and doors<=f,"wrong floor data")
    need({(x,y) for x,y in f if not (0<x<69 and 0<y<71)}=={(35,71)},"new boundary warp")
    need(walk(a,f-doors).get(b)==walk(b,f-doors).get(a)==40,"route has drifted")
    sign=(30,38)
    need(sign not in f and min(d for p,d in walk(b,f-doors).items() if abs(p[0]-30)+abs(p[1]-38)==1)==36,
         "original sign approach changed")

def source(root):
    need(subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN,"wrong source")
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as b
    import kalos_ball_factory as f
    need(all(Path(m.__file__).resolve().is_relative_to(root) for m in (b,f)),"wrong modules")
    catalog=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    ids={m["id"]:m["symbol"] for m in catalog["maps"]}
    need(catalog["source"]==PIN and [ids[i] for i in (5050,5051,5074)]==[YARD,FACTORY,CITY],"ID ownership drift")
    before=b.opening_layouts(laverre_gym_mode=True)
    need(YARD not in before and YARD not in before[CITY]["links"],"yard opened prematurely")
    view=b.opening_layouts(ball_factory_mode=True)
    y=view[YARD]
    need(set(y["links"])=={FACTORY,CITY} and len(y["local_tile_slots"])==20 and
         all(len(row)==29 for row in y["local_tile_slots"]),"yard source links or extent changed")
    def shape(link): return link["trigger"],link["standing"]
    for n,dest,a,c,back in [(1,FACTORY,[14,9],[14,10],([15,20],[15,19])),
                             (2,CITY,[14,19],[14,18],([21,0],[21,1]))]:
        link=y["links"][dest]
        # The runtime builder numbers otherwise-unlabeled contacts in sorted target order.
        numbering={target:port.get("event",i) for i,(target,port) in enumerate(sorted(y["links"].items()),1)}
        need(numbering[dest]==n and shape(link)==(a,c) and shape(view[dest]["links"][YARD])==back,"source pair drift")
    need(view[CITY]["links"][YARD]["event"]==5 and f.GATES[(CITY,YARD)][0]==f.GATES[(YARD,FACTORY)][0]=="factory"
         and (YARD,CITY) not in f.GATES,"guard ownership changed")
    pg=b.event_page(warp=(5051,15,19),touch=True)
    f.gate(pg,"factory")
    cond,warp,*_=pg.attrs["@list"]
    need(cond.attrs["@parameters"]==[12,b"BlueKalosBallFactory.factory_open?"] and
         warp.attrs["@code"]==201 and warp.attrs["@indent"]==1,"conditional transfer changed")
    need('(3401, (11, 14), "PATIO_STATUS", "yard_status")' in Path(f.__file__).read_text(),"yard sign drift")

if __name__=="__main__":
    geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True))
        print("KALOS_FABRICA_PATIO_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
            map=5050,preview_sha256=SHOW,walkable=286,dry_each_way=40,production=5051,laverre=5074,
            contacts=2,events_changed=0,native=False,published=False),sort_keys=True))
