import sys,json
from pathlib import Path
from hashlib import sha1,sha256
b=Path(__file__).with_name("unova-undella-town-v1-geometry.json").read_bytes()
assert sha256(b).hexdigest()=="de0fbda7da9c3bd5dace930da9f6cd1e38534eb2fdab5e16a6fdf01515fe66a6"
g=json.loads(b); a=g["geometry"]; h=g["registry"]; m=a["reference_domain_measurements_only"]
assert g["preview"]=="Undella Town V1 • BW1" and g["native_grid"]==[93,48,32]
assert g["native_size"]==[2976,1536] and g["uniform_scale"]==4
assert g["canonical_sha256_before_field"]=="d28c4d983fee79c01dcede76b4ca487760ede55b5050e1a5f794e88894caac42"
f=g["files"]
assert f["Unova-Undella-V1-mapa-32px.png"]=="5deca21414db5273650224cbb2034002370a2a945c0cb99c7f8df0cd1ee05c76"
assert len(a["three_villas"])==3 and a["three_villas"][-1][0]=="villa_Caitlin_Cynthia"
assert a["center_original_door_axis"]==[664.5,196] and len(a["rocks_offshore"])==6
assert m["inlet_horizontal_span"]==518 and m["mansion_visual_width"]==179 and m["north_gatewidth"]==56
assert h["neighbors"]=={"R13_north":4058,"R14_south":4059,"bay_east_only_cenographic":4070}
assert not g["historical_only"]["bay_active_warp"]
s=g["scope"]
assert s["visual_only"] and s["no_sequel_additions"] and not any(s[k] for k in ("center_healing_enabled","cynthia_event_enabled","new_live_warps","new_npcs_or_battles"))
reg=(Path(sys.argv[1])/"qa/mapid_lab/extended_registry.json").read_bytes()
assert sha1(f"blob {len(reg)}\0".encode()+reg).hexdigest()==h["blob"]
mp=json.loads(reg)["maps"]
assert mp[h["key"]]["id"]==4071 and mp[h["key"]]["state"]=="reserved" and mp[h["key"]]["evidence"]==h["evidence"]
assert mp["unova:bw:undella_bay"]["id"]==4070
print("UNOVA_UNDELLA_TOWN_APPROVED_V1_GEOMETRY_QA_OK map=4071 grid=93x48 villas=3 source_only=true new_transfers=0")
print("approved_geometry_sha256=de0fbda7da9c3bd5dace930da9f6cd1e38534eb2fdab5e16a6fdf01515fe66a6 approved_art_sha256="+f["Unova-Undella-V1-mapa-32px.png"])
