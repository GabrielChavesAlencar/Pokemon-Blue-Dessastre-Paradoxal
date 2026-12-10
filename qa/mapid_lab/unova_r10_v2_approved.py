from hashlib import sha1, sha256
from pathlib import Path
import json, sys
here=Path(__file__).parent
def exact(file,sig):
    b=(here/file).read_bytes()
    assert sha256(b).hexdigest()==sig,file
    return json.loads(b)
v=exact("unova-r10-v1-provenance.json","927d1e898977e52c7dc260050285f16bad7672da882f909fc6d23bab7eae62a2")
g=exact("unova-r10-v2-geometry.json","6c969bf09d65b2614ea93513dec64acf79e35de20c1f70c46253ba2a30028b25")
assert g["map_id"]==v["map_id"]==4055 and g["version"]=="V2" and g["visual_only"]
assert g["art_grid"]==v["art_grid"]==[78,28] and g["tile_px"]==v["tile_px"]==32
assert g["uniform_scale"]==v["uniform_scale"] and g["aspect_ratio_drift_vs_reference"]<0.005
assert g["original_in_BW1_not_B2W2"]
assert g["files"]["full"]["sha256"]=="2e8535fe02ec2f6af9c7fb324807c7dbad0c32a98316f3d74547ec2b425d0837" and g["geometry_sha256"]=="97811e6835d02a3182c25aeb2c7430b648566e94b511be6534b17bb35679211c"
assert g["V1_art_sha256"]==v["files"]["art"]["sha256"]
p=g["proportion_measurements"]
assert p["V2_first_stair_width"]==p["first_stair_reference_width"]==47 and p["V1_first_stair_width"]==53
assert p["V2_gate_landing_width"]==p["reference_gate_landing_width_approx"]==72
assert p["V2_short_bridge_bbox"]==p["reference_short_bridge_bbox"] and p["V2_long_bridge_bbox"]==p["reference_long_bridge_bbox"]
def width(m): return m[1]-m[0]
assert width(p["V1_river_at_row_248"])==54 and width(p["V2_river_at_row_248"])==22
assert abs(width(p["V2_river_at_row_248"])-width(p["reference_river_at_row_248"]))==1
assert p["drawn_southeast_cutout"]==[523,235,784,311]
a=g["historical_QA_contract"]
assert a==v["historical_QA_contract"] and g["native_contract_exactly_equals_V1"] and a["new_native_maps_or_flags"]==0 and a["actual_installed_release_not_proven"]
assert a["base_candidate_dims"]==[48,36] and a["composition"]["expanded_route_and_annex_dims"]==[59,49]
assert a["composition"]["only_mounted"]==[4045,4055,4074] and a["Opelucid"]["only_mounted"]==[4041,4042,4055]
files=[]
for p,sig in zip(["un07_composed_route10_victory_league_native.py","un07_composed_route10_victory_league_native.rb","un07_route10_neutral_layout.py","un07_composed_iris_juniper_route10_native.py"],["23d482b0d6073333b485890c620923b9b6e2b917","9a098e302612853c149e2c682e5b2b2d89066a34","2d3fda4db3e1f5b31156c829457e982721a7713e","753307759f4f42e6d578aea04fb560e831a73d0a"],strict=True):
    b=(Path(sys.argv[1])/"qa/unova_campaign"/p).read_bytes()
    assert sha1(f"blob {len(b)}\0".encode()+b).hexdigest()==sig,p
    files.append(b.decode())
native,guard,layout,iris=files
assert 'warp=(4055,54,44)' in native and '"destination"=>4074,"arrival"=>[8,44]' in guard
assert '("route_10",4055)' in layout and a["Opelucid"]["guard"] in iris
print("UNOVA_R10_APPROVED_V2_GEOMETRY_QA_OK map=4055 preview=78x28 same_native_contract=true source_only=true new_transfers=0")
print("approved_geometry_sha256=6c969bf09d65b2614ea93513dec64acf79e35de20c1f70c46253ba2a30028b25 approved_comparison_sha256="+g["files"]["full"]["sha256"])
