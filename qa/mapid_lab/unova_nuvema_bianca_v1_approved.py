from hashlib import sha1, sha256
from pathlib import Path
import json, sys
p=Path(__file__).with_name("unova-nuvema-bianca-v1-geometry.json").read_bytes()
assert sha256(p).hexdigest()=="1843783300d2cc8ed64ef4789f1deaef54ba2e4e518af5e1c994107e15601936"
w=json.loads(p); g=w["artwork_features_px"]
assert w["grid"]==[22,13] and w["tile_px"]==32 and [w["width"],w["height"]]==[704,416]
assert g["NE_stair"][0]>352 and g["NE_stair"][3]<208 and g["stair_ascent_BW1"]=="west to east"
assert g["west_kitchen"][2]<352 and g["table_W_side"][2]<352
x,y,xx,yy=g["sole_south_door"]
assert x<352<xx and y>380 and yy==416
assert len(g["blue_stool_anchors"])==len({tuple(s) for s in g["blue_stool_anchors"]})==4
assert w["id"] is None and w["no_game_change"] and w["related_nuvema_town_id_only"]==4002
assert w["events_added"]==w["warps_added"]==w["actors_moved"]==0
b=(Path(sys.argv[1])/"qa/mapid_lab/extended_registry.json").read_bytes()
assert sha1(f"blob {len(b)}\0".encode()+b).hexdigest()==w["registry_sha"]
maps=json.loads(b)["maps"]
assert maps["unova:bw:nuvema_town"]["id"]==4002 and maps["unova:bw:player_house"]["id"]==4001
assert not any("bianca" in k.casefold() for k in maps if k.startswith("unova:bw:"))
print("UNOVA_NUVEMA_BIANCA_APPROVED_V1_GEOMETRY_QA_OK mapid=unassigned grid=22x13 stairs=1 stools=4 source_only=true new_transfers=0")
print("approved_geometry_sha256=1843783300d2cc8ed64ef4789f1deaef54ba2e4e518af5e1c994107e15601936 approved_art_sha256="+w["raw_sha256"])
