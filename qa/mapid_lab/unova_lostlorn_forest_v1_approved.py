import sys,json
from pathlib import Path
from hashlib import sha1,sha256
b=Path(__file__).with_name("unova-lostlorn-forest-v1-geometry.json").read_bytes()
assert sha256(b).hexdigest()=="6c5c91293bac03801da97218c13347cf24544e697e8c3b7d7b8253434fc41827"
g=json.loads(b); a=g["landmarks"]; h=g["registry"]; m=g["measures_in_original_guide_px"]
assert g["preview"].endswith("estado inicial BW1") and g["grid"]==[57,81,32] and g["native_pixels"]==[1824,2592]
assert g["projection"]["equal_integer_factor"]==4 and not g["tiles"]["artwork_stretched"]
assert g["canonical_sha256_before_field"]=="370a06bdc73899dcdb319a406c4727884f8665235d662b5adf4cf1c2fff72e99"
f=g["file_sha256"]
assert f["Unova-Lostlorn-Forest-V1-mapa-32px.png"]=="276fac206b196c51c846cbf218a438d7bde3d7278f2998f6ec564f610d84a509"
assert f["Unova-Lostlorn-Forest-V1-original-e-previa.png"]=="cd754f385a7acd17e439e335d65b80a28baabce8785b1f08b37e3930ab9afe8f"
x1,y1,x2,y2=a["bridge"]
assert x2-x1==m["wooden_bridge_width"]==65 and a["trailer_south_door"]==[205,158]
assert m["east_waterfall_width_approx"]==32 and len(a["east_waterfall"])==5
assert h["sole_visual_link"]["direction_from_lostlorn"]=="south"
assert "no Surf, Waterfall, event" in g["limits"][0] and "no functional connection" in g["limits"][-1]
reg=(Path(sys.argv[1])/h["path"]).read_bytes()
assert sha1(f"blob {len(reg)}\0".encode()+reg).hexdigest()==h["blob"]
maps=json.loads(reg)["maps"]
assert maps[h["location"]["key"]]["id"]==4029 and maps[h["location"]["key"]]["state"]=="reserved"
assert maps[h["sole_visual_link"]["key"]]["id"]==4061 and maps[h["sole_visual_link"]["key"]]["state"]=="reserved"
print("UNOVA_LOSTLORN_FOREST_APPROVED_V1_GEOMETRY_QA_OK map=4029 grid=57x81 bridge=65 source_only=true new_transfers=0")
print("approved_geometry_sha256=6c5c91293bac03801da97218c13347cf24544e697e8c3b7d7b8253434fc41827 approved_comparison_sha256="+f["Unova-Lostlorn-Forest-V1-original-e-previa.png"])
