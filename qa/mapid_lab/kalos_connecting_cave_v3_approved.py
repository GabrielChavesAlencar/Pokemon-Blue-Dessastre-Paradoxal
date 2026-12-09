"""Pure QA for approved Connecting Cave V3; no game or event writes."""
from collections import deque
from hashlib import sha256
from pathlib import Path
import json, subprocess, sys

PIN = "20205a1ef79766b783b72add9989741ad46c3888"
SHOW = "141c30e9c5f3971a1c11c4ad866c4e8ad74fed88d1a03edb87ad9fd0f4698b57"
FIX = "42b57547038e85db38d630473a1f12697f1560ec35e1f9d187b4859acd655f86"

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

def points(xs):
    return {tuple(p) for p in xs}

def geometry():
    raw=Path(__file__).with_name("connecting-cave-v3-geometry.json").read_bytes()
    need(sha256(raw).hexdigest()==FIX,"Unapproved geometry")
    g=json.loads(raw)
    need(g["map"]==5025 and g["sha"]==SHOW and g["dims"]==[29,19] and g["mouths"]==3,"Wrong preview")
    old,plan=points(g["old"]),points(g["plan"])
    need([len(old),len(plan),len(plan-old),len(old-plan)]==[171,120,17,68],"Changed floor proposal")
    need(len(points(g["changed_wall"]))==32 and not (points(g["spur"]+g["changed_wall"])&plan) and
         points(g["barrier"])=={(21,8),(22,8),(23,8)},"Decorative spur opened")
    tr1,st1,tr2,st2=(28,8),(27,8),(0,12),(1,12)
    need(points(g["ports"]["R07_OESTE"])=={tr1,st1} and points(g["ports"]["R08_ALTA"])=={tr2,st2},"Moved portals")
    boundary=lambda floor:{(x,y) for x,y in floor if x in (0,28) or y in (0,18)}
    need(boundary(old)==boundary(plan) and len(boundary(plan))==8,"Changed boundary")
    npc=tuple(g["actor"]);need(npc==(14,12),"Moved scientist")
    for length,floor in ((32,old),(30,plan)):
        dry=floor-{tr1,tr2,npc};f,b=dist(dry,st1),dist(dry,st2)
        need(len(f)==len(dry)==len(b) and f[st2]==b[st1]==length,"Changed dry crossing")
        adj={(13,12),(15,12),(14,11),(14,13)}&dry
        need([min(z[p] for p in adj) for z in (f,b)]==([16,16] if length==32 else [16,12]),"Changed scientist approach")
    return g

def source(root,g):
    need(subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN,"Wrong source")
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as b
    import kalos_connecting as c
    import kalos_route_seven as r
    import kalos_opening_terrain as t
    need(all(Path(m.__file__).resolve().is_relative_to(root) for m in (b,c,r,t)),"Wrong source module")
    index=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    owners={x["id"]:x["symbol"] for x in index["maps"]}
    need(index["source"]==PIN and [owners[k] for k in (5025,5113,5114)]==["CAVERNA_CONEXAO","R07_OESTE","R08_ALTA"],"Wrong IDs")
    view=b.opening_layouts(connecting=True);cave=view["CAVERNA_CONEXAO"];tab=cave["local_tile_slots"]
    need(len(tab)==19 and all(len(row)==29 for row in tab) and
         {(x,y) for y,row in enumerate(tab) for x,v in enumerate(row) if v==t.INDOOR["floor"]}==points(g["old"]) and cave["automatic_cave_palette"] is True and
         cave["kanto_map_role"]=="36","Wrong source floor or cave palette")
    need(set(cave["links"])==set(g["ports"]),"New actual opening")
    for k,(tr,st) in g["ports"].items():
        need((cave["links"][k]["trigger"],cave["links"][k]["standing"])==(tr,st),"Moved original contact")
    need(view["R07_OESTE"]["links"]["CAVERNA_CONEXAO"]=={"trigger":[0,13],"standing":[1,13],"event":3} and
         view["R08_ALTA"]["links"]["CAVERNA_CONEXAO"]=={"trigger":[24,9],"standing":[23,9]},"Changed route return")
    need(c.NPCS["CAVERNA_CONEXAO"]==((601,(14,12),"KALOS_CAVE_SCIENTIST","scientist"),),"Changed scientist")
    code=(root/"scripts/regions"/c.RUNTIME).read_text()+(root/"scripts/regions"/r.RUNTIME).read_text()
    need(all(k in code for k in g["gate"]),"Changed cave guard or heal/checkpoint")

if __name__=="__main__":
    g=geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True),g)
        print("KALOS_CONNECTING_CAVE_APPROVED_V3_GEOMETRY_QA_OK "+json.dumps(dict(
           map=5025,sha256=SHOW,old_floor=171,proposal_floor=120,dry_proposal=117,steps=[32,30],
           exits=2,visual_mouths=3,scientist=601,peers=[5113,5114],new_warps=0,events_changed=0,native=False)))
