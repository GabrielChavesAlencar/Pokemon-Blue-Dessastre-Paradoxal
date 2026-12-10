from hashlib import sha1,sha256
from pathlib import Path
import json,sys
raw=Path(__file__).with_name("unova-mistralton-v1-geometry.json").read_bytes()
assert sha256(raw).hexdigest()=="c3911044be89022b4674251e7c951622eee4875a94bb7bd6a4dd4fffd87e29fe"
g=json.loads(raw); h=g["history"]; m=g["measurements_guide_px"]; a=g["anchor_guide"]
assert g["version"]=="V1" and g["map_id"]==4032 and g["grid"]==[69,81]
assert g["tile_px"]==[32,32] and g["uniform_scale"]==[3.2,3.2]
assert g["canonical_geometry_sha256"]=="e7236f3cb6e3b51b4361c412f4e8ac1e68dca93ad2c945c35bb2db7a3ae3e39b"
assert g["output"]["art"]=="ba9df425490a6fb01934da79ca663eacc027e2ad37247d165dac06c813f48374" and g["output"]["comparison"]=="01f1607343dfc868ce6bc4b4616f871ee4963e40fdb45e4d515e3fdbdd500431"
assert m["outline_width"]==682 and m["outline_height"]==809 and m["eastern_visitable_arm_y_window"]==[279,552,273]
x,y,x2,y2=g["runway_inner"]
assert [x2-x,y2-y]==m["strip_WxH"]==[165,488]
assert a["r7_northeast"]==[674,279] and a["chargestone_south"]==[519,536]
assert len(a["cargo_planes_static"])==2 and len(g["white_farms_bboxes"])==sum(m["white_beds_W_and_S"])==13
assert not any(h[k] for k in ("new_events","new_warps","open_gates","new_flight","native_runtime"))
assert h["requires_local_quake_and_chargestone_arrival_receipt_for_R7"]
b=(Path(sys.argv[1])/"qa/mapid_lab/extended_registry.json").read_bytes()
assert sha1(f"blob {len(b)}\0".encode()+b).hexdigest()==h["registry_blob"]
reg=json.loads(b)["maps"]
for key,num in (("mistralton_city",4032),("mistralton_gym",4033),("chargestone_cave",4014),("route_07",4052),("mistralton_cave",4031)):
    assert reg["unova:bw:"+key]["id"]==num and reg["unova:bw:"+key]["state"]=="reserved"
print("UNOVA_MISTRALTON_APPROVED_V1_GEOMETRY_QA_OK map=4032 grid=69x81 runway=165x488 source_only=true new_transfers=0")
print("approved_geometry_sha256=c3911044be89022b4674251e7c951622eee4875a94bb7bd6a4dd4fffd87e29fe approved_comparison_sha256="+g["output"]["comparison"])
