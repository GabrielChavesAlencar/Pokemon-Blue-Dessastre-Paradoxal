from hashlib import sha1, sha256
from pathlib import Path
import json,sys
raw=Path(__file__).with_name("unova-pinwheel-exterior-v1-geometry.json").read_bytes()
assert sha256(raw).hexdigest()=="f291a5981b3295d5e43efcc384a430fcab142a639c49d2543e0aec4466011b70"
g=json.loads(raw)
assert g["id"]=="unova:bw:pinwheel_forest" and g["version"]=="V1" and g["sector"]=="exterior only"
assert g["canonical_geometry_sha256"]=="ef1b1d522b8ec9d35f4aa0e54b09167c551b107286c0eb768305781bcf7e838b"
assert g["outputs"]["comparison"]=="e95838304e305c0661b3f9f3dc889b46f9b627690a6bd3c0e660b41f2772dd73" and g["outputs"]["art"]=="32b26fc7c3486190e6b94fc67429a3b924bd6682f6029f0db48f83c4d89849f9"
m=g["measurements"];p=g["geometry"];h=g["history"]
assert p["grid"]==[44,45] and len(p["trees_whole"])==434
assert m["L_frame"]==[306,316] and m["upper_width"]==162 and m["forest_interior_not_in_render"]
assert m["inner_west_graphic"][0]<m["road_east_axis"][0] and m["challenge_east_of_large_pool_dx"]==168
assert [x["ascent"] for x in p["flights"].values()]==["SW to NE"]*2
assert not p["challenge_rock"]["rock_interaction_authored"]
assert h["mapid"]==4044 and h["separate_interior_registered_id"] is None and h["only_outer_art"]
assert h["registered_exterior_and_interior_legacy_fixture_single_id"]
assert h["new_events"]==h["new_runtime_port"]==h["passability_cells_generated"]==0
assert h["east_nacrene_port"]["forest_e1_threshold"]==[47,29] and h["east_nacrene_port"]["outside_does_not_require_basic"]
assert h["inner_qa_local_lock"]["source_function"]=="BlueUnovaPinwheelGate.open?"
def fixed(path,sig):
    b=(Path(sys.argv[1])/path).read_bytes()
    assert sha1(f"blob {len(b)}\0".encode()+b).hexdigest()==sig,path
    return b
reg=json.loads(fixed("qa/mapid_lab/extended_registry.json","0c29d14bc07f8784ca8d1ba6d25fbb6d346a3b11"))["maps"][g["id"]]
assert reg["id"]==4044 and reg["state"]=="reserved" and reg["evidence"]==h["evidence"]
src=fixed("qa/unova_campaign/un04_pinwheel_kanto_layout.py",h["source_layout_blob"]).decode()
assert "W,H=48,38" in src and "E=(47,29)" in src and "OUTER_STOP=(29,29)" in src
print("UNOVA_PINWHEEL_EXTERIOR_APPROVED_V1_GEOMETRY_QA_OK map=4044 preview=44x45 source_only=true new_transfers=0")
print("approved_geometry_sha256=f291a5981b3295d5e43efcc384a430fcab142a639c49d2543e0aec4466011b70 approved_comparison_sha256="+g["outputs"]["comparison"])
