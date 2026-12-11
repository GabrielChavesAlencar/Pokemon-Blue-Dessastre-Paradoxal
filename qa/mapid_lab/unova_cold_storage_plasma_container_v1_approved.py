from copy import deepcopy
from hashlib import sha1, sha256
import json
from pathlib import Path
import sys

ART = "59875c8ec49d34d43ffba0d586bd6e2a15c4ff7cb9d9390c0e44604e896c224a"
GEOMETRY = "f98ac659ac285e682365e85128b61148affae5b4fb92fe70a403c11eb29d338d"
BLOB = "0c29d14bc07f8784ca8d1ba6d25fbb6d346a3b11"
REV = "82f0c7029596c3f5f99f3c8337d341d18478a70f"
COMPLEX = "unova:bw:cold_storage"

def validate(v, maps):
    assert v["kind"] == "private_visual_candidate_only" and v["version"] == "V1"
    assert v["owner"] == "unova" and v["region"] == "Unova" and v["map_id"] is None
    assert v["place"] == "Cold Storage - Plasma container back room" and v["art_sha256"] == ART
    assert v["grid"] == [11, 19] and v["tile_px"] == 32
    assert v["dimensions"] == [352, 608] == [n * v["tile_px"] for n in v["grid"]]
    original = v["original"]
    assert original["dimensions"] == [162, 294] and original["uniform_comparison_scale"] == 2
    assert original["canvas_offset_px"] == [14, 10] and not v["atlas"]["resampling"]
    assert v["dimensions"] == [2 * (n + o) for n, o in zip(original["dimensions"], original["canvas_offset_px"])]
    coords = v["reference_coordinate_space"]
    assert coords["shell"] == [[12,11],[148,11],[148,278],[110,278],[108,291],[53,291],[52,278],[12,278]]
    assert coords["floor"] == [[18,26],[143,26],[143,274],[110,274],[106,290],[54,290],[51,274],[18,274]]
    assert coords["rear_ice_bank_bbox"] == [59, 29, 140, 123]
    assert (coords["rear_ice_columns"], coords["rear_ice_rows"]) == (5, 7)
    assert coords["side_ice_columns"] == [[20,62,33,148],[38,51,52,135]]
    anchors = v["visual_anchors"]
    assert set(anchors) == {"only_south_door_to_warehouse", "unobstructed_approach_visual", "open_story_space_visual_only"}
    door, approach, story = (anchors[name]["original_xy"] for name in
        ("only_south_door_to_warehouse", "unobstructed_approach_visual", "open_story_space_visual_only"))
    assert door == [81,287] and approach == [81,205] and story == [81,169]
    assert 54 < door[0] < 106 and 274 < door[1] < 290
    assert coords["rear_ice_bank_bbox"][3] < story[1] < approach[1] < door[1]
    for a in anchors.values():
        assert a["preview_xy"] == [n * 2 + o for n, o in zip(a["original_xy"], original["canvas_offset_px"])]
    # The drawn approach is a witness in reference coordinates, not a runtime path.
    assert len(coords["scattered_blocks"]) == 5 and len(coords["side_frost_areas"]) == 2
    assert all(not x1 <= door[0] <= x2 for x1, _, x2, _ in
            coords["scattered_blocks"] + coords["side_frost_areas"])
    runtime = v["runtime"]
    assert set(runtime) == {"transfers","new_ids","collision_data","ice_slide_logic","battles",
            "events","items","yard_duplicate","warehouse_duplicate","integration"}
    assert not any(runtime.values())
    r = v["registry_evidence"]
    assert r["scope"] == "complex_only" and r["registry_key"] == COMPLEX and r["map_id"] == 4015
    assert r["state"] == "reserved" and r["ref"] == REV and r["blob"] == BLOB
    assert maps[COMPLEX]["owner"] == "unova" and maps[COMPLEX]["state"] == "reserved"
    assert [k for k, d in maps.items() if d.get("id") == 4015] == [COMPLEX]
    assert [k for k in maps if k.startswith("unova:") and "cold_storage" in k] == [COMPLEX]

raw = Path(__file__).with_name("unova-cold-storage-plasma-container-v1-geometry.json").read_bytes()
digest = sha256(raw).hexdigest()
assert digest == GEOMETRY, f"Approved geometry hash differs: {digest}"
registry = (Path(sys.argv[1]) / "qa/mapid_lab/extended_registry.json").read_bytes()
assert sha1(f"blob {len(registry)}\0".encode() + registry).hexdigest() == BLOB
v, maps = json.loads(raw), json.loads(registry)["maps"]
validate(v, maps)

cases = [
    (lambda z: z.update(map_id=4015), "claim complex ID"),
    (lambda z: z["runtime"].update(transfers=1), "activate a warp"),
    (lambda z: z["runtime"].update(battles=1), "activate a battle"),
    (lambda z: z["runtime"].update(warehouse_duplicate=True), "duplicate warehouse"),
    (lambda z: z["visual_anchors"].update(north_door=z["visual_anchors"]["only_south_door_to_warehouse"]), "invent a north door"),
    (lambda z: z["visual_anchors"]["only_south_door_to_warehouse"].update(original_xy=[80,287]), "misalign bottom door"),
    (lambda z: z["reference_coordinate_space"].update(rear_ice_rows=6), "remove an ice row"),
    (lambda z: z["reference_coordinate_space"]["scattered_blocks"].append([70,200,85,218]), "obstruct visual approach"),
]
for alter, name in cases:
    bad = deepcopy(v)
    alter(bad)
    try:
        validate(bad, maps)
    except AssertionError:
        pass
    else:
        raise AssertionError(f"Mutation must fail: {name}")
print(f"UNOVA_COLD_STORAGE_PLASMA_CONTAINER_APPROVED_V1_GEOMETRY_QA_OK mapid=unassigned complex_map=4015 grid=11x19 exterior_ports=0 warehouse_ports=1 negative_cases={len(cases)} source_only=true new_transfers=0 geometry={digest} art_ref={ART}")
