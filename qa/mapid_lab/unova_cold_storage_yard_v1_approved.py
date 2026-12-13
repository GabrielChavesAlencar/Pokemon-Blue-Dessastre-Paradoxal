from hashlib import sha1,sha256
from pathlib import Path
import json,sys
raw=Path(__file__).with_name("unova-cold-storage-yard-v1-geometry.json").read_bytes()
assert sha256(raw).hexdigest()=="098a4fa3346deb108f9a8a64e05ad94afa277b453eb883a55aa7675c654d4b5b"
g=json.loads(raw)
assert g["map_id"]==4015 and g["canonical_geometry_sha256"]=="98f4037a5eb109dabcfbd4999783916450cdfb68052b30d35669fa5df2b327d8"
assert g["output"]["compare"]=="31022ad94c6945c29832646cce4f779949cd20ec80e157c0d888e2a64813ed98" and g["output"]["art"]=="82c47848aa7da999e1b44a0d20fb6a7319dae1f3643ab38d169baf17800d2cc3"
m=g["measurements_source_pixels"]; h=g["history"];s=g["seam"]
assert g["preview_grid"]==[40,20] and g["tile_px"]==[32,32] and g["scale_uniform"]==[2,2]
assert m["center_warehouse_bay_clearance"]==[302,311,9] and m["southern_cargo_boom_span"]==168 and m["dark_grass_east_span"]==[461,565,104]
assert m["main_cold_warehouse_footprint"]==[78,159,149,253]
assert s["city_approved_art_sha"]=="927dad134110de55e9c18f81a5f41328c61565583d7ef17d8988f0f09774cfdb"
assert s["sample_city_bounds"]==[310,918,410,925] and s["north_art_sample_bounds"]==[370,0,470,7]
assert s["actual_matching_native_pixels"]==700 and "not a mounted city transition" in s["firewall"]
assert h["external_only_no_second_map_id"] and h["north_driftveil_city_id"]==4019 and h["no_city_or_warehouse_warp_changes"]
assert g["new_gates"]==g["new_events"]==0 and not g["new_music"] and not g["ice_or_snow"] and not g["indoor_geometry"] and not g["plasma_story"] and not g["railway_present"]
b=(Path(sys.argv[1])/"qa/mapid_lab/extended_registry.json").read_bytes()
assert sha1(f"blob {len(b)}\0".encode()+b).hexdigest()==h["registry_blob"]
reg=json.loads(b)["maps"][h["entry"]]
assert reg["id"]==4015 and reg["state"]=="reserved" and reg["evidence"]==h["evidence"]
print("UNOVA_COLD_STORAGE_YARD_APPROVED_V1_GEOMETRY_QA_OK map=4015 source_only=true new_transfers=0")
print("approved_geometry_sha256=098a4fa3346deb108f9a8a64e05ad94afa277b453eb883a55aa7675c654d4b5b approved_comparison_sha256="+g["output"]["compare"])
