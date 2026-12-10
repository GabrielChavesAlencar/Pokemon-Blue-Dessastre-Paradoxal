from hashlib import sha1, sha256
from pathlib import Path
import json,sys
raw=Path(__file__).with_name("unova-accumula-v1-geometry.json").read_bytes()
assert sha256(raw).hexdigest()=="f6d38374215fb1f5c5c58dc8e6a1473da0a443b5b4dcca59dbde258ed0d8b5d8"
g=json.loads(raw)
assert g["id"]=="unova:bw:accumula_town" and g["version"]=="V1"
assert g["canonical_geometry_sha256"]=="8738297d4416579db6d81ab2a3b59f652f2e4743a0cd68cabc9cc4c519ad4b05"
assert g["outputs"]["comparison"]=="13d01fe3d4b8580423accbaeedc23ca969a9ca3dd2ca04adfc0ebde7369cbcfc" and g["outputs"]["art"]=="91e53b7ce730d17fdaaa255b07b80d709510abfe91827b7c9a2b08cb6938377f"
m=g["measures"];p=g["geometry"];h=g["history"]
assert p["grid"]==[36,34] and len(p["trees_unclipped"])==110
assert len(p["plaza_benches"])==2 and not p["physics_generated"]
assert (m["plaza_grass_width"],m["plaza_grass_height"],m["center_to_plaza_dx"])==(112,114,215)
assert m["crop_width_height"]==[450,430] and m["terrain_water_cells"]==0 and not m["circular_fountain"]
assert h["source_cells"]==[32,23] and h["mapid"]==4005 and h["actor_positions_preserved_in_original_game_files"]
assert h["N_and_Plasma_actors_moved"]==0 and h["no_new_runtime_exit"] and h["source_pond_not_exported_into_illustration"]
e=h["legacy_ports"]
assert [e[k]["to"] for k in ("e1","e2","e3")]==[4004,4006,4047]
assert e["e3"]["guard"]=="BlueUnovaRoute2Passage.unlocked?" and e["e3"]["qa_requires_N_prerequisite_and_victory"]
def original(path, expected):
    b=(Path(sys.argv[1])/path).read_bytes()
    assert sha1(f"blob {len(b)}\0".encode()+b).hexdigest()==expected,path
    return b
reg=json.loads(original("qa/mapid_lab/extended_registry.json",h["registry_blob"]))["maps"][g["id"]]
assert reg["id"]==4005 and reg["state"]=="reserved" and reg["evidence"]==h["registry_evidence"]
src=original("scripts/regions/unova_original_opening.py",h["source_blob"]).decode()
assert "((ROUTE, (29, 5), (28, 5)), (ACCUMULA, (0, 12), (1, 12)))" in src
assert "((ACCUMULA, (24, 8), (24, 9)), (CENTER, (9, 12), (9, 11)))" in src
print("UNOVA_ACCUMULA_APPROVED_V1_GEOMETRY_QA_OK map=4005 preview=36x34 source_only=true new_transfers=0")
print("approved_geometry_sha256=f6d38374215fb1f5c5c58dc8e6a1473da0a443b5b4dcca59dbde258ed0d8b5d8 approved_comparison_sha256="+g["outputs"]["comparison"])
