from hashlib import sha1, sha256
from pathlib import Path
import json,sys
raw=Path(__file__).with_name("unova-nacrene-v1-geometry.json").read_bytes()
assert sha256(raw).hexdigest()=="a25c93f9302d74500ac61ff7ac7847c9cde9fee0b30e8b050101d713164b505c"
g=json.loads(raw)
assert g["id"]=="unova:bw:nacrene_city" and g["version"]=="V1"
assert g["canonical_geometry_sha256"]=="57125bcc1574506824d0ba522ce3f37b55ecc1e7f48bbfeca8a1d496df5fc68c"
assert g["output_sha256"]["comparison"]=="e4a998df9cc086c6e021fb0a516ab63bf15fd28f9ed003330f336d1544615931" and g["output_sha256"]["art"]=="5aed9d7a3d744f4254f89f98861e9f0ffe60f5399febeada5c7ea0ca0c021c6d"
m=g["measures"];p=g["geometry"];h=g["history"]
assert p["grid"]==[71,30] and len(p["trees_complete"])==311
assert m["museum_anchor_rel_to_center"]==[42,-84] and m["reference_museum_facing"]=="south"
assert m["trackage_total_width"]==387 and m["track_main_delta_y"]==60 and m["south_warehouse_pairs"]==3
assert m["cafe_terrace_reference_size"]==[54,28]
assert h["mapid"]==4035 and h["status"]=="reserved" and h["registry_neighbors"]=={"route3":4048,"museum":4037,"gym":4036,"pinwheel":4044}
assert h["stage_boundaries"]["museum_gym_shared_façade_not_two_city_doors"]
assert h["old_art_contract"]["size"]==[42,28] and h["historical_R3"]["route_e4_guard"]=="BlueUnovaRoute3NacreneGate.open?"
assert h["new_events"]==h["new_runtime_warps"]==0 and not h["installed"]
def fixed(path,sig):
    b=(Path(sys.argv[1])/path).read_bytes()
    assert sha1(f"blob {len(b)}\0".encode()+b).hexdigest()==sig
    return b
reg=json.loads(fixed("qa/mapid_lab/extended_registry.json",h["registry_blob"]))["maps"][g["id"]]
assert reg["id"]==4035 and reg["state"]=="reserved" and reg["evidence"]==h["registry_evidence"]
src=fixed("qa/unova_campaign/un04_nacrene_kanto_outside.py",h["old_art_contract"]["blob"]).decode()
assert "W,H=42,28" in src and "museum exterior only" in src
print("UNOVA_NACRENE_APPROVED_V1_GEOMETRY_QA_OK map=4035 preview=71x30 source_only=true new_transfers=0")
print("approved_geometry_sha256=a25c93f9302d74500ac61ff7ac7847c9cde9fee0b30e8b050101d713164b505c approved_comparison_sha256="+g["output_sha256"]["comparison"])
