from hashlib import sha1, sha256
from pathlib import Path
import json, sys
raw=Path(__file__).with_name("unova-r16-v1-geometry.json").read_bytes()
assert sha256(raw).hexdigest()=="707a8a7ed54c59fe7a164a9be507ee1c9b37b1ca41173bc4bffaafa91ea214fd"
g=json.loads(raw)
assert g["route"]==16 and g["mapid"]==4061 and g["version"]=="V1"
assert g["canonical_geometry_sha256"]=="99b6e17d20fb2a0c2cf854d1ae582b46d95ecf4af23cb1fa0af9dbfa9531aad6"
assert g["sha256"]["Unova-Rota-16-V1-original-e-mapa.png"]=="6ea782ebfb627b741610463abebe9e2adb99701e9755aceb00ec0342e11cd4e3"
m=g["measurements"]; p=g["geometry"]; gates=p["gates"]; b=p["boulder"]
assert m["tile_grid"]==[72,38] and m["native_cell_pixels"]==[32,32]
assert m["western_gate_center_y"]-m["east_gate_center_y"]==m["road_gate_offset_px"]==80
assert m["forest_first_gap_reference"][1]<m["boulder_gap_reference"][0]
assert gates["Nimbasa_west"]["MapID"]==4038 and gates["Marvelous_east"]["MapID"]==4030
assert gates["Marvelous_east"]["BW1_postgame_gate_vis_only"] and gates["Lostlorn_north"]["scenery_only"]
assert 416<b["center"][0]<448 and b["socket"][3]<b["center"][1] and not b["quest_enabled"]
c=g["historical_contract"]
assert c["neutral_shape"]==[39,28] and c["registry_state"]=="reserved"
assert c["lostlorn_mapid"]==4029 and not c["lostlorn_link_demonstrated_here"]
assert c["active_new_warps"]==0 and not c["active_Strength"] and not c["active_Cut"] and not c["installed"]
assert [(q["map"],q["e"],q["destination"],q["arrival"]) for q in c["fixture_events"]]==[(4030,2,4061,[36,14]),(4061,1,4030,[2,10]),(4061,2,4038,[35,26]),(4038,1,4061,[2,14])]
src=[]
for f,sig in zip(["un11_native_east_white.py","un11_native_east_white.rb","un11_east_white_layouts.py"],["62db6a9469cf6c2a67b0ea90f005b3d4ea6ceed2","b605a139e50abd3432be6ce8ffc031c02572db41","308c0507de320d1057af50c3a3fe7ff370e763da"],strict=True):
    data=(Path(sys.argv[1])/"qa/unova_campaign"/f).read_bytes()
    assert sha1(f"blob {len(data)}\0".encode()+data).hexdigest()==sig,f
    src.append(data.decode())
native,guard,layout=src
assert c["guard"] in native and '"route_16":4061,"nimbasa_city":4038' in layout
assert '"route_16":(39,28)' in layout and "module BlueUnovaEasternWalkQA" in guard
print("UNOVA_R16_APPROVED_V1_GEOMETRY_QA_OK map=4061 preview=72x38 source_only=true new_transfers=0")
print("approved_geometry_sha256=707a8a7ed54c59fe7a164a9be507ee1c9b37b1ca41173bc4bffaafa91ea214fd approved_comparison_sha256="+g["sha256"]["Unova-Rota-16-V1-original-e-mapa.png"])
