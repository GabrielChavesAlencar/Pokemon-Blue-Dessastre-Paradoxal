"""Pure QA for approved Glittering Cave excavation; no game or event writes."""
from collections import deque
from hashlib import sha256
from pathlib import Path
import json, subprocess, sys

PIN = "20205a1ef79766b783b72add9989741ad46c3888"
SHOW = "4ae62255053b53c52ec21f43074284b4bbe921c85f35821ae530b0a526fc130c"
FIX = "20b5ec0ba3dec266c97e18776ea0fbe0b017c3fdc99f3d0d30e86054a6fac907"

def need(test, message):
    if not test:
        raise ValueError(message)

def dist(points, start):
    need(start in points, "Blocked dry approach")
    found, q = {start: 0}, deque([start])
    while q:
        x,y = q.popleft()
        for p in ((x+1,y),(x-1,y),(x,y-1),(x,y+1)):
            if p in points and p not in found:
                found[p] = found[x,y]+1
                q.append(p)
    return found

def geometry():
    raw=Path(__file__).with_name("glittering-depth-v1-geometry.json").read_bytes()
    need(sha256(raw).hexdigest()==FIX,"Wrong fixture")
    g=json.loads(raw);p=g["proof"]
    need(g["sha"]==SHOW and p["map"]==5035 and p["size_native"]==[29,21] and p["size_proposed"]==[55,47],"Wrong preview")
    x,y,u,v=p["reference_floor_bounds"]
    need((u-x,v-y)==(207,181) and abs((51/45)/(207/181)-1)<.01,"Changed reference proportions")
    tr,st=(tuple(q) for q in p["source_e1"]["proposal"])
    floor={tuple(q) for q in g["floor"]}
    need(len(floor)==761 and all(0<=x<55 and 0<=y<47 for x,y in floor) and
         {q for q in floor if q[0] in (0,54) or q[1] in (0,46)}=={tr},"Extra threshold")
    dry=floor-{tr}-{tuple(a["position_proposed"]) for a in p["actors"].values()}
    r=dist(dry,st)
    need(len(r)==len(dry)==757,"Disconnected floor")
    for k,event in p["actors"].items():
        x,y=event["position_proposed"];adj={(x-1,y),(x+1,y),(x,y-1),(x,y+1)}&dry;q=tuple(event["stand"])
        need(q in adj and r[q]==dist(dry,q)[st]==event["path_each_way"]=={"801":21,"802":136,"803":132}[k],"Broken approach")
    return g

def source(root,g):
    need(subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN,"Wrong source")
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as b
    import kalos_glittering as f
    need(all(Path(x.__file__).resolve().is_relative_to(root) for x in (b,f)),"Wrong source modules")
    c=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    owners={x["id"]:x["symbol"] for x in c["maps"]};lobby,depth="CINTILANTE_GALERIA","CINTILANTE_ESCAVACAO"
    need(c["source"]==PIN and [owners[k] for k in (5036,5035)]==[lobby,depth],"Wrong owners")
    z=b.opening_layouts(glittering=True);d=z[depth];tab=d["local_tile_slots"]
    need(len(tab)==21 and all(len(r)==29 for r in tab),"Changed source extent")
    need(set(d["links"])=={lobby} and f.GATE==(lobby,depth),"Extra source access or missing gate")
    for row,other in ((d["links"][lobby],g["proof"]["source_e1"]["native"]),
                      (z[lobby]["links"][depth],g["proof"]["source_e1"]["peer_e1"])):
        need([row["trigger"],row["standing"]]==other,"Changed actual access")
    q=g["proof"]["actors"]
    need({str(n):list(pos) for n,pos,*_ in f.NPCS[depth]}=={k:a["position_native"] for k,a in q.items()},"Moved native actor")
    need(all(k in Path(f.__file__).read_text() for k in g["actors"].splitlines()),"Changed actor callbacks")
    code=(root/"scripts/regions"/f.RUNTIME).read_text()
    need(all(k in code for k in g["guards"]),"Changed original fossil or progression checks")

if __name__=="__main__":
    g=geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True),g)
        print("KALOS_GLITTERING_DEPTH_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
           map=5035,sha256=SHOW,dims=[55,47],dry=[761,757],approaches=[21,136,132],peer=5036,
           new_warps=0,events_changed=0,native=False)))
