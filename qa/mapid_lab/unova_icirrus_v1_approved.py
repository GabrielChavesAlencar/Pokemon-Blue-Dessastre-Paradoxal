import json,sys
from pathlib import Path
from hashlib import sha1,sha256
b=Path(__file__).with_name("unova-icirrus-v1-geometry.json").read_bytes()
assert sha256(b).hexdigest()=="88569301611e5da767e671dc62649f6c5a4690176e1c035266fd03f9b9ee7eff"
g=json.loads(b); h=g["history"]; a=g["facades_and_anchors"]; m=g["measurements_px"]
assert g["version"]=="V1" and g["map_id"]==4024 and g["preview_grid"]==[62,56]
assert g["preview_tile_px"]==[32,32] and g["uniform_reference_scale"]==[4.48,4.48] and g["ref_size"]==[441,397]
assert g["canonical_geometry_sha256"]=="2785d209e0491a79ee2b4fa7c654606aca9d61e78b83ccccb9587d81bd9e98b0"
assert g["output"]["art"]=="25e84b2d4edb2ce30bf6e671295d39f475ccf1b1319290a5f0b0a3d2cde19323" and g["output"]["comparison"]=="b96d5ff5d021ca57d6e526abfba2d44d24e0214b6bebe738b57e99d070929733"
assert g["ref_silhouette_no_scanline_padding"][1:4]==[[206,0],[206,199],[441,199]]
b1,b2=(g["bridges_native_geometry"][k] for k in ("left_long","route8_arm"))
assert b1[2]-b1[0]==92 and b2[2]-b2[0]==58
assert m["marsh_width_x"]==[112,415,303] and len(g["deep_water_masks"])==3 and len(g["mill_anchors"])==2
assert a["pokemon_center"][0]-a["gym"][0]==90
assert a["dragonspiral_north"]==[109,0] and a["twist_southwest"]==[34,290] and a["route8_eastern_arm_north_edge"]==[330,199]
assert g["season"]["source_visual"]=="spring" and g["season"]["winter_bypasses_not_drawn"]
assert h["route8_gate_model"]=="ICIRRUS_ARRIVED_FROM_TWIST" and g["masks_only_no_new_walkability"]
assert not (h["installed_native"] or h["events_edited"] or h["warps_edited"])
reg=(Path(sys.argv[1])/"qa/mapid_lab/extended_registry.json").read_bytes()
assert sha1(f"blob {len(reg)}\0".encode()+reg).hexdigest()==h["registry_blob"]
entry=json.loads(reg)["maps"]["unova:bw:icirrus_city"]
assert entry["id"]==4024 and entry["state"]=="reserved"
print("UNOVA_ICIRRUS_APPROVED_V1_GEOMETRY_QA_OK map=4024 grid=62x56 bridges=92,58 source_only=true new_transfers=0")
print("approved_geometry_sha256=88569301611e5da767e671dc62649f6c5a4690176e1c035266fd03f9b9ee7eff approved_comparison_sha256="+g["output"]["comparison"])
