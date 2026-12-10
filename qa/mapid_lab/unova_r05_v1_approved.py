from hashlib import sha256, sha1
from pathlib import Path
import json, sys

raw = Path(__file__).with_name("unova-r05-v1-geometry.json").read_bytes()
assert sha256(raw).hexdigest() == "fbc157dcf6fb340e304d413eadc26ade50c558ddfecd279ecec9ccc07c216f01", "approved geometry mismatch"
g = json.loads(raw)
assert g["mapid"] == 4050 and g["native_QA_size"] == [40,26] and g["preview_size"] == [68,34]
assert g["canonical_geometry_sha256"] == "6f394bdf82b3679fcd45b508c5502ada55857d3ffabc9860499b9bb3b2aa57b3"
assert g["output_sha256"] == {"details":"fe7494b93fa6c1aa5bc387c19ae596380f8a1dcbd286ffb6fb73b61fa3272c90","full":"67d4a2992b295c4d7babce228cc3186f9f2447e0e6390bfee95b96fcf9c7733a","map":"23b1bc11674fb205e7a429b8781fc92e36f6dbe191ba3c05b90ce1bb8f275e19"}
s=g["shape"]
assert g["visual_only"] and s["actual_collision_or_gates_not_changed"]
assert s["added_events"] == s["added_transfers"] == 0 and not s["painted_Grotto"]
assert s["bridge_art"]["exterior_spur_only"] and s["bridge_art"]["guarded_transfer_does_not_change"]
assert g["sources"]["native_grid_px"] == [32,32] and g["sources"]["guide_pixels_only_in_comparison"]
assert not g["sources"]["higher_res_sequel_pixels_in_draft_or_comparison"]
assert s["bridge_art"]["preview_threshold"][0] < min(p[0] for p in s["dark_grass"])
assert len(s["tall_grass"]) == 3 and len(s["dark_grass"]) > 3
assert max(p[0] for p in s["water"]) < min(p[0] for p in s["dark_grass"])
assert s["trailer_shape_bounds"][0] > 40 and s["east_apron"][0] > s["trailer_shape_bounds"][2]
trees = s["tree_origins_64x96"]
assert len(trees) == s["tree_count"] == len({(x,y) for x,y,_ in trees}) == 188
assert all(0<=x<=66 and 0<=y<=31 and tile in (2,4) for x,y,tile in trees)
a=g["anchor"]
assert a["west"]["bridge"] == 4020 and a["bridge_destination"]["id"] == 4019 and a["east"]["peer_Nimbasa"] == 4038
assert a["west"]["source_west_sealed"] and a["east"]["reciprocal_4038_to_4050_not_mounted_in_this_proof"]
assert g["native_source"]["temporary_maps"] == [4019,4020,4050]
files=[]
for name, sig in zip(["un05_composed_c_route5_native.py","un05_composed_c_route5_native.rb","un05_driftveil_kanto_layout.py"],["7e37c92e530b09ef97c2cf9344d100a94b86455b","9943000afd5637f0ec3c7a85c24bc9a82049501d","7a7741a6a48be98e2e10b77eb0973c0f768e1fc4"],strict=True):
    data=(Path(sys.argv[1])/"qa/unova_campaign"/name).read_bytes()
    assert sha1(f"blob {len(data)}\0".encode()+data).hexdigest() == sig, name
    files.append(data.decode("utf-8"))
binder, native, layout=files
assert '"temporary_maps":[4019,4020,4050]' in binder and 'BlueUnovaRoute5Bridge.departure_allowed?' in binder
assert '[4019,4020,4050]' in native and '"BOLT"' in native
assert '[4050,4020,4019,4015,4021]' in layout
print("UNOVA_R05_APPROVED_V1_GEOMETRY_QA_OK map=4050 preview=68x34 trees=188 new_transfers=0 source_only=true")
print("approved_geometry_sha256="+sha256(raw).hexdigest()+" approved_comparison_sha256="+g["output_sha256"]["full"])
