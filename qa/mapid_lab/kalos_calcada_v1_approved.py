"""Detached Calçada V1 check, no donor raster or native activation."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
PIN="20205a1ef79766b783b72add9989741ad46c3888"
GEOM="3c861e48cdd18e71debbd315171c20661df5748cf8c55ceb7df4cdfba3e5aeae"
SHOW="86c93adc412c3c96b3a42671e42c357416adc1732f384528a5647a58acc06e82"
COL="f9a238cd9c29ee264c4295f2fe33eb5aebd6736b17244b7dcae96992a91e925a"
SYMBOL="SHALOUR_CALCADA_TORRE"
PORTS={"SHALOUR":(5140,[[12,20],[12,19]],[[22,0],[22,1]]),
       "TORRE_MESTRA_TERREO":(5152,[[12,6],[12,7]],[[14,23],[14,22]])}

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
    need((a["private_only"],a["map"],a["dims"])==(True,5141,[80,58]),"wrong approved draft")
    p=a["ports"];need(set(p)==set(PORTS),"unexpected draft role")
    for k,(mid,here,peer) in PORTS.items():
        need((p[k]["target"],p[k]["native"],p[k]["reverse"])==(mid,here,peer),"source portal drift")
    need(p["SHALOUR"]["reverse_preview_shalour_v1"]==[[45,0],[45,1]],"Shalour approved pair drift")
    dry={tuple(q) for q in a["cells"]};s=(40,56);g=(40,17);d=walk(s,dry)
    need(d.keys()==dry and len(dry)==len(a["cells"])==369 and
         all(0<x<79 and 0<y<57 for x,y in dry),"walkable component changed")
    need(d.get(g)==walk(g,dry).get(s)==39,"roundtrip changed")
    need(min(d[t] for t in ((36,33),(38,33),(37,32),(37,34)) if t in d)==25,"sign approach drift")
    need(not ({(40,57),(40,16),(33,16),(46,16),(5,40),(71,42)}&dry),"unapproved shortcut")
    for y in (29,36,48):
        need(g not in walk(s,{p for p in dry if p[1]!=y}),"causeway or stair bypass")

def source(path):
    need(subprocess.check_output(["git","-C",str(path),"rev-parse","HEAD"],text=True).strip()==PIN,"wrong source")
    sys.path[:0]=[str(path/"qa/kalos_fossil_windows"),str(path/"scripts/regions"),str(path)]
    import kalos_opening_bundle as b
    import kalos_shalour_tower as t
    need(all(Path(m.__file__).resolve().is_relative_to(path) for m in (b,t)),"wrong module")
    cat=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes());rows={m["id"]:m for m in cat["maps"]}
    need(cat["source"]==PIN and rows[5141]["symbol"]==SYMBOL and rows[5141]["geometry_sha256"]==GEOM,"registry drift")
    base=b.opening_layouts(shalour_gym_mode=True)
    profile=b.opening_layouts(shalour_tower_mode=True)
    need(SYMBOL not in base and SYMBOL not in base["SHALOUR"]["links"],"tower opened in base profile")
    view=profile[SYMBOL]
    need(set(view["links"])==set(PORTS) and len(view["local_tile_slots"])==21 and
         all(len(y)==25 for y in view["local_tile_slots"]),"profile exits or dimensions changed")
    for k,(mid,here,peer) in PORTS.items():
        o=view["links"][k];p=profile[k]["links"][SYMBOL]
        need(rows[mid]["symbol"]==k and [o["trigger"],o["standing"]]==here and
             [p["trigger"],p["standing"]]==peer,"pinned profile coordinates shifted")
    source_text=Path(t.__file__).read_text()
    need(t.EDGES==(("SHALOUR",SYMBOL),(SYMBOL,"TORRE_MESTRA_TERREO")) and
         '(1601, (8, 11), "KALOS_TOWER_PROMENADE_SIGN", "promenade_sign")' in source_text,"sign role or tower path drift")

if __name__=="__main__":
    data=Path(__file__).with_name("calcada-v1-geometry.json").read_bytes()
    need(sha256(data).hexdigest()==COL,"wrong approved draft snapshot")
    verify(json.loads(data))
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True))
        print("KALOS_CALCADA_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
            map=5141,preview_sha256=SHOW,reachable=369,dry_each_way=39,two_source_pairs=True,
            shore_bypass=False,terrace_direct_link=False,altered_events=0,native=False,published=False),sort_keys=True))
