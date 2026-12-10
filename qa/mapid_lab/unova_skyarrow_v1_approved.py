from hashlib import sha1, sha256
from pathlib import Path
import json,sys
raw=Path(__file__).with_name("unova-skyarrow-v1-geometry.json").read_bytes()
assert sha256(raw).hexdigest()=="1d6c4494250842ae226e8b202f17f14d3bda85454644e53473ec433e2f984cf8"
g=json.loads(raw)
assert g["version"]=="V1" and g["canonical_geometry_sha256"]=="3f82c08a02b3b97519930a27834a47b5331257eab6407a28d98623bd05e14789"
assert g["output"]["comparison"]=="4e0f8f94d198958b3a48365c3f71ffbc5339a28fec501135ff1f3f8affc325f9" and g["output"]["art"]=="c893358685a8ba5631e7063d2b1262b2e15a08eeab2eeb6ec6e28fb3e9024c6d"
p=g["geometry"];h=g["registry"];old=g["legacy_fixture"]
assert p["grid"]==[43,79] and p["four_tower_footprints_two_pairs"] and len(p["tower_centers"])==4
assert p["opposite_tower_axis_distance"]==270
assert p["north_world_gate_castelia_at"]==[293,42] and p["southwest_world_gate_pinwheel_at"]==[110,691]
assert not p["fixed_playable_passability_emitted"] and not p["native_events_or_music_written"]
assert h["symbol"]=="unova:bw:skyarrow_bridge" and h["id"]==4065 and h["state"]=="reserved"
assert (h["pinwheel"],h["castelia"])==(4044,4010)
assert old["old_kanto_size"]==[52,20] and old["old_pinwheel_threshold"]==[0,9] and old["old_castelia_threshold"]==[51,9]
assert "BlueUnovaCasteliaGate.open?" in old["gate"] and "never move a warp" in old["axes"]
b=(Path(sys.argv[1])/"qa/mapid_lab/extended_registry.json").read_bytes()
assert sha1(f"blob {len(b)}\0".encode()+b).hexdigest()==h["blob"]
entry=json.loads(b)["maps"][h["symbol"]]
assert entry["id"]==4065 and entry["state"]=="reserved" and entry["evidence"]==h["evidence"]
print("UNOVA_SKYARROW_APPROVED_V1_GEOMETRY_QA_OK map=4065 preview=43x79 source_only=true new_transfers=0")
print("approved_geometry_sha256=1d6c4494250842ae226e8b202f17f14d3bda85454644e53473ec433e2f984cf8 approved_comparison_sha256="+g["output"]["comparison"])
