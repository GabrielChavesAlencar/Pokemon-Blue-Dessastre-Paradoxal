"""Checks the approved Unova Route 1 V5 geometry. It never mounts a map."""
import ast
from collections import deque
from hashlib import sha1, sha256
import json
from pathlib import Path
import subprocess
import sys

PIN="e3fa70479170882505b0291ce56771c4293085cc"
GEOM="473619a6d6fdb588f3125912bba1c1afa850a1aa97d9553360bd9210329a01cf"
PREVIEW="d64c0b1b7db3369a2145cc506b7f23f75978a2df26d24bf4a5c142a2697ba90a"
def need(ok, message):
    if not ok:
        raise ValueError(message)
def source_blob(path):
    raw=path.read_bytes()
    return raw,sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()

raw=Path(__file__).with_name("unova-r01-v5-geometry.json").read_bytes()
need(sha256(raw).hexdigest()==GEOM,"not the approved geometry file")
g=json.loads(raw)
need((g["id"],g["symbol"],g["revision"],g["source_pin"],g["draft_size"],g["native_size"])==
     (4004,"UNOVA_ROUTE_01","V5",PIN,[64,96],[30,24]),"route identity changed")
need(g["comparison_sha256"]==PREVIEW and g["retail_reference"]["reference_pixels_in_game_art"] is False,"preview lineage changed")
need(all(g["native_policies"].values()),"unexpected native permission")
p=g["ports"]
gauge=g["gauge"]
need(set(p)=={"nuvema","accumula"} and
     (p["nuvema"]["map"],p["nuvema"]["event"],p["nuvema"]["peer_event"],p["nuvema"]["incoming_guard"])==
     (4002,1,3,"BlueUnovaOpeningStory.checked_in?") and
     (p["accumula"]["map"],p["accumula"]["event"],p["accumula"]["peer_event"])==(4005,2,1),
     "loop or unknown new journey")
need(gauge["event"]==3 and gauge["callback"]=="BlueUnovaOpeningStory.read_gauge","gauge binding differs")
grid=g["model"]["terrain_grid"]
need(len(grid)==96 and all(len(row)==64 and set(row)<=set(" l.A:f g~sDN") for row in grid),"invalid indexed grid")
def around(a):
    x,y=a
    return {(x-1,y),(x+1,y),(x,y-1),(x,y+1)}
def walk(floor,pos):
    need(pos in floor,"arrival is blocked")
    q=deque([pos]); d={pos:0}
    while q:
        a=q.popleft()
        for b in around(a)&floor-d.keys():
            d[b]=d[a]+1; q.append(b)
    return d
for place,label in (("nuvema","N"),("accumula","A")):
    t,a=map(tuple,p[place]["draft"])
    need(grid[t[1]][t[0]]==label and a in around(t),"draft thresholds changed")
dry={(x,y) for y,row in enumerate(grid) for x,v in enumerate(row) if v in ".:g"}
a,b=(tuple(p[k]["draft"][1]) for k in ("nuvema","accumula"))
east=walk(dry,a); west=walk(dry,b)
need(len(east)==606 and east[b]==west[a]==63,"main route walkability changed")
need(not any(x<30 for x,y in east) and not g["model"]["west_reachable_dry"],"western access mistakenly open")
need(min(east[c] for c in around(tuple(gauge["draft"])) if c in east)==29,"Canal actor cannot be approached")
need(len({tuple(t) for t in g["tree_origins"]})==271,"tree positions changed")
stairs=g["authored_polygons"]["shore_stairs"]
need([s["key"] for s in stairs]==["leste","oeste"],"staircase count changed")
for s in stairs:
    x1,y1,x2,y2=s["observed_bounds"]
    high,low=s["top_east"],s["foot_west"]
    need(s["axis"]=="east_to_west" and high[0]>low[0] and all(x1<=x<=x2 and y1<=y<=y2 for x,y in (high,low)),
         "stair alignment or descent changed")
s=g["stair_correction"]
need(s["only_visual_stair_geometry_changed"] and s["unchanged_outside_exact_edit_mask"] and
     s["grass_pixels_excluded_by_hard_mask"] and s["water_land_metadata_unchanged"] and
     [r["changed_pixels"] for r in s["exact_pixel_diff"]]==[9107,5229],"stair receipt has wrong scope")

root=Path(sys.argv[1]).resolve(strict=True)
need(subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN,"wrong authentic source")
reg=json.loads((root/"qa/mapid_lab/unova_lab_candidate.json").read_bytes())
need(next(m for m in reg["maps"] if m["id"]==4004)==
     {"symbol":"UNOVA_ROUTE_01","key":"unova:bw:route_01","id":4004,"source":"authored_opening"},"registry mismatch")
opened,oid=source_blob(root/"scripts/regions/unova_original_opening.py")
field,fid=source_blob(root/"qa/mapid_lab/unova_lab_windows_fieldwork.py")
need(oid==g["authored_layout_blob"] and fid=="c110c05efd5d891c0c0918d5d3ca797e1d504d70","changed source bytes")
def assigned(raw, name):
    return next(node.value for node in ast.parse(raw).body if isinstance(node,ast.Assign) and
                any(isinstance(t,ast.Name) and t.id==name for t in node.targets))
def value(node):
    if isinstance(node,ast.Tuple):
        return tuple(value(x) for x in node.elts)
    if isinstance(node,ast.Name):
        return node.id
    return ast.literal_eval(node)
links=value(assigned(opened,"LINKS"))
expected=[]
for peer,name in (("NUVEMA","nuvema"),("ACCUMULA","accumula")):
    native=[tuple(x) for x in p[name]["native"]]
    receiver=[tuple(x) for x in p[name]["peer_native"]]
    expected.append((("ROUTE",*native),(peer,*receiver)))
actual=[]
for a,b in links:
    if a[0]=="ROUTE":
        actual.append((a,b))
    elif b[0]=="ROUTE":
        actual.append((b,a))
need(actual==expected and len(actual)==2,"historical transfers differ")
need(b'opening.ROUTE: ("read_gauge", 18, 13)' in field and
     b'BlueUnovaOpeningStory.checked_in?' in field and b'guard_route(page)' in field,"historical guard or Canal absent")
print("UNOVA_R01_APPROVED_V5_GEOMETRY_QA_OK "+json.dumps(dict(
    map=4004,geometry_sha256=GEOM,preview_sha256=PREVIEW,dry=606,steps_each_way=63,stairs_east_to_west=2,
    route17_active=False,native=False,integrated=False)))
