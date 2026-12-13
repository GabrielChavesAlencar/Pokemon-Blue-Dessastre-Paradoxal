import sys,json
from pathlib import Path
from hashlib import sha1,sha256
b=Path(__file__).with_name("unova-dragonspiral-tower-exterior-v1-geometry.json").read_bytes()
assert sha256(b).hexdigest()=="77100ef398f7bc16904f8d3e40ddd4730b4435fc0ff94660e1de6025f755b7e5"
g=json.loads(b); a=g["A"]; z=g["B"]; h=g["history"]; m=g["measurements_guide_px"]
assert g["version"]=="V1" and g["map_id_reserved"]==4017 and not g["splitting_new_IDs"] and g["thresholds_not_native"]
assert g["tile_px"]==[32,32] and g["uniform_scale_K"]==[5.12,5.12]
assert a["grid"]==[20,24] and z["grid"]==[36,29] and m["two_outdoor_boxes_same_scale"]
assert m["approach_dimensions"]==[124,148] and m["grounds_dimensions"]==[219,181]
assert g["canonical_geometry_sha256"]=="ded308183299416b8d46ffc7667d2b335b42500d687cf343bbb80bcd86314275"
assert [g["output"][k] for k in ("art_approach","art_grounds","compare")]==["7591a9c2c89168deebfc236860ce6fe3f0a2c3c7cc63cb98fa0ba70feceffb37","b9d058bca3e64af20eb2b63c8e938a361982af02c484e64aa514685c27ec02fa","49f15f076c9b0a10c74b4a78e6d00b323897a2e09d17eaf3147b35c3b0aac340"]
assert a["icirrus_exit_south"]==[106,222] and a["winter_only_darkgrass_omitted"]
assert z["wooden_story_ramp"]==[[381,118],[396,118],[399,167],[376,167]]
assert z["east_optional_landing"]==[482,144] and z["optional_east_black_white_dark_tall_grass"] and not z["new_dry_bridge_east"]
assert h["no_new_access"] and h["no_floor_or_roof_interior"] and h["no_Surf_movement_or_story_gate_added"] and h["warp_collision_items_edit_count"]==0
reg=(Path(sys.argv[1])/"qa/mapid_lab/extended_registry.json").read_bytes()
assert sha1(f"blob {len(reg)}\0".encode()+reg).hexdigest()==g["registry_blob"]
entry=json.loads(reg)["maps"][g["registry_key"]]
assert entry["id"]==4017 and entry["state"]=="reserved"
print("UNOVA_DRAGONSPIRAL_TOWER_EXTERIOR_APPROVED_V1_GEOMETRY_QA_OK map=4017 sectors=2 source_only=true new_transfers=0")
print("approved_geometry_sha256=77100ef398f7bc16904f8d3e40ddd4730b4435fc0ff94660e1de6025f755b7e5 approved_comparison_sha256="+g["output"]["compare"])
