"""Detached QA for the accepted Azure Bay silhouette and unchanged access."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

PIN="20205a1ef79766b783b72add9989741ad46c3888"
SHOW="d0f644b812f5544408e78e3dfb6534dbce2722a9312813bdff9c95f2b250ca37"
COL="16dc80e5942584330eafe7507a1f23957cef751e4773a6c6038bff9bca9ad12d"
BAY="AZURE_BAIA"
STRAIT="AZURE_ESTREITO"
DEN="GRUTA_DO_ESPIRITO"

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
    raw=Path(__file__).with_name("baia-azure-v1-geometry.json").read_bytes()
    need(sha256(raw).hexdigest()==COL,"unapproved review geometry")
    doc=json.loads(raw)
    a,z=(41,84),(40,37)
    e={tuple(p) for p in doc["banks"]["ARR"]["floor"]}
    w={tuple(p) for p in doc["banks"]["DEN"]["floor"]}
    need(doc["dims"]==[70,101] and len(e)==31 and len(w)==104,"changed dry bank sizes")
    need(not e&w and set(dist(a,e|w))==e and set(dist(z,e|w))==w,"unapproved foot crossing")
    for start,bank,pos,steps in [(a,e,(40,83),1),(a,e,(45,82),5),(z,w,(38,32),6),(z,w,(36,30),10),
                                 (z,w,(44,33),7),(z,w,(43,31),8),(z,w,(37,37),2)]:
        need(pos not in bank,"actor tile changed")
        d=dist(start,bank)
        target=min((p for p in near(pos) if p in d),key=d.get)
        need(d[target]==dist(target,bank).get(start)==steps,"original actor approach changed")

def source(root):
    need(subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN,"wrong source")
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as b
    import kalos_azure_bay as a
    import kalos_sea_spirits_den as d
    need(all(Path(x.__file__).resolve().is_relative_to(root) for x in (b,a,d)),"wrong module")
    catalog=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    owners={m["id"]:m["symbol"] for m in catalog["maps"]}
    need(catalog["source"]==PIN and [owners[i] for i in (5018,5019,5060)]==[BAY,STRAIT,DEN],"map ownership")
    before=b.opening_layouts(azure_bay_mode=True)
    need(set(before[BAY]["links"])=={STRAIT} and DEN not in before and a.SURF_REQUIRED==STRAIT,"optional Den or Surf drift")
    view=b.opening_layouts(sea_den_mode=True)
    y=view[BAY]
    need(set(y["links"])=={STRAIT,DEN} and len(y["local_tile_slots"])==22 and
         all(len(row)==33 for row in y["local_tile_slots"]),"source links or extent changed")
    def shape(link):return link["trigger"],link["standing"]
    for n,key,p,q in [(1,STRAIT,([16,21],[16,20]),([15,0],[15,1])),(2,DEN,([18,4],[18,5]),([12,18],[12,17]))]:
        link=y["links"][key]
        need(link["event"]==n and shape(link)==p and shape(view[key]["links"][BAY])==q,"original pair changed")
    need(d.GATE==(BAY,DEN) and d.FERRIES[BAY]==(6201,(18,9),(16,17),DEN,STRAIT),"gate or ferry changed")
    pg=b.event_page(warp=(5060,12,17),touch=True)
    d.gate(pg)
    guard,warp,*_=pg.attrs["@list"]
    need(guard.attrs["@parameters"]==[12,b"BlueKalosSeaSpiritsDen.door_open?"] and
         warp.attrs["@code"]==201 and warp.attrs["@indent"]==1,"original conditional transfer changed")

if __name__=="__main__":
    geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True))
        print("KALOS_BAIA_AZURE_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
            map=5018,preview_sha256=SHOW,dry_banks=[31,104],foot_crossing=False,strait=5019,optional_den=5060,
            den_early=False,events_changed=0,native=False,published=False),sort_keys=True))
