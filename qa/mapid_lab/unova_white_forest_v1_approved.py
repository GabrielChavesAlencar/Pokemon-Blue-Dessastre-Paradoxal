from hashlib import sha1, sha256
from pathlib import Path
import json, sys
raw=Path(__file__).with_name("unova-white-forest-v1-geometry.json").read_bytes()
assert sha256(raw).hexdigest()=="f1c34d113b053f20350daaef455fc3decbca68ed41943b8f5f9892a6165530b4"
w=json.loads(raw); g=w["geometry"]; r=w["registry"]
assert w["title"]=="Floresta Branca V1" and w["native_grid"]==[66,68] and w["tile_px"]==[32,32]
assert w["native_rgba"]==[2112,2176]
assert len(g["ponds_geometry_original_positions"])==3 and len(g["tree_anchor_records"])==148
assert len({(x,y) for _,x,y,_ in g["tree_anchor_records"]})==148
for _, _, _, (x,y,width,height) in g["tree_anchor_records"]:
    assert 0<=x<x+width<=2112 and 0<=y<y+height<=2176
center, mayor=g["fixed_buildings_order"]
assert (center["name"],mayor["name"])==("center","mayor")
assert center["front_south_guide_point"][0]-mayor["front_south_guide_point"][0]==105
links=g["gates_visual"]
assert (links["route14_north_east"]["mapid"], links["route14_north_east"]["direction"])==(4059,"north")
assert (links["route15_west_south"]["mapid"], links["route15_west_south"]["direction"])==(4060,"west")
assert r["new_transfers"]==r["new_events"]==0 and r["no_activation"] and not r["playable_or_installed"] and not g["runtime_gates_included"]
b=(Path(sys.argv[1])/"qa/mapid_lab/extended_registry.json").read_bytes()
assert sha1(f"blob {len(b)}\0".encode()+b).hexdigest()==r["blob"]
maps=json.loads(b)["maps"]
for key, num in (("white_forest",4077),("route_14",4059),("route_15",4060)):
    row=maps["unova:bw:"+key]
    assert row["id"]==num and row["owner"]=="unova" and row["state"]=="reserved"
print("UNOVA_WHITE_FOREST_APPROVED_V1_GEOMETRY_QA_OK map=4077 grid=66x68 ponds=3 whole_trees=148 source_only=true new_transfers=0")
print("approved_geometry_sha256=f1c34d113b053f20350daaef455fc3decbca68ed41943b8f5f9892a6165530b4 approved_art_sha256="+w["output_sha256"]["Unova-Floresta-Branca-V1-mapa-32px.png"])
