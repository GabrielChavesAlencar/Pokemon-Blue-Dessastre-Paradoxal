"""Detached Shalour V1 check, no donor raster or native activation."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
PIN="20205a1ef79766b783b72add9989741ad46c3888"
GEOM="35e55edd88830ff12d0070c798a9d0a4d8815234d8e99c08c65fe8374489b8aa"
SHOW="ab77abf034cbedeec7cc60a39d9b7f125a2efbed563744aa8ab0b2c51dc69aa5"
COL="d51307d2ed06e9d7dad597f455a028850aa74c46d1402c226eb0794dab4865a5"
PORTS={"REFLEXOS_SAIDA":(5138,[[0,18],[1,18]],[[24,6],[23,6]],0),
       "CENTRO_SHALOUR":(5034,[[26,6],[26,7]],[[7,10],[7,9]],35),
       "GINASIO_SHALOUR":(5058,[[13,8],[13,9]],[[14,23],[14,22]],83),
       "SHALOUR_CALCADA_TORRE":(5141,[[22,0],[22,1]],[[12,20],[12,19]],67),
       "R12_OESTE":(5120,[[36,13],[35,13]],[[0,13],[1,13]],75)}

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
    need((a["private_only"],a["map"],a["dimensions"])==(True,5140,[99,60]),"wrong approved draft")
    p=a["ports"];need(set(p)==set(PORTS),"unexpected draft role")
    dry={tuple(q) for q in a["floor"]};s=(55,58);d=walk(s,dry)
    need(d.keys()==dry and len(dry)==len(a["floor"])==763 and
         all(0<=x<99 and 0<=y<60 for x,y in dry),"walkable component changed")
    need(not ({(45,0),(98,41),(13,16),(3,1),(98,3)}&dry),"unapproved gate opened")
    for k,(mid,here,peer,n) in PORTS.items():
        need((p[k]["target"],p[k]["native"],p[k]["reverse"])==(mid,here,peer),"source portal contract drift")
        dst=tuple(p[k]["draft"][1])
        need(d.get(dst)==walk(dst,dry).get(s)==n,"path changed")
    for k,y,left,right,start in (("SHALOUR_CALCADA_TORRE",23,37,53,s),
                                 ("GINASIO_SHALOUR",24,28,39,s),
                                 ("REFLEXOS_SAIDA",50,49,60,(55,39))):
        cut={(x,y) for x in range(left,right+1)}
        need(tuple(p[k]["draft"][1]) not in walk(start,dry-cut),"throat bypass")

def source(path):
    need(subprocess.check_output(["git","-C",str(path),"rev-parse","HEAD"],text=True).strip()==PIN,"wrong source")
    sys.path[:0]=[str(path/"qa/kalos_fossil_windows"),str(path/"scripts/regions"),str(path)]
    import kalos_opening_bundle as b
    import kalos_shalour_gym as g
    import kalos_route12_surf as r
    need(all(Path(m.__file__).resolve().is_relative_to(path) for m in (b,g,r)),"wrong module")
    cat=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes());rows={m["id"]:m for m in cat["maps"]}
    need(cat["source"]==PIN and rows[5140]["symbol"]=="SHALOUR" and rows[5140]["geometry_sha256"]==GEOM,"catalog drift")
    base=b.opening_layouts(reflection_mode=True)
    gym=b.opening_layouts(shalour_gym_mode=True)
    tower=b.opening_layouts(shalour_tower_mode=True)
    full=b.opening_layouts(route12_surf_mode=True)
    profiles=[(base,{"REFLEXOS_SAIDA","CENTRO_SHALOUR"}),(gym,{"GINASIO_SHALOUR"}),
              (tower,{"SHALOUR_CALCADA_TORRE"}),(full,{"R12_OESTE"})]
    keys=set()
    for layout,added in profiles:
        keys|=added
        view=layout["SHALOUR"]
        need(len(view["local_tile_slots"])==25 and all(len(y)==37 for y in view["local_tile_slots"]) and
             set(view["links"])==keys,"source profile gate inventory")
        for key in keys:
            mid,our,theirs,_=PORTS[key];o=view["links"][key];p=layout[key]["links"]["SHALOUR"]
            need(rows[mid]["symbol"]==key and [o["trigger"],o["standing"]]==our and
                 [p["trigger"],p["standing"]]==theirs,"pinned profile coordinates shifted")
    need(g.GATES.get(("SHALOUR","GINASIO_SHALOUR"))==("gym","actual Tower rival victory") and
         r.GATE==("SHALOUR","R12_OESTE"),"gym or surf guard drift")

if __name__=="__main__":
    data=Path(__file__).with_name("shalour-v1-geometry.json").read_bytes()
    need(sha256(data).hexdigest()==COL,"wrong approved draft snapshot")
    verify(json.loads(data))
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True))
        print("KALOS_SHALOUR_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
            map=5140,preview_sha256=SHOW,reachable=763,dry_both_ways=[35,83,67,75],gym_target=5058,
            four_source_profiles=True,raster_in_ci=False,altered_events=0,native=False,published=False),sort_keys=True))
