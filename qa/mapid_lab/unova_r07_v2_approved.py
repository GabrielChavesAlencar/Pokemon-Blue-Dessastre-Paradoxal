from hashlib import sha1, sha256
from pathlib import Path
import json, sys
here=Path(__file__).parent

def exact(name,sig):
    raw=(here/name).read_bytes()
    assert sha256(raw).hexdigest()==sig, name
    return json.loads(raw)

v=exact("unova-r07-v1-provenance.json","cf3149e1a1bb6fe9a97e9881adc43f3c75fb8180976c35f10e99bbfb440b9ee1")
g=exact("unova-r07-v2-geometry.json","f10f86befe339f9a8bccf7cb657e49df4baa077ee3ecf472a3fb991cd4b0125b")
assert g["map_id"]==v["map_id"]==4052 and g["version"]=="V2"
assert g["geometry_sha256"]=="c2007f2a4457d3546355f93a85954230c4a9f3940e8e6d075dc4a7cea942f8de"
assert g["v1_art_sha256"]==v["files"]["art"]["sha256"] and g["v1_canonical_geometry_sha256"]==v["geometry_sha256"]
assert g["files"]["full"]["sha256"]=="52b843eafcfd6e92c2919ce0d5971eee5e909d6b752f382ba27b603bf57f565d" and g["files"]["art"]["sha256"]=="da65babd1549509d4cf8d5c64c286ab48b62b6a01956e16152373ab4c86f1b86"
assert g["geometry_unchanged_except_facades"] and g["outside_mask_changed_pixels"]==g["changed_alpha_pixels"]==0
assert g["sum_changed_pixels"]==sum(h["changed_pixels"] for h in g["houses"])==67002
assert [q["id"] for q in g["houses"]]==["trade_house","healing_house"]
assert [q["door_native_px"] for q in g["houses"]]==[[158,1242],[1220,726]]
assert g["houses"][0]["limits_native_box"][2]<g["houses"][1]["limits_native_box"][0]
for q in g["houses"]:
    x0,y0,x1,y1=q["limits_native_box"]
    x,y=q["door_native_px"]
    assert x0<x<x1 and y0<y<y1 and 0<q["changed_pixels"]<(x1-x0)*(y1-y0)
assert {"tower","walkways","trails","grass","all native anchors and events"}<=set(g["protected"])
assert v["art_cells"]==[72,68] and v["art_tile_px"]==32 and len(v["walkways"])==5
s=v["source_native_QA"]
assert s["roundtrip_QA"]["only_mounted"]==[4032,4052] and set(s["sealed"])=={"Celestial4012","Twist4069"}
files=[]
for f,sig in zip(["un06_mistralton_route7_layout.py","un06_mistralton_route7_native.py","un06_mistralton_route7_native.rb"],["439a555ec06191a646f2f6310b204161a11c6f22","9f5e518a8eaf08cc23b5244feadea53808e53157","27b817d8ee0cf314a1539452f744af6182c9ca6b"],strict=True):
    b=(Path(sys.argv[1])/"qa/unova_campaign"/f).read_bytes()
    assert sha1(f"blob {len(b)}\0".encode()+b).hexdigest()==sig, f
    files.append(b.decode())
layout,binder,ruby=files
assert '("route_07",4052)' in layout
assert s["west_existing_route"]["guard"] in binder and '"tower_open":False,"twist_mountain_open":False' in binder
assert 'include?("QUAKE")' in ruby and '"source"=>4052,"event"=>1,"threshold"=>[0,24]' in ruby
print("UNOVA_R07_APPROVED_V2_GEOMETRY_QA_OK map=4052 facades=2 outside_changes=0 declared_pixels=67002 source_only=true")
print("approved_geometry_sha256=f10f86befe339f9a8bccf7cb657e49df4baa077ee3ecf472a3fb991cd4b0125b approved_comparison_sha256="+g["files"]["full"]["sha256"])
