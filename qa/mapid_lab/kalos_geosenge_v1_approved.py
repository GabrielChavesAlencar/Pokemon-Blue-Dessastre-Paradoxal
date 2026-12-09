"""Detached Geosenge draft and pinned opening hops, no game or assets."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
PIN="20205a1ef79766b783b72add9989741ad46c3888"
GEOM="23f7a72db0447768868c90b1dbb061619d24e707c6ec58292aa02309b460ce9f"
SHOW="da9cec3d0bde7c70fb1b3179925121a8f686a1c4b108eb4664e6990310e0a811"
COL="a12a7ffcfdb7625479cebf369e9bb517cb7a34aabb7f00bdc8bce0dfb6256947"
PORTS={"CENTRO":("CENTRO_GEOSENGE",5027,[[15,8],[15,9]],[[7,10],[7,9]]),
       "R10":("R10",5117,[[15,22],[15,21]],[[17,0],[17,1]]),
       "R11":("R11",5118,[[32,12],[31,12]],[[0,14],[1,14]])}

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
    need((a["draft_only"],a["id"],a["dim"])==(True,5055,[82,108]),"wrong approved draft")
    p=a["bindings"];need(set(p)==set(PORTS),"unexpected draft role")
    for k,(_,mid,own,peer) in PORTS.items():
        need((p[k]["target"],p[k]["native"],p[k].get("peer",p[k].get("peer_source")))==(mid,own,peer),"port role drift")
    need(p["R10"]["peer_R10_approved_V1"]==[[21,0],[21,1]] and
         p["R11"]["peer_R11_approved_V1"]==[[0,25],[1,25]],"approved neighbor receipt drift")
    dry={tuple(q) for q in a["base_floor"]};d=walk((49,106),dry)
    need(d.keys()==dry and len(dry)==len(a["base_floor"])==809 and
         all(0<=x<82 and 0<=y<108 for x,y in dry),"walkable component changed")
    need({(x,y) for x,y in dry if x in (0,81) or y in (0,107)}=={(49,107)},"new exit")
    need([d.get(q) for q in ((40,100),(49,72),(80,78),(16,17))]==[15,34,59,122],"approach distances changed")
    need(not ({(45,61),(53,61),(49,57)}&dry),"menhir contact crosses sculpture")
    ring={(x,y) for x,y in dry if 38<=x<=59 and 48<=y<=74}
    for sign in (-1,1):
        need((56,61) in walk((42,61),{(x,y) for x,y in ring if sign*(y-61)>=0}),"one plaza arc disconnected")
    hq=a["late_closed"]
    need({k:v["target_if_late"] for k,v in hq.items()}=={"ENTRADA_HQ":5061,"SERVICO":5063},"later profile drift")
    need(all(tuple(v["visual_seal"]) not in dry and tuple(v["visual_approach"]) in dry for v in hq.values()),"HQ reopened")

def source(path):
    need(subprocess.check_output(["git","-C",str(path),"rev-parse","HEAD"],text=True).strip()==PIN,"wrong source")
    sys.path[:0]=[str(path/"qa/kalos_fossil_windows"),str(path/"scripts/regions"),str(path)]
    import kalos_opening_bundle as b
    import kalos_geosenge as g
    need(all(Path(m.__file__).resolve().is_relative_to(path) for m in (b,g)),"wrong module")
    cat=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes());rows={m["id"]:m for m in cat["maps"]}
    need(cat["source"]==PIN and rows[5055]["symbol"]=="GEOSENGE" and rows[5055]["geometry_sha256"]==GEOM,"catalog drift")
    profile=b.opening_layouts(geosenge=True)
    view=profile["GEOSENGE"]
    need(len(view["local_tile_slots"])==23 and all(len(y)==33 for y in view["local_tile_slots"]) and
         set(view["links"])=={x[0] for x in PORTS.values()},"baseline has extra gateway")
    def shape(port): return [port["trigger"],port["standing"]]
    for key,mid,our,peer in PORTS.values():
        need(rows[mid]["symbol"]==key and shape(view["links"][key])==our and
             shape(profile[key]["links"]["GEOSENGE"])==peer,"source pair drift")
    need(g.GATES.get(("R10","GEOSENGE"))==("geo","three Route 10 Flare wins") and
         g.GATES.get(("GEOSENGE","R11"))==("r11","geosenge_korrina_won"),"source gate direction or requirement drift")

if __name__=="__main__":
    data=Path(__file__).with_name("geosenge-v1-geometry.json").read_bytes()
    need(sha256(data).hexdigest()==COL,"wrong approved draft snapshot")
    verify(json.loads(data))
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True))
        print("KALOS_GEOSENGE_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
            map=5055,preview_sha256=SHOW,reachable=809,dry_from_south=[15,34,59,122],ring_arcs=2,
            r11_sealed=True,hq_seals=2,altered_events=0,native=False,published=False),sort_keys=True))
