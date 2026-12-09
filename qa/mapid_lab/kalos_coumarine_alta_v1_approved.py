"""Coumarine Upper source and geometry check without publishing any graphic."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
PIN="20205a1ef79766b783b72add9989741ad46c3888"
GEOM="2794b2c05d5ad932b85bfa0e90557beef5db6b3fadb8209ef53029b30ce4e415"
SHOW="747bdbb5be5a6b2f5dedf76cb937745a39daff6f816b7f72c020a0a59da84317"
COL="6bcaf600bcec593b9510019b5e2d6188a321aa127816c782cfa5b6b06e9bf951"
TOWN="COUMARINE_ALTA";GYM="GINASIO_COUMARINE";R13="R13_NORTE";STA="COUMARINE_ESTACAO_ALTA"
PORTS={STA:(5040,[[9,9],[9,10]],[[8,12],[8,11]],0),
       "COUMARINE_CENTRO":(5038,[[23,8],[23,9]],[[7,10],[7,9]],19),
       GYM:(5056,[[28,8],[28,9]],[[14,23],[14,22]],74),
       R13:(5121,[[18,23],[18,22]],[[13,0],[13,1]],92)}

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

def verify(a):
    need((a["private"],a["id"],a["dimensions"])==(True,5037,[82,96]),"wrong approved draft")
    p=a["ports"];need(set(p)==set(PORTS),"unexpected map role")
    dry={tuple(q) for q in a["cells"]};s=(66,46);d=walk(s,dry)
    need(d.keys()==dry and len(dry)==len(a["cells"])==750 and
         all(0<x<81 and 0<y<95 for x,y in dry),"main component changed")
    for k,(mid,here,peer,n) in PORTS.items():
        need((p[k]["target"],p[k]["native"],p[k]["reverse"])==(mid,here,peer),"profile role drift")
        trigger,dst=map(tuple,p[k]["draft"])
        need(trigger not in dry and d.get(dst)==walk(dst,dry).get(s)==n,"route or sealed port changed")
    for k,y,lo,hi in ((GYM,26,19,28),(R13,83,17,27)):
        need(tuple(p[k]["draft"][1]) not in walk(s,{q for q in dry if q[1]!=y or not lo<=q[0]<=hi}),"unexpected level bypass")

def source(path):
    need(subprocess.check_output(["git","-C",str(path),"rev-parse","HEAD"],text=True).strip()==PIN,"wrong source")
    sys.path[:0]=[str(path/"qa/kalos_fossil_windows"),str(path/"scripts/regions"),str(path)]
    import kalos_opening_bundle as b
    import kalos_coumarine_gym as g
    import kalos_route13_fly as f
    need(all(Path(m.__file__).resolve().is_relative_to(path) for m in (b,g,f)),"wrong module")
    cat=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes());rows={m["id"]:m for m in cat["maps"]}
    need(cat["source"]==PIN and rows[5037]["symbol"]==TOWN and rows[5037]["geometry_sha256"]==GEOM,"catalog drift")
    need(TOWN not in b.opening_layouts(coumarine_coast_mode=True),"town leaked into coast-only")
    rail=b.opening_layouts(coumarine_rail_mode=True)
    gym=b.opening_layouts(coumarine_gym_mode=True)
    fly=b.opening_layouts(route13_fly_mode=True)
    profiles=[(rail,{STA,"COUMARINE_CENTRO"}),(gym,{GYM}),(fly,{R13})]
    keys=set()
    for layout,extra in profiles:
        keys|=extra; view=layout[TOWN]
        need(set(view["links"])==keys and len(view["local_tile_slots"])==24 and
             all(len(row)==35 for row in view["local_tile_slots"]),"profile gateways drift")
        for k in keys:
            mid,here,peer,_=PORTS[k];o=view["links"][k];r=layout[k]["links"][TOWN]
            need(rows[mid]["symbol"]==k and [o["trigger"],o["standing"]]==here and
                 [r["trigger"],r["standing"]]==peer,"native profile coordinates differ")
    copa=rows[5039]["symbol"]
    need(copa not in fly[TOWN]["links"] and copa in fly[GYM]["links"],"duplicate canopy door")
    need(g.GATES.get((TOWN,GYM))==("gym","actual Coumarine rival victory") and f.GATE==(TOWN,R13),"source gate ownership drift")
    gym_page=b.event_page(warp=(5056,14,22),touch=True)
    r13_page=b.event_page(warp=(5121,13,1),touch=True)
    g.gate(gym_page,"gym")
    f.gate(r13_page)
    for page,guard in ((gym_page,b"BlueKalosCoumarineGym.gym_open?"),(r13_page,b"BlueKalosRoute13Fly.route_open?")):
        commands=page.attrs["@list"]
        need(commands[0].attrs["@code"]==111 and commands[0].attrs["@parameters"]==[12,guard] and
             commands[1].attrs["@code"]==201 and commands[1].attrs["@indent"]==1,"generated gate or transfer drift")

if __name__=="__main__":
    data=Path(__file__).with_name("coumarine-alta-v1-geometry.json").read_bytes()
    need(sha256(data).hexdigest()==COL,"unapproved geometry")
    verify(json.loads(data))
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True))
        print("KALOS_COUMARINE_ALTA_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
            map=5037,preview_sha256=SHOW,reachable=750,paths=[19,74,92],gym_target=5056,
            canopy_direct=False,source_profiles=3,events_changed=0,native=False,published=False),sort_keys=True))
