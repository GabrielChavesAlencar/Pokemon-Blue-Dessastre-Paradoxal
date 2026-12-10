from hashlib import sha1, sha256
from pathlib import Path
import json,sys
raw=Path(__file__).with_name("unova-striaton-v1-geometry.json").read_bytes()
assert sha256(raw).hexdigest()=="288673781da561d8067dec5b08f7b06033fe3e6907485229dc898be5c85c03fe"
g=json.loads(raw)
assert g["id"]=="unova:bw:striaton_city" and g["version"]=="V1"
assert g["canonical_geometry_sha256"]=="5ac628b388d6a86154d4123cf667e589ee0bcdc4ba95d464ce818185be056286"
assert g["outputs"]["comparison"]=="545ecfb2343f9d6832bfeb0a89e76321770e03c6eb2905541021376ee729be96" and g["outputs"]["art"]=="186eb24f44c822ae48241d3c11c37ca13671e122ef42718435142e4ddf5eec39"
m=g["measures"];p=g["geometry"];h=g["history"]
assert p["grid"]==[77,28] and len(p["trees"])==285 and len(p["bridges"])==3
assert (m["garden_width"],m["garden_height"])==(465,373)
assert m["center_door_x_minus_school_door_x"]==130 and m["gym_door_x_minus_center_door_x"]==128
assert m["r3_entrance_x"]<m["r2_opening_x"] and not m["far_east_new_path_drawn"]
assert h["garden_and_center_same_city_exterior"] and not h["separate_registered_garden"]
assert h["mapid"]==4066 and h["gym_interior"]==4067 and h["neighbors"]==[4047,4048,4018]
assert h["runtime_changes"]==h["new_warp"]==0 and not h["new_open_entrance"]
b=(Path(sys.argv[1])/"qa/mapid_lab/extended_registry.json").read_bytes()
assert sha1(f"blob {len(b)}\0".encode()+b).hexdigest()==h["registry_blob"]
maps=json.loads(b)["maps"]
assert maps[g["id"]]["id"]==4066 and maps[g["id"]]["state"]=="reserved"
assert maps[g["id"]]["evidence"]==h["registry_evidence"] and maps["unova:bw:striaton_gym"]["id"]==4067
print("UNOVA_STRIATON_APPROVED_V1_GEOMETRY_QA_OK map=4066 preview=77x28 source_only=true new_transfers=0")
print("approved_geometry_sha256=288673781da561d8067dec5b08f7b06033fe3e6907485229dc898be5c85c03fe approved_comparison_sha256="+g["outputs"]["comparison"])
