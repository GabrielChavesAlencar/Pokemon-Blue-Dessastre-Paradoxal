import sys,json
from pathlib import Path
from hashlib import sha1,sha256
b=Path(__file__).with_name("unova-lacunosa-town-v1-geometry.json").read_bytes()
assert sha256(b).hexdigest()=="6a7cfbb5f295359a25c65a0b5c5f47e8b7aebe358f3ee4bf2bbc9068e3692f06"
g=json.loads(b); a=g["geometry"]; h=g["registry"]; m=a["measurements_in_source_pixels"]
assert g["preview"]=="Lacunosa V1 • BW1" and g["native_grid"]==[56,53,32]
assert g["native_size"]==[1792,1696] and g["uniform_factor"]==4 and g["primary_reference_frame"]==[0,0,428,394]
assert g["canonical_sha256_before_field"]=="ec3724406982e5819b15fb49fd02ce0fad5795360fbf60aecc01d16142e315ab"
f=g["files"]
assert f["Unova-Lacunosa-V1-mapa-32px.png"]=="00879006c4d986bd630b1f73455e43d34f56a55d6d5edece1fb6c2bb43fb53b0"
assert len(a["buildings"])==8 and m["NE_masonry_width"]==119 and m["east_stair_vertical_run"]==86
x1,y1,x2,y2=a["center_ref_rect_guide"]
assert [x2-x1,y2-y1]==m["center_width_height"]==[80,70]
assert a["center_v1_exact_door_guide"]==[(x1+x2)//2,y2]==[267,299]
assert g["tiles"]["center_atlas_crop_native"]==[4,15728,220,16000]
assert g["tiles"]["center_expanded_with_authored_native_panel_repeats_no_resampling"]
assert h["neighbors"]=={"east":4058,"west":4057}
assert all(g["scope"][k] for k in ("preview_only","no_city_runtime","no_new_doors","no_healing_or_Pokemart_enabled"))
reg=(Path(sys.argv[1])/"qa/mapid_lab/extended_registry.json").read_bytes()
assert sha1(f"blob {len(reg)}\0".encode()+reg).hexdigest()==h["blob"]
maps=json.loads(reg)["maps"]
assert maps[h["key"]]["id"]==4027 and maps[h["key"]]["state"]=="reserved" and maps[h["key"]]["evidence"]==h["evidence"]
assert [maps["unova:bw:route_"+str(n)]["id"] for n in (12,13)]==[4057,4058]
print("UNOVA_LACUNOSA_TOWN_APPROVED_V1_GEOMETRY_QA_OK map=4027 grid=56x53 houses=8 source_only=true new_transfers=0")
print("approved_geometry_sha256=6a7cfbb5f295359a25c65a0b5c5f47e8b7aebe358f3ee4bf2bbc9068e3692f06 approved_art_sha256="+f["Unova-Lacunosa-V1-mapa-32px.png"])
