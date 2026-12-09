"""Pure QA for approved Ambrette Aquarium; no game or event writes."""
from collections import deque
from hashlib import sha256
from pathlib import Path
import json, subprocess, sys

PIN = "20205a1ef79766b783b72add9989741ad46c3888"
SHOW = "b38b87d562d43bef4d1fed3b5c16a25185afc837c6dd5528d88493366b36da1d"
FIX = "84cf45ea8d0d98e599c99ef6fb4429eccc27bf6f6e8150e837ecd85153ce1149"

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
    raw=Path(__file__).with_name("ambrette-aquarium-v1-geometry.json").read_bytes()
    need(sha256(raw).hexdigest()==FIX,"Wrong fixture")
    g=json.loads(raw);z=g["geometry"];p=z["proof"]
    need(g["sha"]==SHOW and p["map"]==5016 and p["size"]==[21,15],"Wrong preview")
    floor={tuple(q) for q in z["floors"]};tr,st=(10,14),(10,13);other,rs=(10,0),(10,1);npc=(8,11)
    need(len(floor)==191 and {q for q in floor if q[0] in (0,20) or q[1] in (0,14)}=={tr,other},"Extra door")
    dry=floor-{tr,other,npc}
    a,b=dist(dry,st),dist(dry,rs)
    need(len(a)==len(b)==188 and a[rs]==b[st]==12,"Changed dry path")
    for st,d,near,n in ((st,a,(8,12),3),(rs,b,(8,10),11)):
        need(d[near]==dist(dry,near)[st]==n,"Lost fisherman approach")
    for x,y,u,v in p["art"].values():
        need(not any((i,j) in dry for i in range(x,u+1) for j in range(y,v+1)),"Decor obstructs live path")
    return g

def source(root,g):
    need(subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN,"Wrong source")
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as b
    import kalos_ambrette as a
    import kalos_opening_terrain as t
    need(all(Path(x.__file__).resolve().is_relative_to(root) for x in (b,a,t)),"Wrong source modules")
    c=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    owners={x["id"]:x["symbol"] for x in c["maps"]};key,city,coast="AQUARIO_AMBRETTE","AMBRETTE","R08_BAIXA"
    need(c["source"]==PIN and [owners[k] for k in (5016,5011,5115)]==[key,city,coast],"Wrong owners")
    view=b.opening_layouts(ambrette=True);m=view[key];tab=m["local_tile_slots"]
    floors={(x,y) for y,row in enumerate(tab) for x,v in enumerate(row) if v==t.INDOOR["floor"]}
    need(len(tab)==15 and all(len(row)==21 for row in tab) and
         floors=={tuple(q) for q in g["geometry"]["floors"]},"Wrong source geometry")
    need(set(m["links"])=={city,coast},"Extra source transfer")
    for k,dst in ((city,"Ambrette"),(coast,"Praia da Rota 8")):
        g0=g["geometry"]["proof"]["stands"][dst]
        d=m["links"][k];p=view[k]["links"][key]
        need([d["trigger"],d["standing"],p["trigger"],p["standing"]]==
             [g0[x] for x in ("threshold","standing","peer_threshold","peer_standing")],"Changed outside seam")
    need(a.NPCS[key]==((701,(8,11),"KALOS_AMBRETTE_FISHERMAN","old_rod"),) and
         g["rod"] in (root/"scripts/regions"/a.RUNTIME).read_text(),"Changed fisherman or Rod rules")

if __name__=="__main__":
    g=geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True),g)
        print("KALOS_AMBRETTE_AQUARIUM_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
           map=5016,sha256=SHOW,dims=[21,15],dry=[191,188],steps=12,fisherman=[3,11],
           peers=[5011,5115],new_warps=0,events_changed=0,native=False)))
