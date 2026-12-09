"""Detached QA for Estreito Azure; no alternate foot crossings."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

PIN="20205a1ef79766b783b72add9989741ad46c3888"
SHOW="1064731cf322619595e8b888a3d0ebcab1d973996f6e38593ae38e2924f5858a"
COL="808db8bfb627ee8a863c6bbf1ced98f0dcb4332c88d691c17cd9fecb6eb03393"
BAY="AZURE_BAIA"
STRAIT="AZURE_ESTREITO"
ROUTE="R12_LESTE"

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
    raw=Path(__file__).with_name("estreito-azure-v1-geometry.json").read_bytes()
    need(sha256(raw).hexdigest()==COL,"unapproved review geometry")
    doc=json.loads(raw)
    def tiles(name):return {(x,y) for y,xs in doc[name] for x in xs}
    n,s,w=(tiles(name) for name in ("north","south","surf"))
    a,b,sign=(6,0),(8,37),(4,36)
    need(doc["dims"]==[46,38] and [len(n),len(s),len(w)]==[11,68,767],"dry and Surf geometry changed")
    need(not (n&s or w&(n|s)) and b not in dist(a,(n|s)-{sign}),"unapproved foot crossing")
    c=(n|s|w)-{sign}
    need(dist(a,c).get(b)==dist(b,c).get(a)==39,"Surf route length changed")

def source(root):
    need(subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN,"wrong source")
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as b
    import kalos_azure_bay as a
    import kalos_sea_spirits_den as d
    need(all(Path(x.__file__).resolve().is_relative_to(root) for x in (b,a,d)),"wrong module")
    catalog=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    owners={m["id"]:m["symbol"] for m in catalog["maps"]}
    need(catalog["source"]==PIN and [owners[i] for i in (5018,5019,5119)]==[BAY,STRAIT,ROUTE],"map ownership")
    for flag in ("azure_bay_mode","sea_den_mode"):
        view=b.opening_layouts(**{flag:True})
        y=view[STRAIT]
        need(set(y["links"])=={BAY,ROUTE} and len(y["local_tile_slots"])==22 and
             all(len(row)==27 for row in y["local_tile_slots"]),"source links or extent changed")
        def shape(link):return link["trigger"],link["standing"]
        nums={k:port.get("event",i) for i,(k,port) in enumerate(sorted(y["links"].items()),1)}
        for n,key,p,q in [(1,BAY,([15,0],[15,1]),([16,21],[16,20])),
                         (2,ROUTE,([12,21],[12,20]),([25,0],[25,1]))]:
            need(nums[key]==n and shape(y["links"][key])==p and shape(view[key]["links"][STRAIT])==q,
                 "original return pair changed")
    need(a.SURF_REQUIRED==STRAIT and len(a.sea_cells(STRAIT))==175 and
         d.FERRIES[STRAIT]==(6201,(16,4),(12,16),BAY,ROUTE),"Surf ownership or optional return changed")
    need('(2301, (10, 17), "KALOS_AZURE_SURF_SIGN", "strait")' in Path(a.__file__).read_text(),"original sign changed")

if __name__=="__main__":
    geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True))
        print("KALOS_ESTREITO_AZURE_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
            map=5019,preview_sha256=SHOW,dry_banks=[11,68],surf_tiles=767,surf_each_way=39,foot_crossing=False,
            original_peers=[5018,5119],events_changed=0,native=False,published=False),sort_keys=True))
