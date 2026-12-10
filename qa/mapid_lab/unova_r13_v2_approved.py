from hashlib import sha1, sha256
from pathlib import Path
import json,sys
here=Path(__file__).parent
def exact(name,digest):
    b=(here/name).read_bytes()
    assert sha256(b).hexdigest()==digest,name
    return json.loads(b)
g=exact("unova-r13-v2-geometry.json","bde0d5a379c666db50d0d3e2507d759e357b5af15809bc5ad772dbec28385875")
v=exact("unova-r13-v1-provenance.json","9d3c4c963bbb08d86ae0bfd4b873eaf7210acfa72092fa258d1ce7afc5ef5ab2")
assert g["mapid"]==v["mapid"]==4058 and g["version"]=="V2"
assert g["canonical_geometry_sha256"]=="d9c0bc58e83db54ef66712e4f7cd77ff3812c01728576e351b5c1673e5cc1795"
assert g["sha256"]["Unova-Rota-13-V2-original-V1-e-V2.png"]=="d52a692c34da85003e86d7ac2a49a2f6ed55ee6bfe07c6c9fd273e175430402d"
assert g["source_V1"]["geometry_sha256"]=="9d3c4c963bbb08d86ae0bfd4b873eaf7210acfa72092fa258d1ce7afc5ef5ab2" and g["source_V1"]["art_sha256"]==v["sha256"]["Unova-Rota-13-V1-mapa-32px.png"]
assert g["outer_alpha_unchanged"] and g["changed_visible_rgb_pixels"]==227722
m=g["measurements"]; a=g["v2_internal_trace"]
assert m["native_visual_tiles"]==v["measurements"]["native_visual_tiles"]==[77,61] and m["tile_px"]==32
assert m["guide_outline"]==v["measurements"]["guide_outline"] and m["bridge_axis"]=="N–S"
s=a["coast_strait_at_y_215"]
assert s["V1_geometry_east_shore"][1]-s["V1_geometry_east_shore"][0]==15
assert s["V2_mask"][1]-s["V2_mask"][0]==8 and s["reference"][1]-s["reference"][0]==9
assert a["west_cove_witness_at_guide_263_337"]["V2_is_water"]
assert a["north_bridge_ref"][3]<a["south_bridge_ref"][1] and a["chart_is_geometry_only"]
c=g["historical_contract"]
assert c==v["historical_contract"] and c["neutral_shape"]==[39,36]
assert c["original_undella_south_conflicts_in_coordinates_only"] and not c["native_route_13_Giant_Chasm_proved_in_fixture"]
assert c["new_events"]==c["new_warps"]==0 and not c["installed"] and not c["published"]
assert [(x["map"],x["e"],x["target"]) for x in c["fixture_events"]]==[(4027,2,4058),(4058,1,4027),(4058,2,4071),(4071,1,4058)]
sources=[]
for name,sig in zip(["un11_native_east_white.py","un11_native_east_white.rb","un11_east_white_layouts.py"],["62db6a9469cf6c2a67b0ea90f005b3d4ea6ceed2","b605a139e50abd3432be6ce8ffc031c02572db41","308c0507de320d1057af50c3a3fe7ff370e763da"],strict=True):
    b=(Path(sys.argv[1])/"qa/unova_campaign"/name).read_bytes()
    assert sha1(f"blob {len(b)}\0".encode()+b).hexdigest()==sig,name
    sources.append(b.decode())
native,guard,layout=sources
assert c["fixture_guard"] in native and '"route_13":4058' in layout and '"route_13":(39,36)' in layout
assert '"route_13":"wn"' in layout and "module BlueUnovaEasternWalkQA" in guard
print("UNOVA_R13_APPROVED_V2_GEOMETRY_QA_OK map=4058 preview=77x61 source_only=true new_transfers=0")
print("approved_geometry_sha256=bde0d5a379c666db50d0d3e2507d759e357b5af15809bc5ad772dbec28385875 approved_comparison_sha256="+g["sha256"]["Unova-Rota-13-V2-original-V1-e-V2.png"])
