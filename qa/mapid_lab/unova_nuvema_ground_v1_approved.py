from hashlib import sha1, sha256
from pathlib import Path
import json, sys
p=Path(__file__).with_name("unova-nuvema-ground-v1-geometry.json").read_bytes()
assert sha256(p).hexdigest()=="ef2393299cbb2caf63fa2f9f3716d8370dbc564da59fa39401f29e4a292d0240"
w=json.loads(p); g=w["pieces_px"]; r=w["registry"]; a=w["historic_only"]
assert w["grid"]==[22,14] and w["tile_px"]==32 and w["size_px"]==[704,448]
assert g["stairs"][2]<352 and g["stairs"][3]<224 and g["visual_stair_rise"]=="east to west"
x,y,xx,yy=g["blue_south_exit"]
assert x<352<xx and y>400 and yy==448
assert g["kitchen_partition"][0]>352 and g["kitchen_worktop"][0]>g["kitchen_partition"][2]
assert len(g["blue_stools"])==3 and len({tuple(s) for s in g["blue_stools"]})==3
assert a["bedroom"]=={"id":4000,"4001_arrival":[4,4],"4001_threshold":[3,4],"reciprocal_arrival":[14,3],"reciprocal_threshold":[15,3]}
assert a["town"]=={"id":4002,"4001_arrival":[11,12],"4001_threshold":[11,13],"reciprocal_arrival":[7,9],"reciprocal_threshold":[7,8]}
assert a["existing_mom_event_not_moved"] and w["no_game_write"]
assert w["events_added"]==w["warps_added"]==w["actors_moved"]==0
assert r["id"]==4001 and r["key"]=="unova:bw:player_house"
b=(Path(sys.argv[1])/"qa/mapid_lab/extended_registry.json").read_bytes()
assert sha1(f"blob {len(b)}\0".encode()+b).hexdigest()==r["blob"]
maps=json.loads(b)["maps"]
for key,num in (("player_bedroom",4000),("player_house",4001),("nuvema_town",4002)):
    row=maps["unova:bw:"+key]
    assert row["id"]==num and row["owner"]=="unova" and row["state"]=="reserved"
print("UNOVA_NUVEMA_GROUND_APPROVED_V1_GEOMETRY_QA_OK map=4001 grid=22x14 stairs=1 source_only=true new_transfers=0")
print("approved_geometry_sha256=ef2393299cbb2caf63fa2f9f3716d8370dbc564da59fa39401f29e4a292d0240 approved_art_sha256="+w["raw_png_sha256"])
