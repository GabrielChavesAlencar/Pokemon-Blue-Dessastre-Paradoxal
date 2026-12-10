import sys,json
from pathlib import Path
from hashlib import sha1,sha256
b=Path(__file__).with_name("unova-village-bridge-v1-geometry.json").read_bytes()
assert sha256(b).hexdigest()=="1468fd0b47fed49d1b578e87838b46d06714a04ace04ce8b9f6dbc757a461737"
g=json.loads(b); a=g["geometry"]; h=g["registry"]; m=a["measurements_primary_guide_px_approx"]
assert g["preview"]=="Ponte da Vila V1 • BW1" and g["native_grid"]==[72,34,32]
assert g["native_size"]==[2304,1088] and g["equal_integer_scale_from_primary_guide"]==3
assert g["canonical_sha256_before_field"]=="3bf020bed6ecb4358de1d22e07164f71b0b986ddd5398dc39b416016182268c7"
f=g["files"]
assert f["Unova-Ponte-da-Vila-V1-mapa-32px.png"]=="382af4fcd922a2ca0f1d51dee1a0e61271134c6fdb2c1a341a0edfc63a2163fc"
assert len(a["upper_house_drawings"])==m["upper_house_count"]==12 and len(a["arch_spans"])==2
assert len(a["deck_stair_bands_visual_only"])==6 and m["deck_len"]==631 and m["pedestal_width"]==67
assert m["river_visible_width_north"]==191 and a["restaurant_vehicle"] and a["original_north_islet"]
assert h["neighbor_W"]==4056 and h["neighbor_E"]==4057
assert all(g["scope"][k] for k in ("no_hidden_singer_room","no_install_or_native_activation","no_sequel_sports","no_urban_interiors"))
assert not any(g["scope"][k] for k in ("new_battle_or_items","new_music_or_effects","new_runtime_warps"))
reg=(Path(sys.argv[1])/"qa/mapid_lab/extended_registry.json").read_bytes()
assert sha1(f"blob {len(reg)}\0".encode()+reg).hexdigest()==h["blob"]
maps=json.loads(reg)["maps"]
assert maps[h["key"]]["id"]==4075 and maps[h["key"]]["state"]=="reserved" and maps[h["key"]]["evidence"]==h["evidence"]
assert [maps["unova:bw:route_"+str(n)]["id"] for n in (11,12)]==[4056,4057]
print("UNOVA_VILLAGE_BRIDGE_APPROVED_V1_GEOMETRY_QA_OK map=4075 grid=72x34 houses=12 arches=2 source_only=true new_transfers=0")
print("approved_geometry_sha256=1468fd0b47fed49d1b578e87838b46d06714a04ace04ce8b9f6dbc757a461737 approved_art_sha256="+f["Unova-Ponte-da-Vila-V1-mapa-32px.png"])
