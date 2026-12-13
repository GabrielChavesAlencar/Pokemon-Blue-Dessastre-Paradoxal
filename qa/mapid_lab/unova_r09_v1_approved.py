from hashlib import sha1, sha256
from pathlib import Path
import json, sys
b=Path(__file__).with_name("unova-r09-v1-geometry.json").read_bytes()
assert sha256(b).hexdigest()=="6891a4a3328dec72a37c8347c10b957908a918ccaf951edfac02a1acf2b37c56"
g=json.loads(b)
assert g["map_id"]==4054 and g["version"]=="V1" and g["visual_only"]
assert g["draft_grid"]==[61,40] and g["raster_tile_size"]==32 and g["ratio_drift"]<0.015
assert g["reference_was_only_used_for_comparison"]
assert g["geometry_sha256"]=="58a86faa48bbe02c80cac4801c89b09e4ca72209334c4ee4f082a9cac9e2ddaa"
assert g["files"]["full"]["sha256"]=="7b9e4f3ebaa3299840ffa506918e6c0439eaecde72f13ec4827acb9114dfde01"
art=g["art_measurements"]
l=art["visible_landmarks"]
assert len(art["whole_trees"])==262 and all(t["visual_only"] for t in l.values())
assert l["Mall"]["door"]==[369,182] and len(l["Mall"]["vending_xy"])==2
assert l["Tubeline"]["visual_landing"][0]<l["Mall"]["door"][0]<l["Opelucid"]["visual_threshold"][0]
assert l["Cave"]["reserved_map"]==4013 and len(l["Cave"]["two_east_stair_sections"])==2 and l["Cave"]["no_assumed_native_map_event"]
a=g["native_anchors_and_limits"]
assert a["neutral_legacy_dims"]==[40,27] and not a["layout_portals"]
assert a["temporary_maps"]==[4041,4053,4054,4068] and a["scratch_saves"]==0
assert a["Tubeline"]["route_e1"]==[0,13] and a["Opelucid"]["route_e2"]==[39,13]
assert {"mall","cave 4013","Route 10","campaign","release"}<=set(a["native_QA_did_not_mount"])
texts=[]
for p,sig in zip(["un07_composed_tubeline_opelucid_native.py","un07_composed_tubeline_opelucid_native.rb","un07_tubeline_route9_neutral_layout.py"],["89590d7cce633aa09f32d815005004ee7ead9110","c00705f1dbbd50977b07a63540eeeb60c4cc5974","b6864385eff7524e28f911bc4a09b1f9d7bb9c81"],strict=True):
    f=(Path(sys.argv[1])/"qa/unova_campaign"/p).read_bytes()
    assert sha1(f"blob {len(f)}\0".encode()+f).hexdigest()==sig,p
    texts.append(f.decode())
binder,ruby,layout=texts
assert 'mount(route9,2,(39,13),4041,(1,18)' in binder
assert 'OPELUCID_ARRIVED_FROM_ROUTE9' in ruby and 'TUBELINE_GHETSIS_AFTER_CUSTODY' in ruby
assert '"opelucid_open":False' in layout
print("UNOVA_R09_APPROVED_V1_GEOMETRY_QA_OK map=4054 preview=61x40 source_only=true new_transfers=0")
print("approved_geometry_sha256=6891a4a3328dec72a37c8347c10b957908a918ccaf951edfac02a1acf2b37c56 approved_comparison_sha256="+g["files"]["full"]["sha256"])
