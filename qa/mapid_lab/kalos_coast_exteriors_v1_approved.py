"""Detached approved Ranch and Marina geometry on exact source profiles."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
PIN="20205a1ef79766b783b72add9989741ad46c3888"
RAN="RANCHO_BAA";MAR="COUMARINE_MARINA";R12="R12_LESTE";RSEDE="RANCHO_BAA_SEDE";STA="COUMARINE_ESTACAO_MARINA"
SPECS={
 "rancho":(5133,RAN,[83,72],[27,20],"06322bf76dbafe3ed56f7d5dc0cfa6343964c03e99ca41416db86cab38738595",
    "c826c22a8fc544814c95f49a7831b899e72a53d1743e7885711dcc767b7b9a2c","d4fe399dde3438e6acbe4501dde5be6bf54563cfaba9822d0fa751d2a0ba5d50"),
 "marina":(5042,MAR,[102,62],[31,21],"ba81f8b86e1711f01902fbf08f7d73b26d656cae65f857012e0d66c5a9de4f02",
    "86f98aa94effa7b471c004f6bd45eba9fd91172f1f73984515a80554dbf73859","3b0181dea673957fab64bd7dc351b87d9b485cbfe9a402804bc6c70a847d82a4")
}
PORTS={RAN:{R12:(5119,[[13,19],[13,18]],[[14,0],[14,1]]),RSEDE:(5134,[[13,6],[13,7]],[[7,10],[7,9]])},
       MAR:{R12:(5119,[[0,13],[1,13]],[[34,12],[33,12]]),STA:(5041,[[23,7],[23,8]],[[9,14],[9,13]])}}

def need(ok,msg):
    if not ok:raise ValueError(msg)

def walk(start,dry):
    q=deque([start]);d={start:0}
    need(start in dry,"blocked origin")
    while q:
        x,y=q.popleft()
        for p in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
            if p in dry and p not in d:d[p]=d[x,y]+1;q.append(p)
    return d

def verify(p,key):
    mid,name,(w,h),_,_,_,_=SPECS[key]
    need(p["id"]==mid and p.get("dims",p.get("dimensions"))==[w,h] and p.get("private_only",p.get("private")) is True,
         "wrong approved draft")
    slots=p.get("ports",p.get("port"));need(set(slots)==set(PORTS[name]),"unexpected map role")
    for k,(dest,own,peer) in PORTS[name].items():
        need((slots[k]["target"],slots[k]["native"],slots[k]["reverse_native"])==(dest,own,peer),"port role drift")
    dry={tuple(q) for q in p["cells"]}
    start=(44,70) if key=="rancho" else (1,36)
    d=walk(start,dry)
    need(d.keys()==dry and len(dry)==len(p["cells"])==(454 if key=="rancho" else 1255) and
         all(0<x<w-1 and 0<y<h-1 for x,y in dry),"path network or border altered")
    if key=="rancho":
        need(d.get((22,28))==walk((22,28),dry).get(start)==64 and
             min(d[p] for p in ((39,61),(41,61),(40,60),(40,62)) if p in d)==12 and
             (22,28) not in walk(start,{p for p in dry if p[1]!=67}),"ranch or sign approach changed")
    else:
        for p,n in [((17,8),44),((64,47),74),((86,46),95)]:
            need(d.get(p)==walk(p,dry).get(start)==n,"dock or station approach changed")
        need((86,45) not in dry and (17,8) not in walk(start,{(x,y) for x,y in dry if y!=30 or not 14<=x<=20}),
             "new no-rail passage or west pier bypass")

def source(path,key):
    need(subprocess.check_output(["git","-C",str(path),"rev-parse","HEAD"],text=True).strip()==PIN,"wrong source")
    sys.path[:0]=[str(path/"qa/kalos_fossil_windows"),str(path/"scripts/regions"),str(path)]
    import kalos_opening_bundle as b
    import kalos_coumarine_coast as c
    import kalos_coumarine_rail as r
    need(all(Path(m.__file__).resolve().is_relative_to(path) for m in (b,c,r)),"wrong module")
    cat=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes());rows={m["id"]:m for m in cat["maps"]}
    mid,name,_,(w,h),_,_,geom=SPECS[key]
    need(cat["source"]==PIN and rows[mid]["symbol"]==name and rows[mid]["geometry_sha256"]==geom,"catalog drift")
    coast=b.opening_layouts(coumarine_coast_mode=True)
    rail=b.opening_layouts(coumarine_rail_mode=True)
    base=b.opening_layouts(route12_surf_mode=True)
    need(name not in base,"area unexpectedly exists in pre-coast profile")
    need(set(coast[name]["links"])==(set(PORTS[name]) if key=="rancho" else {R12}) and
         set(rail[name]["links"])==set(PORTS[name]),"wrong profile-specific links")
    view=rail[name]
    need(len(view["local_tile_slots"])==h and all(len(row)==w for row in view["local_tile_slots"]),"source extent")
    def shape(p):return [p["trigger"],p["standing"]]
    for k,(mid,own,peer) in PORTS[name].items():
        need(rows[mid]["symbol"]==k and shape(view["links"][k])==own and
             shape(rail[k]["links"][name])==peer,"source pair drift")
    if key=="rancho":
        need(c.EVENTS[RAN]==((1901,(13,12),"KALOS_R12_RANCH_NOTICE","ranch_notice"),),"ranch actor role drift")
    else:
        need("COUMARINE_ESTACAO_ALTA" not in rail[MAR]["links"] and
             STA in rail["COUMARINE_ESTACAO_ALTA"]["links"] and
             "COUMARINE_ESTACAO_ALTA" in rail[STA]["links"],"boarding left the station")

if __name__=="__main__":
    key=sys.argv[1]
    mid,_,_,_,dig,preview,_=SPECS[key]
    data=Path(__file__).with_name(key+"-v1-geometry.json").read_bytes()
    need(sha256(data).hexdigest()==dig,"unapproved sample")
    verify(json.loads(data),key)
    if sys.argv[2:]!=["--local"]:
        source(Path(sys.argv[2]).resolve(strict=True),key)
        print("KALOS_"+key.upper()+"_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
            map=mid,preview_sha256=preview,reachable=454 if key=="rancho" else 1255,
            profile_separation=True,events_changed=0,native=False,published=False),sort_keys=True))
