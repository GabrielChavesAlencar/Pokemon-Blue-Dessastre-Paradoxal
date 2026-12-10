from hashlib import sha1, sha256
from pathlib import Path
import json,sys
raw=Path(__file__).with_name("unova-relic-exterior-v1-geometry.json").read_bytes()
assert sha256(raw).hexdigest()=="6f73a27d27a1a892ec4e4d66598352eff48a76a26250fbd246a7d563a49ba4c9"
g=json.loads(raw)
assert g["version"]=="V1" and g["canonical_geometry_sha256"]=="0c719adbc07f4d60f0f417ba1daeec4bae97f5e2a6243487589a539ec22e395d"
assert g["outputs"]["comparison"]=="e6ce7b5bdafa22a9a7d5bf6b59ea1cbd7ff842d8a9b978387c2574f7ac249e47" and g["outputs"]["art"]=="e11c021b085329c6d92dcfc35ff436d52f03a055c21cd06bf81cf3d033ca4ec5"
p=g["geometry"]; h=g["history"]; a=g["parent"]
assert p["grid"]==[37,15] and p["tile_size"]==[32,32] and p["art_scale"]==[1,1]
assert a["desert_resort"]==4016 and a["approved_parent_sha256"]=="2ada0df5ff680265573c4a0f0a5638838d38e4b8c5287b8e8f9fe5a24d67042e"
assert a["geometry_canon"]=="ce9da4d92a40076d9059f921920a30b5c51b33ce1f2998ce3f23fb7ab460f3e3" and a["parent_terrain_identical_outside_local_masks"]
assert p["old_anchors_unchanged"] and p["northern_coastline_and_dunes_unchanged"]
assert len(p["five_statues"])==5 and len(p["permitted_edit_masks_guide"])==7 and p["changed_pixels"]==19520
assert p["tower_anchor"][0]<p["low_entrance_anchor"][0] and p["approach_from_south"]
assert h["relic_castle_complex_reserved"]==4046 and not h["separate_exterior_id_observed"]
assert h["west_only_exit_in_BW1"] and h["east_regular_entrance_in_BW1"]
assert h["new_portals"]==h["new_events"]==0 and h["does_not_open_routes"]
b=(Path(sys.argv[1])/"qa/mapid_lab/extended_registry.json").read_bytes()
assert sha1(f"blob {len(b)}\0".encode()+b).hexdigest()==h["registry_blob"]
reg=json.loads(b)["maps"]
for k,i in (("desert_resort",4016),("relic_castle",4046)):
    assert reg["unova:bw:"+k]["id"]==i and reg["unova:bw:"+k]["state"]=="reserved"
print("UNOVA_RELIC_EXTERIOR_APPROVED_V1_GEOMETRY_QA_OK complex=4046 preview=37x15 source_only=true new_transfers=0")
print("approved_geometry_sha256=6f73a27d27a1a892ec4e4d66598352eff48a76a26250fbd246a7d563a49ba4c9 approved_comparison_sha256="+g["outputs"]["comparison"])
