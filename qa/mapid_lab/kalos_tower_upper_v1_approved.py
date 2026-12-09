"""Detached approved Tower of Mastery upper gallery geometry and source gates."""
from collections import deque
from hashlib import sha256
from pathlib import Path
import json, subprocess, sys

PIN="20205a1ef79766b783b72add9989741ad46c3888"
FIX="0a51fa28ad7d6dd12d6f4bacf8943f70c8b76503edcf34405e86c623c92ad300"
SHOW="a31199ab553bc5e0b08027eef1f13a8b3734415c830e525b67782c8638219397"
ROUTES={"B":("TORRE_MESTRA_TERREO",5152),"T":("TORRE_MESTRA_TERRACO",5151)}

def need(ok,msg):
    if not ok:
        raise ValueError(msg)

def adj(p):
    x,y=p
    return ((x+1,y),(x-1,y),(x,y+1),(x,y-1))

def walk(cells,start):
    need(start in cells,"Blocked start")
    q=deque([start]); d={start:0}
    while q:
        p=q.popleft()
        for n in adj(p):
            if n in cells and n not in d:
                d[n]=d[p]+1
                q.append(n)
    return d

def layout(raw,g,mode,size,expected):
    f=set(map(tuple,raw)); w,h=size
    need(len(f)==len(raw)==expected[0] and all(0<=x<w and 0<=y<h for x,y in f),"Floor drift")
    a={k:list(map(tuple,g["port_identity"][k][mode])) for k in ROUTES}
    contact=tuple(g["actor"][mode]); removed={pair[0] for pair in a.values()}|{contact}
    need(len(removed)==3 and removed<=f and all(s in adj(t) for t,s in a.values()),"Anchor drift")
    dry=f-removed; b,t=[a[k][1] for k in ROUTES]
    d,e=walk(dry,b),walk(dry,t)
    need(len(d)==len(e)==len(dry)==expected[1] and d[t]==e[b]==expected[2],"Route drift")
    need([min(fwd[q] for q in adj(contact) if q in fwd) for fwd in (d,e)]==expected[3],"Guide access drift")
    if mode=="draft":
        need(t not in walk({(x,y) for x,y in dry if y not in (14,15)},b) and
             not f&{(x,y) for x in range(14,21) for y in range(15,19)},"Center shortcut")
    return f

def geometry():
    raw=Path(__file__).with_name("tower-upper-v1-geometry.json").read_bytes()
    need(sha256(raw).hexdigest()==FIX,"Wrong approved fixture")
    g=json.loads(raw);p=g["port_identity"]
    need(g["map"]==5150 and g["native_size"]==[25,20] and g["draft_size"]==[35,28]
         and g["extent_ratio_same_as_native"] and set(p)==ROUTES.keys()
         and [(p[k]["peer"],p[k]["event"]) for k in ROUTES]==[(5152,2),(5151,1)]
         and p["B"]["peer_approved_art"]==[[33,8],[33,9]] and p["T"]["peer_approved_art"]==[[25,33],[25,31]]
         and [p[k]["draft"] for k in ROUTES]==[[[8,27],[8,26]],[[11,1],[11,2]]] and
         g["actor"]["event"]==1801 and g["stairs_guard_only_ground_to_gallery_edge"]
         and g["tm_requires_original_guard"] and not g["native_game_touched"],"Wrong approved scope")
    f=layout(g["native_walkable"],g,"native",[25,20],[176,173,36,[24,10]])
    layout(g["draft_walkable"],g,"draft",[35,28],[330,327,59,[44,13]])
    return f,g

def source(root,f,g):
    need(subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN,"Wrong source")
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as b
    import kalos_tower_mega as a
    import kalos_opening_terrain as t
    need(all(Path(q.__file__).resolve().is_relative_to(root) for q in (b,a,t)),"Wrong modules")
    c=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    rows={m["id"]:m for m in c["maps"]}; key="TORRE_MESTRA_SUPERIOR"
    need(c["source"]==PIN and rows[5150]==g["pinned_source"]["registryEntry"] and rows[5150]["symbol"]==key,
         "Wrong source registry")
    view=b.opening_layouts(tower_mega_mode=True);m=view[key];z=m["local_tile_slots"]
    need(len(z)==20 and all(len(row)==25 for row in z) and set(m["links"])=={r[0] for r in ROUTES.values()}
         and {(x,y) for y,row in enumerate(z) for x,v in enumerate(row) if v==t.INDOOR["floor"]}==f,"Source floor drift")
    for k,(name,id_) in ROUTES.items():
        e=m["links"][name];back=view[name]["links"][key];p=g["port_identity"][k]
        need(rows[id_]["symbol"]==name and [e["trigger"],e["standing"]]==p["native"] and
             [back["trigger"],back["standing"]]==p["peer_native"],"Native seam drift")
    need(a.EVENTS[key]==((1801,(13,8),"KALOS_MEGA_UPPER_GUIDE","low_sweep"),),"Guia drift")
    rb=(Path(a.__file__).parent/a.RUNTIME).read_text(encoding="utf-8")
    need(all(s in rb for s in ('BlueKalosShalourTower.gym_open?', 'local["shalour_korrina_won"] == true',
         'include?("RUMBLE")', 'def self.low_sweep','tm.move == :LOWSWEEP',':TM47')),"Stair or reward drift")

if __name__=="__main__":
    f,g=geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True),f,g)
        print("KALOS_TOWER_UPPER_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
          map=5150,preview_sha256=SHOW,draft_dims=[35,28],draft_walk=[330,327],draft_step=59,
          native_dims=[25,20],native_walk=[176,173],native_step=36,peers=[5152,5151],
          shortcut=False,guide=1801,new_warps=0,events_changed=0,native=False,integrated=False)))
