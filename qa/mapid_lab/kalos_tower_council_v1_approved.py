"""Detached approved Tower of Mastery ground room geometry and source gates."""
from collections import deque
from hashlib import sha256
from pathlib import Path
import json, subprocess, sys

PIN="20205a1ef79766b783b72add9989741ad46c3888"
FIX="f37e31de7ed83b2913d5b63e9ad3724c9ea249ee389f96744c99625018201e3d"
SHOW="ae46a191f2304a1225172988a1ce813a6adb6b3d521dc5231a72234da3ebbb8c"
ROUTES={"S":("SHALOUR_CALCADA_TORRE",5141),"A":("TORRE_MESTRA_SUPERIOR",5150)}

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

def layout(raw,p,what,index,shape,counts,actors):
    f=set(map(tuple,raw))
    need(len(f)==len(raw)==counts[0] and all(0<=x<shape[0] and 0<=y<shape[1] for x,y in f),"Floor drift")
    ports={k:list(map(tuple,v[what])) for k,v in p["ports"].items()}
    act={k:tuple(v[index]) for k,v in p["actors"].items()}
    blocked={z[0] for z in ports.values()}|set(act.values())
    need(blocked<=f and len(blocked)==6 and all(s in adj(t) for t,s in ports.values()),"Anchor drift")
    dry=f-blocked; d={k:walk(dry,s) for k,(_,s) in ports.items()}
    need(len(dry)==len(d["S"])==len(d["A"])==counts[1]
         and d["S"][ports["A"][1]]==d["A"][ports["S"][1]]==counts[2],"Passage drift")
    for k,c in zip(act,actors):
        probes=[min(dist[q] for q in adj(act[k]) if q in dist) for dist in d.values()]
        need(probes==c and list(p["checks"][what]["actor_access"][k].values())==c,"Contact drift")
    return f

def geometry():
    raw=Path(__file__).with_name("tower-council-v1-geometry.json").read_bytes()
    need(sha256(raw).hexdigest()==FIX,"Wrong approved fixture")
    g=json.loads(raw);p=g["proof"];o=p["ports"]
    need(p["id"]==5152 and not p["ref_orthographic_plan"] and p["projected_size"]==[39,42]
         and p["native_size"]==[29,24] and set(o)==ROUTES.keys() and
         [o[k]["peer"] for k in ROUTES]==[5141,5150] and
         [o[k]["draft"] for k in ROUTES]==[[[19,41],[19,40]],[[33,8],[33,9]]] and
         o["S"]["peer_approved_visual"]==[[40,16],[40,17]] and
         p["stairs_requires_native_rival_win_and_Korrina_plus_local_RUMBLE"]
         and p["profile_tower_mega_required_for_e2"] and p["no_extra_entrance_or_mega_trial_or_new_actors"],
         "Unapproved scope")
    f=layout(g["native"],p,"native",2,[29,24],[232,226,27],[[13,12],[12,19],[15,10],[24,1]])
    f2=layout(g["proposal"],p,"draft",3,[39,42],[742,736,45],[[17,26],[18,35],[20,23],[38,5]])
    need((19,14) not in f2 and p["base_statue_scenic"],"Pedestal drift")
    return f,p

def source(root,f,p):
    need(subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN,"Wrong source")
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as b
    import kalos_shalour_tower as s
    import kalos_tower_mega as a
    import kalos_opening_terrain as t
    need(all(Path(m.__file__).resolve().is_relative_to(root) for m in (b,s,a,t)),"Wrong source module")
    cat=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    rows={v["id"]:v for v in cat["maps"]};key="TORRE_MESTRA_TERREO"
    need(cat["source"]==PIN and rows[5152]["symbol"]==key and rows[5152]["geometry_sha256"]==p["source_sha"],
         "Registry drift")
    base=b.opening_layouts(shalour_tower_mode=True)
    view=b.opening_layouts(tower_mega_mode=True);m=view[key];z=m["local_tile_slots"]
    need(set(base[key]["links"])=={ROUTES["S"][0]} and set(m["links"])=={v[0] for v in ROUTES.values()} and
         len(z)==24 and all(len(row)==29 for row in z) and
         {(x,y) for y,row in enumerate(z) for x,v in enumerate(row) if v==t.INDOOR["floor"]}==f,
         "Wrong mode or source floor")
    for k,(name,id_) in ROUTES.items():
        e=m["links"][name]; back=view[name]["links"][key]; orig=p["ports"][k]
        need(rows[id_]["symbol"]==name and [e["trigger"],e["standing"]]==orig["native"] and
             [back["trigger"],back["standing"]]==orig["peer_native"],"Native peer drift")
    need([(n,list(xy),call) for n,xy,_,call in s.EVENTS[key]]==
         [(v[0],v[2],call) for v,call in zip(p["actors"].values(),["guru","rival","korrina","upper_sign"])],"Actor drift")
    rb=(Path(a.__file__).parent/a.RUNTIME).read_text(encoding="utf-8")
    need(all(q in rb for q in ('def self.stairs_open?', 'local["shalour_korrina_won"] == true',
         'BlueKalosShalourTower.gym_open?', 'include?("RUMBLE")')) and
         "BlueKalosTowerMega.stairs_open?" in Path(a.__file__).read_text(encoding="utf-8"),"Upper guard drift")

if __name__=="__main__":
    f,p=geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True),f,p)
        print("KALOS_TOWER_COUNCIL_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
            map=5152,preview_sha256=SHOW,draft_dims=[39,42],draft_walk=[742,736],draft_step=45,
            native_dims=[29,24],native_walk=[232,226],native_step=27,peers=[5141,5150],
            conditional_stair=True,new_warps=0,events_changed=0,native=False,integrated=False)))
