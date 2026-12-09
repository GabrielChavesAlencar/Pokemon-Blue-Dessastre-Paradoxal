"""Detached audit of the approved Camphrier geometry and pinned source passages."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

PIN="20205a1ef79766b783b72add9989741ad46c3888"
GEOM="8095cdb88a1280d7bc23e9513bc87c674022cf8fccb8cced43c5ea040dfba3fd"
APPROVED="af1b7b612b10005f893488f766c702a104c782a6faebdcdc3fc13f554e5e972c"
CELLS="6452866237c277545c23b232724bfdcb979ddcec81750025882174473178cb11"
PORTS={"R05":(5110,[[32,14],[31,14]],[[0,14],[1,14]],[[77,58],[76,58]]),
       "R07_LESTE":(5112,[[0,14],[1,14]],[[20,9],[19,9]],[[0,58],[1,58]]),
       "SHABBONEAU":(5139,[[15,6],[15,7]],[[9,12],[9,11]],[[38,36],[38,37]])}
STEPS={("R05","R07_LESTE"):75,("R05","SHABBONEAU"):59,("R07_LESTE","SHABBONEAU"):58}
BRIDGE={(x,y) for x in range(35,42) for y in range(37,49)}

def need(ok,why):
    if not ok:raise ValueError(why)

def steps(root,dry):
    need(root in dry,"blocked origin")
    q=deque([root]); d={root:0}
    while q:
        x,y=q.popleft()
        for k in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
            if k in dry and k not in d:
                d[k]=d[x,y]+1;q.append(k)
    return d

def verify(p):
    need((p["map"],p["dims"],p["draft_only"])==(5022,[78,110],True),"wrong map or dimensions")
    ports=p["ports"]
    need(set(ports)==set(PORTS),"extra portal")
    for k in ports:
        need(tuple(ports[k][f] for f in ("target","native","peer_source","draft"))==PORTS[k],"source contract drift")
    need(ports["R05"]["peer_approved_v3"]==[[0,37],[1,37]] and
         ports["R07_LESTE"]["peer_approved_v3"]==[[36,20],[35,20]],"peer candidate drift")
    dry={tuple(q) for q in p["dry"]}
    need(len(p["dry"])==len(dry) and all(0<=x<78 and 0<=y<110 for x,y in dry),"dry inventory drift")
    need({(x,y) for x,y in dry if x in (0,77) or y in (0,109)}=={(0,58),(77,58)},"unexpected boundary")
    t={tuple(row["draft"][0]) for row in ports.values()}
    l={k:tuple(row["draft"][1]) for k,row in ports.items()}
    component=steps(l["R05"],dry)
    need(t<=component.keys() and len(component)==843 and (38,85) in component,"path network differs")
    need(not ({(33,54),(39,106),(38,1),(13,28),(63,33),(64,41),(22,46),(51,46)}&dry),"blocked landmark opened")
    for (a,b),d in STEPS.items():
        need(steps(l[a],dry-t).get(l[b])==steps(l[b],dry-t).get(l[a])==d,"path drift")
    cut=steps(l["R05"],dry-t-BRIDGE)
    need(l["R07_LESTE"] in cut and l["SHABBONEAU"] not in cut,"bridge cut does not isolate only the castle")

def source(root):
    need(subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN,"wrong pinned source")
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as b
    import kalos_camphrier as west
    need(all(Path(m.__file__).resolve().is_relative_to(root) for m in (b,west)),"untrusted module")
    reg=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    byid={m["id"]:m for m in reg["maps"]}
    need(reg["source"]==PIN and byid[5022]["symbol"]=="CAMPHRIER" and
         byid[5022]["geometry_sha256"]==GEOM,"candidate ownership drifts")
    layout=b.opening_layouts(camphrier=True); view=layout["CAMPHRIER"]
    raw=view["local_tile_slots"]
    need(len(raw)==22 and all(len(i)==33 for i in raw),"incremental source dimensions drift")
    need(set(PORTS)==set(view["links"]),"unexpected town links in source")
    def shape(row):
        return [row["trigger"],row["standing"]]
    for name,(dest,here,peer,_) in PORTS.items():
        need(byid[dest]["symbol"]==name and shape(view["links"][name])==here and
             shape(layout[name]["links"]["CAMPHRIER"])==peer,"source route pair drift")
    need(west.NPCS["CAMPHRIER"]==((401,(15,12),"KALOS_CASTLE_GUIDE","find_castle"),),"guide role drift")
    need(west.GATES.get(("LUMIOSE_SUL","R05"))==("r05","sycamore_partner") and
         west.GATES.get(("R07_LESTE","R06"))==("r06","shabboneau_briefed"),"region guard drift")

if __name__=="__main__":
    raw=Path(__file__).with_name("camphrier-v1-geometry.json").read_bytes()
    need(sha256(raw).hexdigest()==CELLS,"wrong approved collision snapshot")
    verify(json.loads(raw))
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True))
        print("KALOS_CAMPHRIER_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
            map=5022,preview_sha256=APPROVED,paired_triggers=3,connected_cells=843,
            distances_both_directions=[75,59,58],bridge_required=True,guide=401,city_exits_added=0,
            raster_in_ci=False,native=False,published=False),sort_keys=True))
