from hashlib import sha1, sha256
from pathlib import Path
import json, sys
raw=Path(__file__).with_name("unova-r14-v1-geometry.json").read_bytes()
assert sha256(raw).hexdigest()=="fc1c054f33ba9fbb0003d7a5c96a45a5397d3a592e60964603c6ec0bd08dbd81"
g=json.loads(raw)
assert g["route"]==14 and g["mapid"]==4059 and g["version"]=="V1"
assert g["canonical_geometry_sha256"]=="23f9af12c85ba636258dd00fd7a06e1ddf2c8efbc49d827262f529dd05ee9a06"
assert g["sha256"]["Unova-Rota-14-V1-original-e-mapa.png"]=="e904675d76b459bac2e4c956e6b0b96b21985c0e86f300100e3a759f5d00c6fa"
m=g["measurements"];p=g["geometry"]
assert m["tile_grid"]==[106,57] and m["tile_px"]==[32,32]
assert m["source_measurement_only"] and len(p["whole_native_trees"])==282
assert [x["axis"] for x in p["bridges"]]==["N–S","N–S","N–S"]
assert [x["bbox"] for x in p["bridges"]]==m["three_bridges_bboxes"]
assert [x["axis"] for x in p["falls"]]==["E–W, water descends east","N–S, water descends south","N–S, water descends south"]
assert p["visual_gates"]["UndellaNorth"]["point"][1]<p["visual_gates"]["WhiteForestSouth"]["point"][1]
c=g["historical_contract"]; a=c["eastern_scratch"]
assert c["neutral_shape"]==[46,34] and c["registry_state"]=="reserved"
assert c["no_native_geometry_mounted"] and not c["activated_HMs"] and not c["installed"] and not c["published"]
assert c["Abundant_Shrine"]=={"MapID":4007,"reservation_only":True,"new_warp":False}
assert [(q["map"],q["e"],q["destination"],q["arrival"]) for q in a["fixture_events"]]==[(4071,2,4059,[8,26]),(4059,1,4071,[21,29]),(4059,2,4077,[21,2]),(4077,1,4059,[10,11])]
src=[]
for f,sig in zip(["un11_native_east_white.py","un11_native_east_white.rb","un11_east_white_layouts.py"],["62db6a9469cf6c2a67b0ea90f005b3d4ea6ceed2","b605a139e50abd3432be6ce8ffc031c02572db41","308c0507de320d1057af50c3a3fe7ff370e763da"],strict=True):
    b=(Path(sys.argv[1])/"qa/unova_campaign"/f).read_bytes()
    assert sha1(f"blob {len(b)}\0".encode()+b).hexdigest()==sig,f
    src.append(b.decode())
native,guard,layout=src
assert a["guard"] in native and '"route_14":4059,"white_forest":4077' in layout
assert "module BlueUnovaEasternWalkQA" in guard
print("UNOVA_R14_APPROVED_V1_GEOMETRY_QA_OK map=4059 preview=106x57 bridges=3 source_only=true new_transfers=0")
print("approved_geometry_sha256=fc1c054f33ba9fbb0003d7a5c96a45a5397d3a592e60964603c6ec0bd08dbd81 approved_comparison_sha256="+g["sha256"]["Unova-Rota-14-V1-original-e-mapa.png"])
