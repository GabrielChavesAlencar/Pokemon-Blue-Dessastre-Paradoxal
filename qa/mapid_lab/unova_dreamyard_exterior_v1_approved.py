import sys,json
from pathlib import Path
from hashlib import sha1,sha256
b=Path(__file__).with_name("unova-dreamyard-exterior-v1-geometry.json").read_bytes()
assert sha256(b).hexdigest()=="45c270563a615e6ddad0d0b712eb87e49b0f69cfd04fd04efcc935e21080231e"
g=json.loads(b); a=g["masks"]; h=g["registry"]; m=a["measures"]
assert g["map"]=="Dreamyard (ruínas externas) V1" and g["grid"]==[56,50,32]
assert g["native_size"]==[1792,1600] and g["source_to_native_uniform_scaling"]==4
assert g["canonical_sha256_before_field"]=="9bfb2bed6da4a487490075d8f0cf0fd8c65bb06f029d02891d1e1e8b112bd6fa"
f=g["file_sha256"]
assert f["Unova-Dreamyard-Ruinas-Externas-V1-mapa-32px.png"]=="f41c71df4d4b357287ba41260cfe8966d8a540d6f944d3ced99d9f47dc19ddf4"
assert f["Unova-Dreamyard-Ruinas-Externas-V1-original-e-previa.png"]=="472d49d784d961133d0af330db52bb4d360581d8a958a5095ac15a6261b35605"
assert a["a_b_c_visual_stairs"]==m["three_visible_mouths"] and set(a["a_b_c_visual_stairs"])==set("ABC")
assert m["fence_apertures"]=={"barrels_center_guide_x":303,"cut_center_guide_x":204.5,"delta_x_approx_px":99}
assert m["south_grass_main_bed_width_approx_px"]==133 and g["historical_proposed_connection_only"]["striaton"]==4066
s=g["access_state"]
assert s["visual_only"] and not any(v for k,v in s.items() if k!="visual_only")
reg=(Path(sys.argv[1])/"qa/mapid_lab/extended_registry.json").read_bytes()
assert sha1(f"blob {len(reg)}\0".encode()+reg).hexdigest()==h["blob"]
entry=json.loads(reg)["maps"][h["key"]]
assert entry["id"]==4018 and entry["state"]=="reserved" and entry["evidence"]==h["evidence"]
print("UNOVA_DREAMYARD_EXTERIOR_APPROVED_V1_GEOMETRY_QA_OK map=4018 grid=56x50 mouths=3 source_only=true new_transfers=0")
print("approved_geometry_sha256=45c270563a615e6ddad0d0b712eb87e49b0f69cfd04fd04efcc935e21080231e approved_comparison_sha256="+f["Unova-Dreamyard-Ruinas-Externas-V1-original-e-previa.png"])
