from hashlib import sha1, sha256
from pathlib import Path
import json, sys
p=Path(__file__).with_name("unova-nuvema-bedroom-v1-geometry.json").read_bytes()
assert sha256(p).hexdigest()=="915c293192efa34e0c0ded667c405c7e22d6e6a611297efbc3cbfd574bbf3823"
w=json.loads(p); g=w["pieces_px"]; r=w["registry"]; a=w["historic_only"]
assert w["grid"]==[18,13] and w["tile_px"]==32 and w["size_px"]==[576,416]
for x,y,xx,yy in g.values():
    assert 0<=x<xx<=576 and 0<=y<yy<=416
assert g["NE_stair"][0]>288 and g["NE_stair"][3]<208
assert g["west_PC_desk"][2]<288 and g["SE_bed"][0]>288
assert len([k for k in g if "stair" in k])==1
assert a["arrival_4000"]==[14,3] and a["threshold_4000"]==[15,3]
assert a["reciprocal_4001_arrival"]==[4,4] and a["reciprocal_4001_threshold"]==[3,4]
assert a["renderer_does_not_change_active_coordinates"]
assert w["no_game_write"] and w["events_added"]==w["warps_added"]==w["acts_npcs_moved"]==0
assert r["id"]==4000 and r["key"]=="unova:bw:player_bedroom"
b=(Path(sys.argv[1])/"qa/mapid_lab/extended_registry.json").read_bytes()
assert sha1(f"blob {len(b)}\0".encode()+b).hexdigest()==r["blob"]
maps=json.loads(b)["maps"]
for key,num in (("player_bedroom",4000),("player_house",4001)):
    row=maps["unova:bw:"+key]
    assert row["id"]==num and row["owner"]=="unova" and row["state"]=="reserved"
print("UNOVA_NUVEMA_BEDROOM_APPROVED_V1_GEOMETRY_QA_OK map=4000 grid=18x13 stairs=1 source_only=true new_transfers=0")
print("approved_geometry_sha256=915c293192efa34e0c0ded667c405c7e22d6e6a611297efbc3cbfd574bbf3823 approved_art_sha256="+w["tidy_png_sha256"])
