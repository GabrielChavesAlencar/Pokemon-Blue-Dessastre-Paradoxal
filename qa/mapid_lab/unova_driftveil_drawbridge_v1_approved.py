from hashlib import sha1,sha256
from pathlib import Path
import json,sys
raw=Path(__file__).with_name("unova-driftveil-drawbridge-v1-geometry.json").read_bytes()
assert sha256(raw).hexdigest()=="9a8a9094b851f7741a247d8d88faf750dbbb29a9c4ad099ae2ac8c87f9954ee1"
g=json.loads(raw)
assert g["version"]=="V1" and g["canonical_geometry_sha256"]=="e89f0db72aeff4c77d84c4a28a7dc799f20190a7696c70f4a2a2177f4076c8a7"
assert g["output"]["comparison"]=="258937cf1098d7dcb6983f42cfa9362cb1bc12619f02b64bb2e71a4ebc6cabe8" and g["output"]["art"]=="73673baafdd2205e3b238cbe7125149a15b866b4284879098af4353aa205587e"
m=g["geometry"]["measurements_source_px"]; h=g["history"];s=g["seam"]
assert g["preview_grid"]==[311,81] and g["tile_px"]==[32,32]
assert (m["width"],m["height"],m["hinge_x"],m["straight_deck_width"])==(2630,677,1314,62)
assert m["natural_island_count"]==0 and g["geometry"]["none_natural_islands_authored"]
assert s["r5_source_art"]=="23b1bc11674fb205e7a429b8781fc92e36f6dbe191ba3c05b90ce1bb8f275e19"
assert s["real_same_pixel_rows_checked"]==430 and s["r5_sample_y"]==[240,670]
assert s["r5_deck_end_exclusive_y"]-s["deck_start_r5_y"]==s["r5_native_deck_width"]==227
assert s["r5_destination_unchanged"] and s["raised_pose_not_drawn"] and s["reused_preview_bitmap_not_retail_image"]
assert (h["reserved_drawbridge"],h["west_driftveil"],h["east_route5"])==(4020,4019,4050)
assert h["requires"]==["local UNOVA BOLT","BlueUnovaRoute5Alder::DONE after the scripted double battle","DRIFTVEIL_DRAWBRIDGE_LOWERED"]
assert h["raised_barrier_history"]==[22,7] and h["modified_guards_or_live_transfers"]==0 and not h["added_encounter_or_audio"]
b=(Path(sys.argv[1])/"qa/mapid_lab/extended_registry.json").read_bytes()
assert sha1(f"blob {len(b)}\0".encode()+b).hexdigest()==h["registry_blob"]
reg=json.loads(b)["maps"]
for k,i in (("driftveil_drawbridge",4020),("driftveil_city",4019),("route_05",4050)):
    assert reg["unova:bw:"+k]["id"]==i and reg["unova:bw:"+k]["state"]=="reserved"
print("UNOVA_DRIFTVEIL_DRAWBRIDGE_APPROVED_V1_GEOMETRY_QA_OK map=4020 source_only=true new_transfers=0")
print("approved_geometry_sha256=9a8a9094b851f7741a247d8d88faf750dbbb29a9c4ad099ae2ac8c87f9954ee1 approved_comparison_sha256="+g["output"]["comparison"])
