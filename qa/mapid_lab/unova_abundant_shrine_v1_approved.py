from hashlib import sha1, sha256
from pathlib import Path
import json, sys
p=Path(__file__).with_name("unova-abundant-shrine-v1-geometry.json").read_bytes()
assert sha256(p).hexdigest()=="41b97daa13b47bedf84aaa7f4b0be52a8d3d55d50d8c6a0118dbbc578d27b86f"
w=json.loads(p); g=w["geometry"]; r=w["registry"]; d=w["native_dimensions"]
assert w["version"]=="Pokémon White BW1, exterior único"
assert d["grid"]==[72,59] and d["tile_px"]==[32,32] and d["rgba_px"]==[2304,1888]
assert set(g["water"])=={"north","south"}
for name, size in (("north",(168,79)),("south",(284,119))):
    xx,yy=zip(*g["water"][name]); assert (max(xx)-min(xx),max(yy)-min(yy))==size
assert len(g["independent_ridged_fields"])==7
dirs=[s[-1] for s in g["stair_direction_visual"].values()]
assert dirs.count("NS")==7 and dirs.count("EW")==1
assert g["north_shrine"][1]<g["south_wooden_house"][1]
trees=g["intact_native_trunk_anchors"]
assert len(trees)==len({(sx,sy) for sx,sy,*_ in trees})==460
for _,_,_,_,x,y,ww,hh in trees:
    assert 0<=x<x+ww<=2304 and 0<=y<y+hh<=1888
a=g["route_14_land_visual_band"]
assert a["route14_south"]==r["adjacent_geo_only"]==4059 and a["receiver_in_engine"] is None and a["do_not_add_waterfall_here"]
assert r["id"]==4007 and not r["mounted"] and not r["tested_in_game"] and r["new_events"]==r["new_warps"]==0
b=(Path(sys.argv[1])/"qa/mapid_lab/extended_registry.json").read_bytes()
assert sha1(f"blob {len(b)}\0".encode()+b).hexdigest()==r["registry_blob"]
maps=json.loads(b)["maps"]
for key,num in (("abundant_shrine",4007),("route_14",4059)):
    row=maps["unova:bw:"+key]
    assert row["id"]==num and row["owner"]=="unova" and row["state"]=="reserved"
print("UNOVA_ABUNDANT_SHRINE_APPROVED_V1_GEOMETRY_QA_OK map=4007 grid=72x59 ponds=2 fields=7 stairs=8 whole_trees=460 source_only=true new_transfers=0")
print("approved_geometry_sha256=41b97daa13b47bedf84aaa7f4b0be52a8d3d55d50d8c6a0118dbbc578d27b86f approved_art_sha256="+w["output_sha256"]["Unova-Santuario-Abundancia-V1-mapa-32px.png"])
