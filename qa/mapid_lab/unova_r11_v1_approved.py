from hashlib import sha1, sha256
from pathlib import Path
import json, sys
raw=Path(__file__).with_name("unova-r11-v1-geometry.json").read_bytes()
assert sha256(raw).hexdigest()=="8b69c9339287cc68b02925c5d9f402476fb514f4cb1238e1cbeb45e6fad567b9"
g=json.loads(raw)
assert g["route_no"]==11 and g["mapid"]==4056 and g["version"]=="V1"
assert g["canonical_geometry_sha256"]=="60408e6b3fa02b961e0b37901366cb7d09293339f5fb180765271b51fc06bef8"
assert g["sha256"]["Unova-Rota-11-V1-original-e-mapa.png"]=="714a90d6fdf4aa01fbdd3aa43f0df8395a4745ff85872db6ad2768cdf4557130"
m=g["measures"]
assert m["native_art_tiles"]==[68,32] and m["native_tile_pixels"]==32
assert m["road_guide_y"]==[175,224] and m["main_bridge_guide_bbox"]==[302,172,387,228]
assert m["west_forest_width_guide"]==m["east_forest_width_guide"]==50
p=g["polygons_guide"]
assert len(p["tree_placement_whole"])==103 and len(p["falls"])==2
assert all(x["waterfall_HM_visual_only"] for x in p["falls"].values())
assert p["trailer"][0]>m["main_bridge_guide_bbox"][2]
a=g["historical_contract"]
assert a["neutral_shape"]==[46,30] and a["registry_state"]=="reserved"
assert a["new_runtime_events"]==a["new_runtime_transfers"]==0 and not a["installed"] and not a["published"]
assert [(q["source"],q["event_id"],q["trigger"],q["destination"],q["arrival"]) for q in a["routes"]]==[(4041,1,[39,18],4056,[2,15]),(4056,1,[1,15],4041,[38,18]),(4056,2,[44,15],4075,[2,12]),(4075,1,[1,12],4056,[43,15])]
src=[]
for f,sig in zip(["un11_native_east_white.py","un11_native_east_white.rb","un11_east_white_layouts.py"],["62db6a9469cf6c2a67b0ea90f005b3d4ea6ceed2","b605a139e50abd3432be6ce8ffc031c02572db41","308c0507de320d1057af50c3a3fe7ff370e763da"],strict=True):
    b=(Path(sys.argv[1])/"qa/unova_campaign"/f).read_bytes()
    assert sha1(f"blob {len(b)}\0".encode()+b).hexdigest()==sig,f
    src.append(b.decode())
native,guard,layout=src
assert a["fixture_guard"] in native and '("route_11","e","village_bridge","w")' in native
assert "module BlueUnovaEasternWalkQA" in guard
assert '"route_11":4056' in layout and '"route_11":(46,30)' in layout
print("UNOVA_R11_APPROVED_V1_GEOMETRY_QA_OK map=4056 preview=68x32 source_only=true new_transfers=0")
print("approved_geometry_sha256=8b69c9339287cc68b02925c5d9f402476fb514f4cb1238e1cbeb45e6fad567b9 approved_comparison_sha256="+g["sha256"]["Unova-Rota-11-V1-original-e-mapa.png"])
