"""Detached Map5137 QA: approved private proposal versus pinned mechanics."""
from collections import deque
from hashlib import sha256
from pathlib import Path
import json, subprocess, sys

PIN="20205a1ef79766b783b72add9989741ad46c3888"
FIX="e65cfc81cbd5d8eaaeba2b4e93619f93795765b44bea4865003ce25a7f45da83"
SHOW="e833394bfb878a923c454c963c7fc3567e43a4e03bee287cc56de1dbb377e590"
PEERS={"R11":(5118,[3,22],[3,21],[30,9],[29,9]),"REFLEXOS_B1":(5135,[24,2],[24,3],[4,22],[4,21])}

def need(ok,msg):
    if not ok:
        raise ValueError(msg)

def around(x,y):
    return ((x+1,y),(x-1,y),(x,y+1),(x,y-1))

def walk(floor,start):
    need(start in floor,"Wrong approach")
    q=deque([start]); d={start:0}
    while q:
        v=q.popleft()
        for p in around(*v):
            if p in floor and p not in d:
                d[p]=d[v]+1
                q.append(p)
    return d

def check(a,dimensions,threshold,starts,actors,total,dry_total,steps):
    f=set(map(tuple,a))
    need(len(f)==len(a)==total and all(0<=x<dimensions[0] and 0<=y<dimensions[1] for x,y in f),"Floor drift")
    avoid=set(map(tuple,threshold+actors))
    need(len(avoid)==7 and avoid<=f,"Anchors drift")
    dry=f-avoid
    d=[walk(dry,tuple(s)) for s in starts]
    need(len(dry)==len(d[0])==len(d[1])==dry_total and
         d[0][tuple(starts[1])]==d[1][tuple(starts[0])]==steps,"Two-way route drift")
    return f, d

def geometry():
    raw=Path(__file__).with_name("reflection-gallery-v1-geometry.json").read_bytes()
    need(sha256(raw).hexdigest()==FIX,"Wrong approved fixture")
    g=json.loads(raw);p=g["proof"];n=p["source_native"]
    need(p["map"]==5137 and p["new_canvas_tiles"]==[49,66] and p["projected_only"] and
         p["no_new_transfer_or_mirror_mechanic_and_native_data_unchanged"],"Wrong proposal scope")
    vs=p["visual_ports"]; need(set(vs)=={"R","B"},"Unapproved transfer")
    np=n["native_ports"]
    need(vs["R"][2]==np["Rota 11"] and vs["B"][2]==np["Escada B1"] and
         [vs[k][1] for k in ("R","B")]==[1,2] and
         [vs[k][3:] for k in ("R","B")]==[[[5,39],[5,38]],[[46,55],[45,55]]],"Projected anchors drift")
    actors=list(p["actors"].values())
    need([a["id"] for a in actors]==list(range(1401,1406)) and
         all(a["native"]==n["actors"][str(a["id"])][1] for a in actors),"Actor drift")
    fp, ds=check(g["proposed_floor"],[49,66],[vs[k][3] for k in ("R","B")],
                 [vs[k][4] for k in ("R","B")],[a["proposal"] for a in actors],761,754,81)
    for a, expected in zip(actors,([20,67],[48,31],[71,16],[49,78],[68,31])):
        distances=[min(d[q] for q in around(*a["proposal"]) if q in d) for d in ds]
        need(distances==a["min_steps_each_way"]==expected,"Projected actor path drift")
    fn, _=check(g["native_floor"],[31,23],[np[k]["trigger"] for k in ("Rota 11","Escada B1")],
                [np[k]["standing"] for k in ("Rota 11","Escada B1")],[a["native"] for a in actors],308,301,39)
    w,h=[max(q[i] for q in fp)-min(q[i] for q in fp)+1 for i in (0,1)]
    l,t,r,b=p["ref_floor_envelope_px"]
    need([w,h]==p["new_floor_envelope_tiles"]==[45,62] and [r-l,b-t]==[180,246]
         and abs((w/h)/((r-l)/(b-t))-1)<0.01 and len(p["scenic_faces"])==9,"Approved visual envelope drift")
    return fn, p

def source(root,fn,p):
    need(subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN,"Wrong source")
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as b
    import kalos_reflection as c
    import kalos_opening_terrain as t
    need(all(Path(q.__file__).resolve().is_relative_to(root) for q in (b,c,t)),"Wrong source module")
    cat=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    rows={m["id"]:m for m in cat["maps"]}
    key="REFLEXOS_ENTRADA"
    need(cat["source"]==PIN and rows[5137]["symbol"]==key and
         rows[5137]["geometry_sha256"]==p["source_native"]["registry_geometry"],"Wrong catalog")
    view=b.opening_layouts(reflection_mode=True);m=view[key];tab=m["local_tile_slots"]
    need(len(tab)==23 and all(len(row)==31 for row in tab) and
         {(x,y) for y,row in enumerate(tab) for x,v in enumerate(row) if v==t.INDOOR["floor"]}==fn and
         set(m["links"])==PEERS.keys(),"Pinned native floor/seams drift")
    for sym,(id_,at,stand,back,backstand) in PEERS.items():
        e=m["links"][sym]; z=view[sym]["links"][key]
        need(rows[id_]["symbol"]==sym and [e["trigger"],e["standing"],z["trigger"],z["standing"]]==
             [at,stand,back,backstand],"Pinned peer drift")
    need([(event, list(xy), call) for event,xy,_,call in c.NPCS[key]]==
         [(a["id"],a["native"],call) for a,call in zip(p["actors"].values(),
          ["battle(:lane)","battle(:hedvig)","battle(:monique)","reward(:nest_ball)","reward(:moon_stone)"])],
         "Pinned role drift")
    runtime=(Path(c.__file__).parent/c.RUNTIME).read_text(encoding="utf-8")
    need(all(s in runtime for s in ('r11_frank_sly_won','local[R11_DUO_WON] == true || cave_reached_before?(local)',
             'nest_ball: [:NESTBALL', 'moon_stone: [:MOONSTONE','pbReceiveItem(item_id)')),"Pinned guard or reward drift")

if __name__=="__main__":
    floor,p=geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True),floor,p)
        print("KALOS_REFLECTION_GALLERY_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(map=5137,preview_sha256=SHOW,
          proposed_dims=[49,66],proposed_walk=[761,754],proposed_step=81,native_dims=[31,23],native_walk=[308,301],
          native_step=39, peers=[5118,5135], new_warps=0, events_changed=0, native=False, integrated=False)))
