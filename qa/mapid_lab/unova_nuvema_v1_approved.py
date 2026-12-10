from hashlib import sha1, sha256
from pathlib import Path
import json,sys
raw=Path(__file__).with_name("unova-nuvema-v1-geometry.json").read_bytes()
assert sha256(raw).hexdigest()=="790892aa71ddd1dea395a38554f370d282d594457324f5302e1a9e82d50a8110"
g=json.loads(raw)
assert g["id"]=="unova:bw:nuvema_town" and g["version"]=="V1"
assert g["canonical_geometry_sha256"]=="f1841397115ff2808f6bdea71eef2dcdbbf7fc1c5a70848fe4f74ae9898ca0e9"
assert g["outputs"]["comparison"]=="f733132c4c56e5ece03cbb322cb133bd6462a7c871938e8c90a146d3e322d6c1" and g["outputs"]["artifact"]=="7881384415358aaf5ed9c8927322772c849f3a79941c0f38bf30781d0a3016de"
m=g["measures"];p=g["geometry"];h=g["history"]
assert p["size_grid"]==[28,34] and p["size_native_px"]==[896,1088] and len(p["complete_trees"])==57
assert m["full_reference"]==[448,544] and m["row_house_centers_dx"]==202 and m["row_house_doors_dy"]==0
assert (m["player_to_southern_row_dy"],m["lab_to_player_dx"],m["lab_to_player_dy"])==(135,94,116)
assert m["north_route_axis_ref_x"]==345 and m["coast_runs_below_all_3_houses_and_is_not_surf_exit"]
assert h["mapid"]==4002 and h["source_map_size"]==[30,23] and h["physical_starter_in_bedroom_map4000_unchanged"]
assert h["new_runtime_warps"]==h["new_events"]==0 and h["does_not_open_coast"]
door=h["source_doors"][2]
assert door["source_threshold"]==[29,16] and door["reverse_threshold"]==[0,18]
assert door["reference_axis"]=="north" and door["legacy_axis"]=="east" and door["no_runtime_remap"]
def original(path, expected):
    b=(Path(sys.argv[1])/path).read_bytes()
    assert sha1(f"blob {len(b)}\0".encode()+b).hexdigest()==expected,path
    return b
reg=json.loads(original("qa/mapid_lab/extended_registry.json","0c29d14bc07f8784ca8d1ba6d25fbb6d346a3b11"))["maps"][g["id"]]
assert reg["id"]==4002 and reg["state"]=="reserved" and reg["evidence"]==h["evidence"]
src=original("scripts/regions/unova_original_opening.py","46e03c5cc48998d2c7c1e683eee064038c70ab9d").decode()
assert "((NUVEMA, (29, 16), (28, 16)), (ROUTE, (0, 18), (1, 18)))" in src and "def bedroom():" in src
print("UNOVA_NUVEMA_APPROVED_V1_GEOMETRY_QA_OK map=4002 preview=28x34 source_only=true new_transfers=0")
print("approved_geometry_sha256=790892aa71ddd1dea395a38554f370d282d594457324f5302e1a9e82d50a8110 approved_comparison_sha256="+g["outputs"]["comparison"])
