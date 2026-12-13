from hashlib import sha1,sha256
from pathlib import Path
import json,sys
raw=Path(__file__).with_name("unova-nimbasa-v1-geometry.json").read_bytes()
assert sha256(raw).hexdigest()=="aa755fad0cfeb368f9d3827f1ddb83221033f4d242e49b7d637b69f41231eeaf"
g=json.loads(raw)
assert g["canonical_geometry_sha256"]=="5ca5208704b8117d83cdb386150569cc65c1085b18854a70c82b4d4958a48986"
assert g["output"]["comparison"]=="187d9f3fcb5f17fb231a4525f1bdbc5abd37601344fc0658bb9927920d3ebac7" and g["output"]["art"]=="ba2426be91a00158fc28dd98b2b919156d72681b5d0d7a2453bb2448b239f50d"
p=g["geometry"];h=g["history"];m=p["measurements_guide_px"]
assert g["grid"]==[63,30] and g["native_tile_px"]==[32,32] and len(p["whole_trees"])==32
assert m["whole"]==[629,295] and (m["east_extension_width"],m["park_height"])==(254,132)
assert m["upper_route_axis_y"]<m["lower_park_axis_y"] and m["center_to_station_dx"]==94 and m["gym_to_wheel_dx"]==89
assert m["park_is_not_second_exterior"] and p["BW1_gym_west_of_wheel"] and p["no_new_BW2_gym_or_Pichu"] and p["wheel_is_decorative_without_animation"]
assert [h["nimbasa_city"],h["nimbasa_gym_interior"],h["subway"],h["route4"],h["route5"],h["route16"]]==[4038,4039,4009,4049,4050,4061]
assert h["legacy_route5_west_reserved"]==[0,13] and not h["route16_real_native_transfer_verified"]
assert h["real_warps_created"]==h["runtime_music_changes"]==h["events_created"]==0
def fixed(path,digest):
    b=(Path(sys.argv[1])/path).read_bytes()
    assert sha1(f"blob {len(b)}\0".encode()+b).hexdigest()==digest,path
    return b
maps=json.loads(fixed("qa/mapid_lab/extended_registry.json",h["registry_blob"]))["maps"]
for k,i in (("nimbasa_city",4038),("nimbasa_gym",4039),("battle_subway",4009)):
    assert maps["unova:bw:"+k]["id"]==i and maps["unova:bw:"+k]["state"]=="reserved"
src=fixed("qa/unova_campaign/un05_nimbasa_kanto_layout.py",h["legacy_layout_blob"]).decode()
assert '"route_05_open":False' in src and "SOUTH=(21,37)" in src
print("UNOVA_NIMBASA_APPROVED_V1_GEOMETRY_QA_OK map=4038 preview=63x30 source_only=true new_transfers=0")
print("approved_geometry_sha256=aa755fad0cfeb368f9d3827f1ddb83221033f4d242e49b7d637b69f41231eeaf approved_comparison_sha256="+g["output"]["comparison"])
