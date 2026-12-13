from hashlib import sha1, sha256
from pathlib import Path
import json,sys
raw=Path(__file__).with_name("unova-desert-resort-v1-geometry.json").read_bytes()
assert sha256(raw).hexdigest()=="e7013127ad7b4865dfebb14d52876a72937ed494c15bd9557c0b592883904b68"
g=json.loads(raw)
assert g["version"]=="V1" and g["canonical_geometry_sha256"]=="ce9da4d92a40076d9059f921920a30b5c51b33ce1f2998ce3f23fb7ab460f3e3"
assert g["outputs"]["comparison"]=="f19cbad66820d1a6a44bb5ec40dd11ce55a27093e64dcd09112c6a77007bec98" and g["outputs"]["art"]=="2ada0df5ff680265573c4a0f0a5638838d38e4b8c5287b8e8f9fe5a24d67042e"
p=g["geometry"]; h=g["history"];m=p["measurements_guide_px"]
assert g["grid"]==[67,48] and g["tile_size"]==[32,32]
assert m["outer_L"]==[664,473] and m["heart"]==[487,342] and m["maximum_extension_beyond_core_east"]==177
assert len(p["dune_contour_polygons"])==14 and len(p["five_statues_visual_anchors"])==5
assert h["mapid_desert"]==4016 and h["mapid_relic_castle"]==4046 and h["mapid_route4"]==4049
assert h["r4_old_west_guard_closed"] and h["desert_not_mounted_in_that_QA"]
assert h["desert_exterior_real_portal_created"]==h["relic_castle_quicksand_or_darmanitan_events_created"]==0
assert h["r4_native_old_reserved_west"]==[0,18] and h["no_additional_castle_exterior_ID_confirmed"] and not h["runtime_music_changed"]
b=(Path(sys.argv[1])/"qa/mapid_lab/extended_registry.json").read_bytes()
assert sha1(f"blob {len(b)}\0".encode()+b).hexdigest()==h["registry_blob"]
reg=json.loads(b)["maps"]
for k,i in (("desert_resort",4016),("relic_castle",4046),("route_04",4049)):
    assert reg["unova:bw:"+k]["id"]==i and reg["unova:bw:"+k]["state"]=="reserved"
print("UNOVA_DESERT_RESORT_APPROVED_V1_GEOMETRY_QA_OK map=4016 preview=67x48 source_only=true new_transfers=0")
print("approved_geometry_sha256=e7013127ad7b4865dfebb14d52876a72937ed494c15bd9557c0b592883904b68 approved_comparison_sha256="+g["outputs"]["comparison"])
