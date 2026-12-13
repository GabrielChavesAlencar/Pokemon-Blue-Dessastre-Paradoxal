from hashlib import sha1, sha256
from pathlib import Path
import json,sys
here=Path(__file__).parent
def exact(name,digest):
    b=(here/name).read_bytes()
    assert sha256(b).hexdigest()==digest,name
    return json.loads(b)
g=exact("unova-r12-v2-geometry.json","0519e8a64f7e0721b88bb68b02370a63cd950c7fb3042f507ace2540598d957a")
v=exact("unova-r12-v1-provenance.json","bcdcb6745d9e0d6064e2f53f36924373363185c919a51796fa7d884250e24a79")
assert g["mapid"]==v["mapid"]==4057 and g["version"]=="V2"
assert g["canonical_geometry_sha256"]=="203dbd09a43389baaea27ce9c7b7582699b6fd5d0fb1c9df7e1b6b9e95e88b94"
assert g["sha256"]["Unova-Rota-12-V2-original-V1-e-V2.png"]=="536f5c5f07ad1ab7b7e42fe279910099f55c2e90cec930274dbf94cbf7df7a36"
assert g["source_V1"]["geometry_sha256"]=="bcdcb6745d9e0d6064e2f53f36924373363185c919a51796fa7d884250e24a79" and g["source_V1"]["art_sha256"]==v["sha256"]["Unova-Rota-12-V1-mapa-32px.png"]
m=g["measures"]; a=g["internal_proportion_evidence"]
assert m["native_preview_tiles"]==[74,30] and m["tile_px"]==32
assert abs(m["proposal_aspect"]/m["reference_aspect"]-1)<0.01
assert m["gate_offset_guide_px"]==a["southeastern_visual_gate_y_delta"]==97
assert a["west_fence_east_run_offset"]==37 and a["west_fence_vertical_gap"]==56
assert a["south_grass_separate_tufts"]==2
def h(k): return a[k][3]-a[k][1]
assert h("v1_east_slab_bbox")==51 and h("v2_east_lane_bbox")==33 and h("reference_east_lane_bbox")==34
assert a["v2_east_lane_bbox"][3] < a["v2_southern_stone_recess"][1]
c=g["historical_contract"]
assert c==v["historical_contract"] and c["neutral_shape"]==[40,26] and c["new_portals"]==c["new_events"]==0 and not c["installed"]
assert [(x["source"],x["event"],x["dest"]) for x in c["historical_pairs"]]==[(4075,2,4057),(4057,1,4075),(4057,2,4027),(4027,1,4057)]
sources=[]
for name,sig in zip(["un11_native_east_white.py","un11_native_east_white.rb","un11_east_white_layouts.py"],["62db6a9469cf6c2a67b0ea90f005b3d4ea6ceed2","b605a139e50abd3432be6ce8ffc031c02572db41","308c0507de320d1057af50c3a3fe7ff370e763da"],strict=True):
    b=(Path(sys.argv[1])/"qa/unova_campaign"/name).read_bytes()
    assert sha1(f"blob {len(b)}\0".encode()+b).hexdigest()==sig,name
    sources.append(b.decode())
native,guard,layout=sources
assert c["guard"] in native and '"route_12":4057' in layout and '"route_12":(40,26)' in layout
assert "module BlueUnovaEasternWalkQA" in guard
print("UNOVA_R12_APPROVED_V2_GEOMETRY_QA_OK map=4057 preview=74x30 source_only=true new_transfers=0")
print("approved_geometry_sha256=0519e8a64f7e0721b88bb68b02370a63cd950c7fb3042f507ace2540598d957a approved_comparison_sha256="+g["sha256"]["Unova-Rota-12-V2-original-V1-e-V2.png"])
