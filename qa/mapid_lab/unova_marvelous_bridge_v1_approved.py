import sys,json
from pathlib import Path
from hashlib import sha1,sha256
b=Path(__file__).with_name("unova-marvelous-bridge-v1-geometry.json").read_bytes()
assert sha256(b).hexdigest()=="4318128dd82bac0ac2580fcab8fda729dd925aad44b88e20c4defcd2636ff74e"
g=json.loads(b); r=g["contract"]; m=g["measures_source_px"]; a=g["geometry"]; f=g["files"]
assert g["title"]=="Ponte Marvelous V1" and g["native_grid_tiles"]==[100,12]
assert g["square_native_asset_px"]==[32,32] and g["raw_RGBA_px"]==[3200,384] and g["uniform_projection"]==2.5
assert g["reference_crops"]["stitched_size"]==[1272,150] and g["reference_crops"]["stitch_at_x"]==636
assert m["deck_span"]==[1078,56] and m["cabins_axis_distance"]==1158
assert [x["cx"] for x in a["arch_pairs"]]==m["main_arch_centers_x"]==[290,635,960]
assert a["visible_cabins_center"]=={"R15_E":[1215,38],"R16_W":[57,38]}
assert r["east_route15"]==4060 and r["west_route16"]==4061
assert not any(r[k] for k in ("installed","active_native_gate","new_events","new_warps","runtime_receivers_proven"))
assert f["Unova-Ponte-Marvelous-V1-mapa-32px.png"]=="193eeedb6a6efd81b05b06fec5a8039891cac67f83d7cea899f42d64aeae4626"
reg=(Path(sys.argv[1])/"qa/mapid_lab/extended_registry.json").read_bytes()
assert sha1(f"blob {len(reg)}\0".encode()+reg).hexdigest()==r["registry_blob"]
maps=json.loads(reg)["maps"]
assert maps[r["key"]]["id"]==4030 and maps[r["key"]]["state"]=="reserved" and maps[r["key"]]["evidence"]==r["evidence"]
assert [maps["unova:bw:route_"+str(n)]["id"] for n in (15,16)]==[4060,4061]
print("UNOVA_MARVELOUS_BRIDGE_APPROVED_V1_GEOMETRY_QA_OK map=4030 grid=100x12 arch_pairs=3 source_only=true new_transfers=0")
print("approved_geometry_sha256=4318128dd82bac0ac2580fcab8fda729dd925aad44b88e20c4defcd2636ff74e approved_art_sha256="+f["Unova-Ponte-Marvelous-V1-mapa-32px.png"])
