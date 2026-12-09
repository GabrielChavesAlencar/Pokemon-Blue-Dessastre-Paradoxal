"""Detached approved Reflection Cave B1 geometry QA, no game writes."""
from collections import deque
from hashlib import sha256
from pathlib import Path
import json, subprocess, sys

PIN="20205a1ef79766b783b72add9989741ad46c3888"
FIX="ed54cc2343174b2200bd2ebf424dca13150a86c047ec6fd548ce00018d954598"
SHOW="c75c2c0ee8eaf6b687fa7f7ce53db3dff356a06268e9554dd06a02e48378ceee"
NAMES={"E":"REFLEXOS_ENTRADA","P":"REFLEXOS_B2","L":"REFLEXOS_SAIDA"}
PEERS={"E":5137,"P":5136,"L":5138}

def need(ok, msg):
    if not ok:
        raise ValueError(msg)

def adjacent(p):
    x,y=p
    return ((x+1,y),(x-1,y),(x,y+1),(x,y-1))

def bfs(cells,start):
    need(start in cells,"Blocked stair approach")
    d,q={start:0},deque([start])
    while q:
        p=q.popleft()
        for n in adjacent(p):
            if n in cells and n not in d:
                d[n]=d[p]+1
                q.append(n)
    return d

def walk(raw,p,col,actor_index,expected,dims,label):
    f=set(map(tuple,raw))
    need(len(f)==len(raw)==expected[0] and all(0<=x<dims[0] and 0<=y<dims[1] for x,y in f),
         "Wrong floor or boundaries")
    ports={k:list(map(tuple,v[col])) for k,v in p["logical_ports"].items()}
    actors={k:tuple(v[actor_index]) for k,v in p["actors"].items()}
    avoid={t[0] for t in ports.values()}|set(actors.values())
    need(len(avoid)==7 and avoid<=f,"Invalid anchor locations")
    d=f-avoid
    for k,(threshold,stand) in ports.items():
        need(stand in adjacent(threshold),"Detached stair")
        trace=bfs(d,stand)
        need(len(trace)==len(d)==expected[1],"Disconnected proposal")
        got={key:trace[pair[1]] for key,pair in ports.items()}
        got.update({key:min(trace[v] for v in adjacent(at) if v in trace) for key,at in actors.items()})
        need(got==p[label]["paths"][k],"Changed stair or actor path")
        need(all(bfs(d,pair[1])[stand]==got[key] for key,pair in ports.items()),"Asymmetric stair path")
    got=[p[label]["paths"][a][b] for a,b in (("E","P"),("E","L"),("P","L"))]
    need(got==expected[2],"Wrong approved distances")
    return f

def geometry():
    raw=Path(__file__).with_name("reflection-b1-v1-geometry.json").read_bytes()
    need(sha256(raw).hexdigest()==FIX,"Wrong approved geometry")
    g=json.loads(raw);p=g["proof"];ports=p["logical_ports"]
    need(p["id"]==5135 and p["native_size"]==[32,23] and p["projected_canvas"]==[56,58]
         and set(ports)==NAMES.keys() and {k:v["peer"] for k,v in ports.items()}==PEERS and
         [ports[k]["event"] for k in NAMES]==[2,1,3] and
         [ports[k]["draft"] for k in NAMES]==[[[6,15],[7,15]],[[2,31],[3,31]],[[9,3],[10,3]]] and
         ports["E"]["peer_approved_visual"]==[[46,55],[45,55]] and p["geometry_native_unchanged"]
         and p["tierno_flash_once"] and p["no_new_port_key_battle_lock_or_unverified_1F"],"Wrong approved scope")
    native=walk(g["native"],p,"native",2,[329,322,[29,41,20]],[32,23],"actual_paths")
    draft=walk(g["draft"],p,"draft",3,[911,904,[50,39,61]],[56,58],"proposed_paths")
    box=[max(c[i] for c in draft)-min(c[i] for c in draft)+1 for i in (0,1)]
    l,t,r,b=p["reference_bounds"]
    need(box==[51,54] and p["projected_floor_box"]==[52,54] and [r-l,b-t]==[210,219] and
         abs((52/54)/((r-l)/(b-t))-1)<0.005,"Visual envelope drift")
    return native,p

def source(root,f,p):
    need(subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN,"Wrong source")
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as b
    import kalos_reflection as c
    import kalos_opening_terrain as t
    need(all(Path(q.__file__).resolve().is_relative_to(root) for q in (b,c,t)),"Wrong module")
    cat=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    rows={v["id"]:v for v in cat["maps"]};key="REFLEXOS_B1"
    need(cat["source"]==PIN and rows[5135]["symbol"]==key and
         rows[5135]["geometry_sha256"]==p["registry_geometry"],"Wrong catalog")
    view=b.opening_layouts(reflection_mode=True); m=view[key]; a=m["local_tile_slots"]
    need(len(a)==23 and all(len(row)==32 for row in a) and
         {(x,y) for y,row in enumerate(a) for x,v in enumerate(row) if v==t.INDOOR["floor"]}==f
         and set(m["links"])==set(NAMES.values()),"Wrong floor or extra warp")
    for k,name in NAMES.items():
        e=m["links"][name]; back=view[name]["links"][key]; port=p["logical_ports"][k]
        need(rows[PEERS[k]]["symbol"]==name and [e["trigger"],e["standing"]]==port["native"]
             and [back["trigger"],back["standing"]]==port["peer_native"],"Native roundtrip drift")
    need([(event,list(xy),call) for event,xy,_,call in c.NPCS[key]]==
         [(v[0],v[2],call) for v,call in zip(p["actors"].values(),
           ["tierno","battle(:igor)","reward(:black_belt)","junction"])],"Native event drift")
    rb=(Path(c.__file__).parent/c.RUNTIME).read_text(encoding="utf-8")
    need(all(s in rb for s in ("flash: [:TM70, :FLASH,", "reflection_tierno_flash","def self.tierno",
             "black_belt: [:BLACKBELT","local[R11_DUO_WON] == true || cave_reached_before?(local)")),
         "Tierno reward or progression drift")

if __name__=="__main__":
    f,p=geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True),f,p)
        print("KALOS_REFLECTION_B1_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
            map=5135,preview_sha256=SHOW,draft_dims=[56,58],draft_walk=[911,904],draft_steps=[50,39,61],
            native_dims=[32,23],native_walk=[329,322],native_steps=[29,41,20],peers=[5137,5136,5138],
            new_warps=0,events_changed=0,native=False,integrated=False)))
