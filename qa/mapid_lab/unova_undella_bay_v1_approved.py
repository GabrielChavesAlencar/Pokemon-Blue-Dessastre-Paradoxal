import sys,json
from pathlib import Path
from hashlib import sha1,sha256
b=Path(__file__).with_name("unova-undella-bay-v1-geometry.json").read_bytes()
assert sha256(b).hexdigest()=="868ec67cfc7389c3ac88905e9482c143cf1bd020b87e2299edd5639682f043fd"
g=json.loads(b); h=g["registry"]; m=g["guide_metrics"]; a=g["hashes"]
assert g["title"]=="Baía de Undella V1" and g["grid"]==[70,45] and g["tile_px"]==[32,32]
assert g["raw_rgba_map_px"]==[2240,1440] and g["projection_uniform_factor"]==3.25
assert a["Unova-Baia-de-Undella-V1-mapa-32px.png"]=="adbe5210e366c01134cbd8cef767feae058a764dc3031ac223459f07f5943543"
assert a["Unova-Baia-de-Undella-V1-original-e-previa.png"]=="e95a9da178139dc613bc46159917daa5fc2b809d5f9271bc9e83121e4fe1ff53"
assert set(g["dive_shape_guided_visual_only"])==set(m["pools_bbox"])=={"A_SO","B_E","C_N","D_O"}
for x,y,X,Y in m["pools_bbox"].values():
    assert x<X and y<Y
assert len(g["islets_guide_position"])==5 and m["cross_NE_bbox"]==[604,74,713,184]
assert m["shoal_SW_bbox"]==[219,289,335,391] and g["not_installed"]
assert not any(h[k] for k in ("Surf_Dive_enabled_here","abyssal_ruins_interior","gameplay_changed","new_events","new_transfers","seaside_cave_BW2"))
assert "West by water only" in h["town_4071"]
reg=(Path(sys.argv[1])/"qa/mapid_lab/extended_registry.json").read_bytes()
assert sha1(f"blob {len(reg)}\0".encode()+reg).hexdigest()==h["blob"]
maps=json.loads(reg)["maps"]
assert maps[h["key"]]["id"]==4070 and maps[h["key"]]["state"]=="reserved" and maps[h["key"]]["evidence"]==h["evidence"]
assert maps["unova:bw:undella_town"]["id"]==4071
print("UNOVA_UNDELLA_BAY_APPROVED_V1_GEOMETRY_QA_OK map=4070 grid=70x45 pools=4 source_only=true new_transfers=0")
print("approved_geometry_sha256=868ec67cfc7389c3ac88905e9482c143cf1bd020b87e2299edd5639682f043fd approved_art_sha256="+a["Unova-Baia-de-Undella-V1-mapa-32px.png"])
