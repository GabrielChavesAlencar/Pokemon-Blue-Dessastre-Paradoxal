import sys,json
from pathlib import Path
from hashlib import sha1,sha256
b=Path(__file__).with_name("unova-victory-road-exterior-v1-geometry.json").read_bytes()
assert sha256(b).hexdigest()=="13bdda16d0d1519508e5833bf2b467b3ebdfcc726c75853ee47258935c419356"
g=json.loads(b); a=g["geometry"]; h=g["registry"]; p=g["anchors_in_original_visual_only"]
assert g["name"]=="Victory Road de Unova / exterior V1" and a["grid_xy"]==[77,58]
assert a["native_game_proposal_px"]==[2464,1856] and a["work_extent_guide_px"]==[616,460]
x1,y1,x2,y2=a["guide_crop_xyxy"]
assert [x2-x1,y2-y1]==[616,460] and a["shape"][0]==[60,514]
mouths=a["cave_entrance_guides_pixel"]
assert len(mouths)==15 and mouths["A"][1]-mouths["Y"][1]==296 and a["guide_labels_are_not_game_ids"]
assert a["balconies"] and a["rail_polylines"] and a["visible_descents_only"]
assert p["lower_boundary"]["mapid_neighbor_reserved"]==4055 and p["lower_boundary"]["badge_count_in_original"]==8
assert p["upper_boundary"]["mapid_neighbor_reserved"]==4045 and p["upper_boundary"]["source_guide_portal"]=="Y"
assert not any(x["native_path_mounted"] for x in p.values()) and not any(g["scope"].values())
reg=(Path(sys.argv[1])/"qa/mapid_lab/extended_registry.json").read_bytes()
assert sha1(f"blob {len(reg)}\0".encode()+reg).hexdigest()==h["blob"]
entry=json.loads(reg)["maps"][h["key"]]
assert entry["id"]==4074 and entry["state"]=="reserved" and entry["evidence"]==h["evidence"]
print("UNOVA_VICTORY_ROAD_EXTERIOR_APPROVED_V1_GEOMETRY_QA_OK map=4074 grid=77x58 mouths=15 source_only=true new_transfers=0")
print("approved_geometry_sha256=13bdda16d0d1519508e5833bf2b467b3ebdfcc726c75853ee47258935c419356")
