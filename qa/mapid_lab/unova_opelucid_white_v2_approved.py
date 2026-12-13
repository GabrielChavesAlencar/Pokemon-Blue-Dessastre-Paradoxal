import sys,json
from pathlib import Path
from hashlib import sha1,sha256
b=Path(__file__).with_name("unova-opelucid-white-v2-geometry.json").read_bytes()
assert sha256(b).hexdigest()=="292dd16508c20169be7e17a699608b084ee32b8944de81c54da4908e0cb59fa0"
g=json.loads(b); r=g["revision_scope"]; h=g["registry"]; a=g["geometry"]
assert g["name"]=="Opelucid / Pokémon White V2"
assert a["grid_xy"]==[80,50] and a["guide_to_preview_uniform_xy"]==[4,4] and a["padded_native_px"]==[2560,1600]
assert r["exact_v1_geometry_file_sha256"]=="1aa88cc6badc65ad591645a358c56881782c8f0fd42acc2555c2d1d22077bd23"
assert r["new_art_sha256"]=="e453dd84e72315ca86683483352f369b7faa0953f2e0c114069743f6d6b6db3e" and r["changed_pixels"]==70061
assert r["alpha_unchanged"] and r["changed_pixels_outside_containment"]==0
x1,y1,x2,y2=r["actual_diff_bbox_native_px"]
x3,y3,x4,y4=r["allowed_region_native_px"]
assert (x3,y3,x4,y4)==(1504,972,1780,1260) and x3<=x1<x2<=x4 and y3<=y1<y2<=y4
assert r["native_exact_asset_painted_px"]==[216,272] and r["threshold_and_approach_exact_region_guide_px"]==[433,346,458,359]
assert r["door_center_x_guide"]==445.5
assert [(v["neighbor"],v["direction"]) for v in g["portals_from_bw1_visual_only"].values()]==[(4054,"west"),(4055,"north"),(4056,"east")]
assert not any(g["layer_scope"][k] for k in ("native_warps","new_passability","post_league_gate_opened","played_tested"))
reg=(Path(sys.argv[1])/"qa/mapid_lab/extended_registry.json").read_bytes()
assert sha1(f"blob {len(reg)}\0".encode()+reg).hexdigest()==h["blob"]
maps=json.loads(reg)["maps"]
assert maps[h["key"]]["id"]==4041 and maps[h["key"]]["state"]=="reserved"
assert maps["unova:bw:opelucid_gym"]["id"]==4042
print("UNOVA_OPELUCID_WHITE_APPROVED_V2_GEOMETRY_QA_OK map=4041 grid=80x50 source_only=true new_transfers=0")
print("approved_geometry_sha256=292dd16508c20169be7e17a699608b084ee32b8944de81c54da4908e0cb59fa0 approved_art_sha256="+r["new_art_sha256"])
