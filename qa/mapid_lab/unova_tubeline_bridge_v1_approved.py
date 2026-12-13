import sys,json
from pathlib import Path
from hashlib import sha1,sha256
b=Path(__file__).with_name("unova-tubeline-bridge-v1-geometry.json").read_bytes()
assert sha256(b).hexdigest()=="7ba1d5f23b0508ad88e62e02b3ded3d77e241c3b4414975c9f0ce6d7c91b41c7"
g=json.loads(b); a=g["geometry"]; h=g["regional_record"]
assert g["name"]=="Ponte Tubeline V1 BW1"
assert a["grid_xy"]==[41,63] and a["tile_px_xy"]==[32,32] and a["uniform_projection_xy"]==[4,4]
assert a["native_px_xy"]==[1312,2016] and a["used_px_xy"]==[1292,2016]
x1,y1,x2,y2=a["upper_deck_guide_px"]
assert [x2-x1,y2-y1]==a["deck_width_and_length_guide_px"]==[39,265]
assert all(x2-x1==84 for x1,y1,x2,y2 in a["portal_roofs_guide_px"].values())
assert a["cross_frames_guide_y"]==[215,245,274,303,332,361] and len(a["support_centers_guide"])==12
assert a["lower_level_rail_axes_guide_px"]==[[183,141,398],[196,141,398]]
assert [(r["neighbor_id"],r["world"],r["screen"]) for r in g["references_only"][:2]]==[(4053,"west","bottom"),(4054,"east","top")]
assert not g["references_only"][2]["event_position_proven_in_native_mapid"] and not any(g["integration"].values())
reg=(Path(sys.argv[1])/"qa/mapid_lab/extended_registry.json").read_bytes()
assert sha1(f"blob {len(reg)}\0".encode()+reg).hexdigest()==h["blob"]
maps=json.loads(reg)["maps"]
assert maps[h["key"]]["id"]==4068 and maps[h["key"]]["state"]=="reserved" and maps[h["key"]]["evidence"]==h["evidence"]
assert [maps["unova:bw:route_0"+str(n)]["id"] for n in (8,9)]==[4053,4054]
print("UNOVA_TUBELINE_BRIDGE_APPROVED_V1_GEOMETRY_QA_OK map=4068 grid=41x63 frames=6 source_only=true new_transfers=0")
print("approved_geometry_sha256=7ba1d5f23b0508ad88e62e02b3ded3d77e241c3b4414975c9f0ce6d7c91b41c7")
