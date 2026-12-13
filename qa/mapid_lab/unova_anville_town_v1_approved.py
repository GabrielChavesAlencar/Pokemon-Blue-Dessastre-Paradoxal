from hashlib import sha1, sha256
from pathlib import Path
import json, sys
p=Path(__file__).with_name("unova-anville-town-v1-geometry.json").read_bytes()
assert sha256(p).hexdigest()=="ecaac21d7937f6062c22981e660c7cfad33731a6d868dae6451ce770fa4d1b63"
w=json.loads(p); g=w["geometry"]; r=w["registration"]
assert w["title"]=="Anville V1"
assert w["board"]["grid"]==[62,62] and w["board"]["square_tile_px"]==[32,32] and w["board"]["native_rgba"]==[1984,1984]
def dimensions(b):
    x,y,xx,yy=b
    return [xx-x, yy-y]
assert dimensions(g["turntable_bbox"])==[170,134]
assert dimensions(g["mirante_deck"])==[185,43]
assert dimensions(g["arrival_platform"])==[93,120]
tracks=g["five_track_fan"]
assert len(tracks)==5 and all(a[1]<b[1] for a,b in tracks)
assert [a[0] for a,_ in tracks]==sorted({a[0] for a,_ in tracks})
assert len(g["east_house_roofs"])==3 and len(g["whole_tree_anchors"])==134 and g["no_half_cut_trees_in_native_art"]
assert len({(sx,sy) for sx,sy,*_ in g["whole_tree_anchors"]})==134
for _,_,x,y,ww,hh in g["whole_tree_anchors"]:
    assert 0<=x<x+ww<=1984 and 0<=y<y+hh<=1984
assert r["mapid"]==4008 and r["brown_line"]=="Gear Station, Nimbasa City Map4038, only official access"
assert r["numbered_route"] is None and r["new_events"]==r["new_warps"]==0 and not r["installed"] and not r["runtime_verified_receiver"]
b=(Path(sys.argv[1])/"qa/mapid_lab/extended_registry.json").read_bytes()
assert sha1(f"blob {len(b)}\0".encode()+b).hexdigest()==r["registry_blob"]
maps=json.loads(b)["maps"]
for key,num in (("anville_town",4008),("nimbasa_city",4038)):
    row=maps["unova:bw:"+key]
    assert row["id"]==num and row["state"]=="reserved" and row["owner"]=="unova"
print("UNOVA_ANVILLE_APPROVED_V1_GEOMETRY_QA_OK map=4008 grid=62x62 rail_spokes=5 whole_trees=134 source_only=true new_transfers=0")
print("approved_geometry_sha256=ecaac21d7937f6062c22981e660c7cfad33731a6d868dae6451ce770fa4d1b63 approved_art_sha256="+w["output_sha256"]["Unova-Anville-V1-mapa-32px.png"])
