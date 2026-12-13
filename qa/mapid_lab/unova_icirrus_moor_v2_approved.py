import sys,json
from pathlib import Path
from hashlib import sha1,sha256
b=Path(__file__).with_name("unova-icirrus-moor-v2-geometry.json").read_bytes()
assert sha256(b).hexdigest()=="c3a96303016711fc9c031d46761064da87a7b111b2808cdfe084bb4944d68606"
g=json.loads(b); a=g["geometry"]; h=g["registry"]; m=g["measurement"]; p=g["projection"]
assert g["preview"]=="Pântano de Icirrus V2 BW1 não invernal" and p["tiles"]==[72,58,32]
assert p["source_fixture"]==[1117,900] and p["source_to_native_uniform_integer_scale"]==2
assert p["V1_to_original_isotropic_calibration"]["comparison_only"] and p["native_image"]==[2304,1856]
assert g["canonical_sha256_before_field"]=="fd1b5053d306c540540ef9ce5f6679a6ee1ddf5f89fbae1e4d1820ff546f9245"
f=g["files"]
assert f["Unova-Pantano-de-Icirrus-V2-mapa-32px.png"]=="ceaccc6a8d47c80ad5c8ec6ff115b5a797a6f65753d1b009e9142f96026d66c8"
for k,w,z in (("Leste",398,329),("Ilha",153,111),("Oeste",188,220)):
    r=m["mask_extents_and_iou"][k]
    assert (r["v2_design_mask"]["width"],r["v2_design_mask"]["height"])==(w,z)
    assert r["v2_design_mask"]==r["original_trace"] and r["v1_mask_iou_vs_original_trace"]<1
assert m["transects"]["Norte à meia altura"]["v2"]==[418,520,102]
assert m["tree_counts_in_selected_windows"]["Ilha leste"]["v2_traced_stems"]==7
assert m["tree_counts_in_selected_windows"]["Quarteirão central sul"]["v2_traced_stems"]==1
assert len(a["trunk_base_anchors"])==len(a["whole_crown_locations"])==574 and a["no_tree_clipped_in_native"]
s=g["scope"]
assert s["visual_only"] and not any(v for k,v in s.items() if k not in ("visual_only","never_include"))
assert g["historical_R8_preview_only"]["closed"] and g["historical_R8_preview_only"]["native_warp_not_proven"]
reg=(Path(sys.argv[1])/h["path"]).read_bytes()
assert sha1(f"blob {len(reg)}\0".encode()+reg).hexdigest()==h["blob"]
maps=json.loads(reg)["maps"]
assert maps[h["moor_key"]]["id"]==4034 and maps[h["moor_key"]]["state"]=="reserved"
assert maps[h["route_08_key"]]["id"]==4053
print("UNOVA_ICIRRUS_MOOR_APPROVED_V2_GEOMETRY_QA_OK map=4034 grid=72x58 trees=574 source_only=true new_transfers=0")
print("approved_geometry_sha256=c3a96303016711fc9c031d46761064da87a7b111b2808cdfe084bb4944d68606 approved_art_sha256="+f["Unova-Pantano-de-Icirrus-V2-mapa-32px.png"])
