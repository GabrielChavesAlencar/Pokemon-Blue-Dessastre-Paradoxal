from hashlib import sha1, sha256
from pathlib import Path
import json, sys
p=Path(__file__).with_name("unova-nuvema-juniper-v1-geometry.json").read_bytes()
assert sha256(p).hexdigest()=="7306084b85a1b0e4008cdacb14291806dce0543935fd10a6eb46bb598f790d08"
w=json.loads(p); g=w["geometry_px"]; r=w["registry"]; a=w["historic_only"]
assert w["grid"]==[22,15] and w["tile_px"]==32 and w["size_px"]==[704,480]
x,y,xx,yy=g["south_exit_sill"]
assert 0<x<xx<=704 and 400<y<yy<=480
assert len(g["two_south_plants"])==2 and g["two_south_plants"][0][0]<x<xx<g["two_south_plants"][1][0]
assert g["NW_blue_cylinder"][0]<g["rear_terminal"][0]<g["right_bench"][0]
assert g["left_bench"][2]<g["right_bench"][0] and g["partial_east_timber"][0]>=g["gray_main_room"][2]
assert r["id"]==4003 and r["key"]=="unova:bw:nuvema_lab" and r["ignored_referential_duplicate"]==4026
assert a["lab_threshold"]==[8,14] and a["lab_arrival"]==[8,13] and a["town_id"]==4002 and a["bindings_unchanged"]
assert w["no_game_write"] and not w["inventory_change"]
assert w["events_added"]==w["warps_added"]==w["characters_moved"]==0
b=(Path(sys.argv[1])/"qa/mapid_lab/extended_registry.json").read_bytes()
assert sha1(f"blob {len(b)}\0".encode()+b).hexdigest()==r["blob"]
maps=json.loads(b)["maps"]
for key,num in (("nuvema_lab",4003),("juniper_lab",4026),("nuvema_town",4002)):
    row=maps["unova:bw:"+key]
    assert row["id"]==num and row["owner"]=="unova" and row["state"]=="reserved"
print("UNOVA_NUVEMA_JUNIPER_APPROVED_V1_GEOMETRY_QA_OK map=4003 grid=22x15 south_exit=1 source_only=true new_transfers=0")
print("approved_geometry_sha256=7306084b85a1b0e4008cdacb14291806dce0543935fd10a6eb46bb598f790d08 approved_art_sha256="+w["raw_sha256"])
