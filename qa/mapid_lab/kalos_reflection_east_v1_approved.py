"""Detached approved Reflection Cave east gallery checks; no runtime writes."""
from collections import deque
from hashlib import sha256
from pathlib import Path
import json, subprocess, sys

PIN="20205a1ef79766b783b72add9989741ad46c3888"
FIX="2f77195e570e2325023014645b700b210288553fbb15c9d18cc2c7bcaed93ba8"
SHOW="8aacbfb5a8e580e5d9a4738e7e6ceff863fb2f6f2a6564507152b297e2aa613e"
NAMES={"B":"REFLEXOS_B1","S":"SHALOUR"}
PEERS={"B":5135,"S":5140}

def need(ok,msg):
    if not ok:
        raise ValueError(msg)

def adj(p):
    x,y=p
    return ((x+1,y),(x-1,y),(x,y+1),(x,y-1))

def walk(floor,start):
    need(start in floor,"Wrong approach")
    q=deque([start]); d={start:0}
    while q:
        u=q.popleft()
        for p in adj(u):
            if p in floor and p not in d:
                d[p]=d[u]+1
                q.append(p)
    return d

def layout(raw,p,key,signkey,expected,size):
    f=set(map(tuple,raw))
    need(len(f)==len(raw)==expected[0] and all(0<=x<size[0] and 0<=y<size[1] for x,y in f),"Floor drift")
    a=[list(map(tuple,p["peer_anchors"][k][key])) for k in NAMES]
    sign=tuple(p["sign"][signkey]); occupied={x[0] for x in a}|{sign}
    need(occupied<=f and len(occupied)==3 and all(s in adj(t) for t,s in a),"Wrong anchor")
    dry=f-occupied; d=[walk(dry,s) for _,s in a]
    need(len(dry)==len(d[0])==len(d[1])==expected[1] and
         d[0][a[1][1]]==d[1][a[0][1]]==expected[2],"Path drift")
    need([min(v[q] for q in adj(sign) if q in v) for v in d]==expected[3],"Sign access drift")
    return f

def geometry():
    raw=Path(__file__).with_name("reflection-east-v1-geometry.json").read_bytes()
    need(sha256(raw).hexdigest()==FIX,"Wrong approved fixture")
    g=json.loads(raw); p=g["proof"]; q=p["peer_anchors"]
    need(p["id"]==5138 and p["native_size"]==[25,17] and p["projected_size"]==[40,25] and set(q)==NAMES.keys()
         and {k:v["peer"] for k,v in q.items()}==PEERS and q["B"]["peer_approved_preview"]==[[9,3],[10,3]]
         and [q[k]["art"] for k in NAMES]==[[[33,9],[32,9]],[[17,2],[17,3]]]
         and p["sign"]["event"]==1401 and p["source_or_neighbors_not_changed"] and
         p["sketched_native_gate_only"] and p["no_new_port"],"Wrong approved scope")
    l,t,r,b=p["measured_reference_tile_envelope_px"]
    need([r-l,b-t]==[60,35] and p["projected_floor_fit"]==[36,21] and 36*35==21*60,"Visual envelope drift")
    f=layout(g["native"],p,"native","native",[147,144,29,[21,6]],[25,17])
    layout(g["proposed"],p,"art","proposal",[424,421,21,[13,14]],[40,25])
    return f,p

def source(root,f,p):
    need(subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN,"Wrong source")
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as b
    import kalos_reflection as c
    import kalos_opening_terrain as t
    need(all(Path(x.__file__).resolve().is_relative_to(root) for x in (b,c,t)),"Wrong module")
    cat=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    rows={x["id"]:x for x in cat["maps"]}; key="REFLEXOS_SAIDA"
    need(cat["source"]==PIN and rows[5138]["symbol"]==key and
         rows[5138]["geometry_sha256"]==p["geometry_src"],"Wrong registry")
    view=b.opening_layouts(reflection_mode=True);m=view[key];tab=m["local_tile_slots"]
    need(len(tab)==17 and all(len(row)==25 for row in tab) and set(m["links"])==set(NAMES.values()) and
         {(x,y) for y,row in enumerate(tab) for x,v in enumerate(row) if v==t.INDOOR["floor"]}==f,
         "Pinned floor/transfer drift")
    for k,n in NAMES.items():
        e=m["links"][n]; back=view[n]["links"][key]; orig=p["peer_anchors"][k]
        need(rows[PEERS[k]]["symbol"]==n and [e["trigger"],e["standing"]]==orig["native"] and
             [back["trigger"],back["standing"]]==orig["peer_native"],"Pinned peer drift")
    need([(eid,list(xy)) for eid,xy,_,_ in c.NPCS[key]]==[(1401,p["sign"]["native"])],"Pinned sign drift")

if __name__=="__main__":
    f,p=geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True),f,p)
        print("KALOS_REFLECTION_EAST_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
          map=5138,preview_sha256=SHOW,draft_dims=[40,25],draft_walk=[424,421],draft_steps=21,
          native_dims=[25,17],native_walk=[147,144],native_steps=29,peers=[5135,5140],
          sign=1401,new_warps=0,events_changed=0,native=False,integrated=False)))
