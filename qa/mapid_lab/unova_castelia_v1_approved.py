from hashlib import sha1, sha256
from pathlib import Path
import json,sys
raw=Path(__file__).with_name("unova-castelia-v1-geometry.json").read_bytes()
assert sha256(raw).hexdigest()=="3718cc1643c869aeebb2eb77bab118b72722ed5a8cfdad9cca7f4b78c4cd52d3"
g=json.loads(raw)
assert g["version"]=="V1" and g["canonical_geometry_sha256"]=="dadcf7f744393b8be25305a518ebf0ddc3a68c35819146bbbf091faf7f33a37c"
assert g["result"]["comparison"]=="af1131819afee91eb4b40a171ca4eab424a71f7fa8abbd723d19cc65b809542b" and g["result"]["art"]=="de4adff0af63568388db31019129df391b25aa0a6259d4ad152098eba162bcc5"
p=g["geometry"];h=g["history"];m=p["measurements_guide_px"];l=p["visual_landmarks_not_runtime_coords"]
assert p["preview_grid_tiles"]==[74,66] and p["map_render_scale_xy"]==[3.2,3.2] and g["tile_native_square"]==[32,32]
assert list(p["cais"])==["Liberty","Unity","Prime","Cruise Dock","Thumb"] and p["distinct_lawful_piers"]==5
assert p["no_BW2_sewer_entrance"] and m["counts_as_one_exterior"] and len(p["radials"])==5
assert l["skyarrow_east"][1]<l["thumb"][1] and l["route4_north"][1]<l["plaza"][1]
assert l["gym"][0]<l["pokemon_center"][0] and l["hideout_opposite"][0]<l["plaza"][0]
assert h["castelia_city"]==4010 and h["gym_separate"]==4011 and h["bridge"]==4065 and h["route4_reserved_visual_north"]==4049
assert h["real_warps_created"]==h["actual_events_created"]==0 and not h["access_changed"]
assert h["legacy_skyarrow_e4_threshold"]==[47,10] and h["route4_stays_closed_in_composed_fixture"]
def fixed(path,sig):
    b=(Path(sys.argv[1])/path).read_bytes()
    assert sha1(f"blob {len(b)}\0".encode()+b).hexdigest()==sig,path
    return b
maps=json.loads(fixed("qa/mapid_lab/extended_registry.json",h["registry"]))["maps"]
assert maps["unova:bw:castelia_city"]["id"]==4010 and maps["unova:bw:castelia_city"]["state"]=="reserved"
assert maps["unova:bw:castelia_gym"]["id"]==4011
src=fixed("qa/unova_campaign/un04_castelia_kanto_layout.py",h["legacy_layout_blob"]).decode()
assert "47,10" in src.replace(" ","")
print("UNOVA_CASTELIA_APPROVED_V1_GEOMETRY_QA_OK map=4010 preview=74x66 piers=5 source_only=true new_transfers=0")
print("approved_geometry_sha256=3718cc1643c869aeebb2eb77bab118b72722ed5a8cfdad9cca7f4b78c4cd52d3 approved_comparison_sha256="+g["result"]["comparison"])
