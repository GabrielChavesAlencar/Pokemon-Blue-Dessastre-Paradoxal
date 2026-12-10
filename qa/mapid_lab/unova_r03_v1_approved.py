"""Detached geometry and reserved links for the approved Route 3 visual."""
import ast
from hashlib import sha1,sha256
import json
from pathlib import Path
import subprocess
import sys

PIN="528560ae6563cd06c0db141a6d0a7225364b2d5d"
GEOM="de9cf1d9564ecff9cd8b35c224c971204162be72ec4be149c398d990bb46fad5"
PREVIEW="740c5eb0e40f478059e0afec8d451c101c1fb0c5254e279d900fe2077e09168c"
def need(ok,reason):
    if not ok:
        raise ValueError(reason)
raw=Path(__file__).with_name("unova-r03-v1-geometry.json").read_bytes()
need(sha256(raw).hexdigest()==GEOM,"different approved fixture")
g=json.loads(raw)
need((g["mapid"],g["native_QA_size"],g["preview_size"],g["classification"])==
     (4048,[40,30],[96,52],"private_visual_not_mounted"),"map identity changed")
need(g["output_sha256"]["full"]==PREVIEW and not g["reference"]["direct_retail_pixels_in_draft"] and not g["tileset"]["kanto_tiles_used"],"preview lineage changed")
x=g["geometry"]; n=g["native_qa_landmarks"]; h=g["native_provenance"]
need(x["outline"]==[[0,0],[96,0],[96,30],[64,30],[64,52],[0,52]],"visual silhouette changed")
need(x["tree_count"]==len({tuple(v[:2]) for v in x["forest_origins"]})==327 and
     all(0<=a<=94 and 0<=b<=50 for a,b,_ in x["forest_origins"]),"trees clipped at canvas boundary")
a,b,c,d=x["bridge_xy"]
need(c-a>d-b and x["no_water_shortcut"] and not x["path_port_behavior_changed"],"bridge changed")
need([v["kind"] for v in x["stairs"]]==["daycare_north_ascent_confirmed","side_stair_lateral_rises_west_inferred_from_guide_rails"],
     "stair evidence changed")
need(n["daycare"]["depicted_for_visual_fidelity_only"] and not n["daycare"]["added_warps"] and n["story"]["actors_not_written_or_moved"],"visual landmark cannot alter events")
need(n["striaton"]["map"]==4066 and n["striaton"]["striaton_not_in_composed_arc_a_scratch"] and
     n["striaton"]["legacy_source_east_edge_vs_BW1_north_south_entrance"] and not n["striaton"]["binding_changed"],
     "wrong Striaton contract")
need(n["wellspring"]["map"]==4076 and n["wellspring"]["qa_route_event"]==1 and not n["wellspring"]["active_visual_preview"],"Wellspring unexpectedly active")
need(n["nacrene"]["map"]==4035 and n["nacrene"]["qa_route_event"]==4 and n["nacrene"]["guard"]=="BlueUnovaRoute3NacreneGate.open?" and
     n["nacrene"]["requires_route3_wellspring_return_story"] and not n["nacrene"]["active_visual_preview"],"Nacrene guard changed")
need(h["commit"]==PIN and h["scratch_run"]==47704096698 and not h["installed_verified"] and not h["published"],"wrong runtime evidence scope")

src=Path(sys.argv[1]).resolve(strict=True)
need(subprocess.check_output(["git","-C",str(src),"rev-parse","HEAD"],text=True).strip()==PIN,"wrong route provenance")
def checked(name,expected):
    raw=(src/"qa/unova_campaign"/name).read_bytes()
    need(sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==expected,"historical source changed")
    return raw
def literal(raw,key):
    return ast.literal_eval(next(v.value for v in ast.parse(raw).body if isinstance(v,ast.Assign) and any(isinstance(t,ast.Name) and t.id==key for t in v.targets)))
route=checked("un04_route3_kanto_source.py",h["route_source_blob"])
cave=checked("un04_wellspring_kanto_layout.py",h["cave_source_blob"])
city=checked("un04_nacrene_kanto_outside.py",h["nacrene_source_blob"])
pair=checked("un04_composed_arc_a_native.py","5a262a926533f629589e9f6c2b547e93318a3a27").decode()
for raw,key,point in [
    (route,"ROUTE_E",n["striaton"]["native_route_threshold"]),
    (route,"ROUTE_E_IN",n["striaton"]["native_route_landing"]),
    (route,"ROUTE_N_RESERVED",n["wellspring"]["native_route_threshold"]),
    (route,"ROUTE_W_RESERVED",n["nacrene"]["native_route_threshold"]),
    (cave,"ENTRANCE",n["wellspring"]["cave_threshold"]),
    (cave,"LANDING",n["wellspring"]["cave_landing"]),
    (cave,"ROUTE_N_IN",n["wellspring"]["native_route_landing"]),
    (city,"E",n["nacrene"]["native_city_threshold"]),
    (city,"E_IN",n["nacrene"]["native_city_landing"]),
    (city,"ROUTE_W_IN",n["nacrene"]["native_route_landing"]),
]:
    need(list(literal(raw,key))==point,"historic threshold or approach changed: "+key)
need(all(s in pair for s in ('"route":(4048,route,"out")','"cave":(4076,cave,"cave")',
                           '"city":(4035,city,"out")','BlueUnovaRoute3NacreneGate.open?',
                           '("route",2,24,14,"Cheren","BlueUnovaRoute3Cheren.play")',
                           '("route",3,16,13,"Bianca","BlueUnovaWellspringReturn.play")')),"historical wiring missing")
print("UNOVA_R03_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(map=4048,geometry_sha256=GEOM,
    preview_sha256=PREVIEW,trees=327,wellspring_qa_identity=4076,nacrene_qa_identity=4035,
    no_new_warps=True,native=False,integrated=False)))
