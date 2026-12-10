from hashlib import sha1, sha256
from pathlib import Path
import json, sys
raw=Path(__file__).with_name("unova-r17-v1-geometry.json").read_bytes()
assert sha256(raw).hexdigest()=="0f4433e53216489aa5526e5755ec2f23f486b01933434def0ac43caa7e7d32a0"
g=json.loads(raw)
assert g["route"]==17 and g["mapid"]==4062 and g["version"]=="V1"
assert g["canonical_geometry_sha256"]=="bea33d1dae6403998b7435632b84887c48a7893b122b4a7d54bf1772b5dc9d84"
assert g["sha256"]["Unova-Rota-17-V1-original-e-mapa.png"]=="2af8811a8b9009586d48838f16c2c9b8b844e7b0bdac2f560901fd8d8f4ed82c"
m=g["measurements"];p=g["geometry"];a=p["overlays"];c=g["historical_contract"]
assert m["guide_size"]==[1197,949] and m["native_visual_grid"]==[120,95] and m["native_tile"]==[32,32]
assert m["width_north_guide"]==597 and m["right_arm_begins_at_y"]==480
assert len(p["reefs"])==10 and len(p["shoals"])==6
for series in (a["northwest_short_overlay"],a["island_west_overlay"]):
    assert all(l[0]>r[0] for l,r in zip(series,series[1:]))
assert a["island_arrival_not_in_crop"] and a["p2_map_overlay_omitted"]
assert p["gates"]["r1_east"]["mapid"]==4004 and p["gates"]["r1_east"]["visual_only"]
assert p["gates"]["r18_external_west"]["mapid"]==4063 and p["gates"]["p2_external_east_run"]["mapid"]==4043
assert c["registry_state"]=="reserved" and c["verified_R17_QA_native_transfers"]==[]
assert c["new_warps"]==c["new_events"]==0 and not c["currents_runtime_enabled"] and not c["Surf_runtime_enabled_here"] and not c["installed"]
b=(Path(sys.argv[1])/"qa/mapid_lab/extended_registry.json").read_bytes()
assert sha1(f"blob {len(b)}\0".encode()+b).hexdigest()=="0c29d14bc07f8784ca8d1ba6d25fbb6d346a3b11"
entry=json.loads(b)["maps"]["unova:bw:route_17"]
assert entry["id"]==4062 and entry["state"]=="reserved" and entry["evidence"]==c["registry_evidence"]
print("UNOVA_R17_APPROVED_V1_GEOMETRY_QA_OK map=4062 preview=120x95 source_only=true new_transfers=0")
print("approved_geometry_sha256=0f4433e53216489aa5526e5755ec2f23f486b01933434def0ac43caa7e7d32a0 approved_comparison_sha256="+g["sha256"]["Unova-Rota-17-V1-original-e-mapa.png"])
