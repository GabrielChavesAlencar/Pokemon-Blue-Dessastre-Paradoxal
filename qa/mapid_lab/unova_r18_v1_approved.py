from hashlib import sha1, sha256
from pathlib import Path
import json, sys
raw=Path(__file__).with_name("unova-r18-v1-geometry.json").read_bytes()
assert sha256(raw).hexdigest()=="bc23a7b36b7ebb9fa1cb0b7873728af081d6534e491ec1678fc097ca952d7075"
g=json.loads(raw)
assert g["id"]=="unova:bw:route_18" and g["version"]=="V1"
assert g["canonical_geometry_sha256"]=="6f34d89d15cabd9b1edfc2008552d856cbabb9b901c1ab7946dcc79d82c82281"
assert g["outputs"]["comparison"]=="fedc9dee1baf9c8de27ffe681c2767012d077c6d981652a34e83afe5de3bb87e" and g["outputs"]["art"]=="8d77d159e16dbcffaf792131073bb9604935f29114cbb1de3bbe349de1e02652"
m=g["measures_px"];p=g["geometry"];a=p["flow_overlay"];h=g["history"]
assert p["grid"]==[95,54] and len(p["trees"])==58
assert (m["island_width"],m["island_height"],m["bridge_span"],m["bridge_depth"])==(607,472,73,31)
assert m["landing_at_south_east"][1]-m["northern_beach_at_east"][1]==m["measured_beach_vertical_delta"]==306
west=a["arrival_from_R17_westbound_south"]; east=a["eastbound_departure_toward_P2_outside_map"]
assert all(l[0]>r[0] for l,r in zip(west,west[1:]))
assert all(l[0]<r[0] for l,r in zip(east,east[1:]))
assert a["arrows_describe_captures_not_waypoints"] and m["p2_absent_in_crop"]
assert h["state"]=="reserved" and h["map_id"]==4063 and h["original_route17_east"]==4062 and h["p2_outside_route18_crop"]==4043
assert h["not_new_warps"] and not h["p2_direct_warp"] and h["no_event_updates"] and not h["native_or_installed"]
assert h["isolated_source_only_layout"]["doors"]==0
b=(Path(sys.argv[1])/"qa/mapid_lab/extended_registry.json").read_bytes()
assert sha1(f"blob {len(b)}\0".encode()+b).hexdigest()==h["registry_blob"]
entry=json.loads(b)["maps"][g["id"]]
assert entry["id"]==h["map_id"] and entry["state"]==h["state"] and entry["evidence"]==h["registry_evidence"]
print("UNOVA_R18_APPROVED_V1_GEOMETRY_QA_OK map=4063 preview=95x54 source_only=true new_transfers=0")
print("approved_geometry_sha256=bc23a7b36b7ebb9fa1cb0b7873728af081d6534e491ec1678fc097ca952d7075 approved_comparison_sha256="+g["outputs"]["comparison"])
