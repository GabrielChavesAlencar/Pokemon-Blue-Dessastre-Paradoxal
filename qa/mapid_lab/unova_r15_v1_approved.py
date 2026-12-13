from hashlib import sha1, sha256
from pathlib import Path
import json, sys
raw=Path(__file__).with_name("unova-r15-v1-geometry.json").read_bytes()
assert sha256(raw).hexdigest()=="ffc14f45abd9e39c944243463611ffbc468c76e937563b14293977ae78a9e96c"
g=json.loads(raw)
assert g["route"]==15 and g["mapid"]==4060 and g["version"]=="V1"
assert g["canonical_geometry_sha256"]=="227b8ad4a25b6aede23a5de5911d8964e58759ed2c31a087bc3be69a5fab5242"
assert g["sha256"]["Unova-Rota-15-V1-original-e-mapa.png"]=="ddef7e2d2f25f596ea2838c1b31be914ea5a63d5c75d146680547f6e1ddbe12b"
m=g["measurements"];p=g["geometry"]
assert m["tile_grid"]==[71,37] and m["reference_measurements_only"]
assert m["gate_elevation_separation_guide_px"]==70 and len(p["bridges"])==2
assert [x["center"] for x in p["boulders"]]==m["lower_boulder_puzzle_centers"]
assert p["boulders"][0]["socket"]==[518,299,540,311] and p["boulders"][1]["socket"] is None
assert all(not x["mechanic_enabled"] for x in p["boulders"])
assert p["gates"]["marvelous_bridge_west"]["point"][0]<p["gates"]["transfer_lab_center"]["point"][0]<p["gates"]["white_forest_east"]["point"][0]
assert p["gates"]["transfer_lab_center"]["door_not_a_new_gate"]
assert [x["ascent"] for x in p["stairs"][:2]]==["north","west"]
c=g["historical_contract"]
assert c["neutral_shape"]==[44,30] and c["registry_state"]=="reserved"
assert c["no_new_warps"] and c["Strength_not_activated"] and c["lab_not_linked"] and not c["installed"] and not c["published"]
assert [(q["map"],q["e"],q["destination"],q["arrival"]) for q in c["fixture_events"]]==[(4077,2,4060,[2,15]),(4060,1,4077,[40,17]),(4060,2,4030,[49,10]),(4030,1,4060,[41,15])]
src=[]
for f,sig in zip(["un11_native_east_white.py","un11_native_east_white.rb","un11_east_white_layouts.py"],["62db6a9469cf6c2a67b0ea90f005b3d4ea6ceed2","b605a139e50abd3432be6ce8ffc031c02572db41","308c0507de320d1057af50c3a3fe7ff370e763da"],strict=True):
    b=(Path(sys.argv[1])/"qa/unova_campaign"/f).read_bytes()
    assert sha1(f"blob {len(b)}\0".encode()+b).hexdigest()==sig,f
    src.append(b.decode())
native,guard,layout=src
assert c["guard"] in native and '"route_15":4060,"marvelous_bridge":4030' in layout
assert "module BlueUnovaEasternWalkQA" in guard
print("UNOVA_R15_APPROVED_V1_GEOMETRY_QA_OK map=4060 preview=71x37 bridges=2 source_only=true new_transfers=0")
print("approved_geometry_sha256=ffc14f45abd9e39c944243463611ffbc468c76e937563b14293977ae78a9e96c approved_comparison_sha256="+g["sha256"]["Unova-Rota-15-V1-original-e-mapa.png"])
