from hashlib import sha1, sha256
from pathlib import Path
import json, sys
here=Path(__file__).parent
def exact(file,sig):
    b=(here/file).read_bytes()
    assert sha256(b).hexdigest()==sig,file
    return json.loads(b)
v=exact("unova-r08-v1-provenance.json","82014776da93324f803bb98dc4a9ee2f7ae1d3bbf9339cd10acf9f81f1e4654e")
g=exact("unova-r08-v2-geometry.json","cdba0b5185b94e51f4fe7cc439f4132e76419b17934b9e7fb9affbd4b10b2c11")
assert g["map_id"]==v["map_id"]==4053 and g["version"]=="V2"
assert g["visual_only"] and g["art_grid"]==v["art_grid"]==[73,31] and g["art_tile_size"]==v["art_tile_size"]==32
assert g["uniform_coordinate_scale"]==v["uniform_coordinate_scale"] and g["art_ratio_drift"]<0.005
assert g["files"]["full"]["sha256"]=="c33521e9906915aa296e136d582091449764b71fc209082259875b3aed6df4d9" and g["geometry_sha256"]=="8f2d5319fe562c939af60a1830dee8c28cbb2562d0f9add0b11520ebebda64e7"
assert g["shoreline_stones"]==v["shoreline_stones"]
m=g["measurements"]
assert m["v2_south_throat"]==m["reference_south_throat"]==[241,297] and m["v1_south_throat"]==[215,302]
assert m["v2_visual_west_ridge"][1]-m["v2_visual_west_ridge"][0]==11
assert m["v2_west_pool_band"]==m["reference_west_pool_band"] and m["v2_east_apron"]==[618,178,701,296]
assert m["control_points"]["V2"]==m["control_points"]["BW1"]!=m["control_points"]["V1"]
assert m["reference_space_landmark_distances"]["V2"]==m["reference_space_landmark_distances"]["BW1"]
a=g["native_anchors_and_limits"]
assert g["native_contract_matches_V1_byte_content"] and a==v["native_anchors_and_limits"]
assert a["sides_in_staged_layout_open"]==0 and not a["ready_to_play"] and a["weather_ice_Surf_no_change"]
assert a["Moor"]["closed"] and a["Moor"]["edge"]==[24,0]
assert a["Icirrus"]["only_mounted"]==[4024,4053] and a["Tubeline"]["only_mounted"]==[4053,4054,4068]
files=[]
for f,sig in zip(["un07_route8_neutral_layout.py","un07_route8_neutral_entry_native.rb","un07_tubeline_route9_native_doors.rb"],["6046279e04afb0e8a37f756fd76665a832c7a3bd","ce86579895649fed66f5e2f69fd1ac8a3b6ea09c","9e0eec1c5056e5fd73ef71473faaa000b662bb93"],strict=True):
    b=(Path(sys.argv[1])/"qa/unova_campaign"/f).read_bytes()
    assert sha1(f"blob {len(b)}\0".encode()+b).hexdigest()==sig, f
    files.append(b.decode())
layout,icirrus,tubeline=files
assert '("route_08",4053),("moor_of_icirrus",4034)' in layout
assert 'ICIRRUS_ARRIVED_FROM_TWIST' in icirrus and '"threshold"=>[0,15],"destination"=>4024' in icirrus
assert 'UNOVA_BW1_NEUTRAL_STONE_CUSTODY' in tubeline and 'include?("FREEZE")' in tubeline and '[4053,1,[43,15],4068,[1,13]]' in tubeline
print("UNOVA_R08_APPROVED_V2_GEOMETRY_QA_OK map=4053 preview=73x31 same_native_contract=true new_transfers=0 source_only=true")
print("approved_geometry_sha256=cdba0b5185b94e51f4fe7cc439f4132e76419b17934b9e7fb9affbd4b10b2c11 approved_comparison_sha256="+g["files"]["full"]["sha256"])
