import sys,json
from pathlib import Path
from hashlib import sha1,sha256
b=Path(__file__).with_name("unova-giant-chasm-exterior-v1-geometry.json").read_bytes()
assert sha256(b).hexdigest()=="354210bef0c244f3ba87d8b5c830f6d60debfaa207686f0ebb263088b1a3be0f"
g=json.loads(b); reg=g["registry"]; m=g["measurement"]; a=g["art_geometry"]; f=g["output_sha256"]
assert g["title"]=="Cratera Gigante — mata e cratera V1"
assert g["native_canvas_tiles"]==[75,57] and g["native_tile_px"]==[32,32] and g["native_canvas_rgba"]==[2400,1824]
assert g["reference_crop_guide"]==[1215,519,2543,1527] and g["reference_projection_px"]==[1328,1008]
assert f["Unova-Cratera-Gigante-V1-mapa-32px.png"]=="fe71e037389005a5a9db6f7b701f5046c3e108587488b62a9e662a9d7ad03ad4"
assert m["pond_rim_bbox"]==[650,603,750,666] and m["pond_water_bbox"]==[672,639,729,664]
assert m["main_stair_north"]==[906,127,958,241] and m["arrival_stair_sw"]==[237,897,291,937]
assert m["no_canvas_cropped_tree_sprite"] and len(a["whole_native_trees"])==m["tree_anchor_records"]==255
assert m["practicable_north_drop_only_after_state"] and reg["route13_not_a_direct_crater_port"]
assert all(g["sequel_removed"].values()) and not any(g[k] for k in ("installed","native_game_tested","new_events","new_transfers"))
r=(Path(sys.argv[1])/"qa/mapid_lab/extended_registry.json").read_bytes()
assert sha1(f"blob {len(r)}\0".encode()+r).hexdigest()==reg["blob"]
maps=json.loads(r)["maps"]
assert maps[reg["key"]]["id"]==4023 and maps[reg["key"]]["state"]=="reserved" and maps[reg["key"]]["evidence"]==reg["evidence"]
assert maps["unova:bw:route_13"]["id"]==4058
print("UNOVA_GIANT_CHASM_EXTERIOR_APPROVED_V1_GEOMETRY_QA_OK map=4023 grid=75x57 trees=255 source_only=true new_transfers=0")
print("approved_geometry_sha256=354210bef0c244f3ba87d8b5c830f6d60debfaa207686f0ebb263088b1a3be0f approved_art_sha256="+f["Unova-Cratera-Gigante-V1-mapa-32px.png"])
