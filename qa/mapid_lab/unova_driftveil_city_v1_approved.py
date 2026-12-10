from hashlib import sha1,sha256
from pathlib import Path
import json,sys
raw=Path(__file__).with_name("unova-driftveil-city-v1-geometry.json").read_bytes()
assert sha256(raw).hexdigest()=="f5842ee54bf7ab20e72847385beaba6d793ed1cf0079b6bd9efa810c10b8425c"
g=json.loads(raw)
assert g["version"]=="V1" and g["canonical_geometry_sha256"]=="4cc96c002eb17857ee6913e976fe12ede3e1deee052dc843a835ca59f01a458e"
assert g["output"]["comparison"]=="5acc15fee56bfbc0d17c7f6b65118d5e0dd1b882af424e1fd274fcfd08e90d49" and g["output"]["art"]=="927dad134110de55e9c18f81a5f41328c61565583d7ef17d8988f0f09774cfdb"
m=g["measurements_source_px"]; h=g["history"];s=g["seam"];p=g["portals_visual_not_warps"]
assert g["preview_grid"]==[56,29] and g["tile_px"]==[32,32]
assert m["central_market_and_center_axial_separation"]==[73,129,56]
assert m["northeast_gym_and_lighthouse_lateral_separation"]==[241,273,32]
assert m["west_east_short_bridge"]==[178,319,141] and m["visual_dock_mainland_not_cold_storage_yard"]
assert p["r6_oeste"][0]<p["ponte_levadica_leste"][0] and p["saida_das_docas_sul"][1]>p["ponte_levadica_leste"][1]
assert not s["changed_bridge"] and "no exact-size seam" in s["proved"]
assert s["bridge_approved_art_sha"]=="73673baafdd2205e3b238cbe7125149a15b866b4284879098af4353aa205587e"
assert (h["reserved_city"],h["reserved_gym"],h["reserved_bridge_east"],h["reserved_route6_west"])==(4019,4021,4020,4051)
assert h["historical_city_east_e1"]==[41,14] and h["historical_bridge_west_e2"]==[0,7] and h["modified_warps_or_events"]==0
b=(Path(sys.argv[1])/"qa/mapid_lab/extended_registry.json").read_bytes()
assert sha1(f"blob {len(b)}\0".encode()+b).hexdigest()==h["registry_blob"]
reg=json.loads(b)["maps"]
for k,i in (("driftveil_drawbridge",4020),("driftveil_city",4019),("driftveil_gym",4021)):
    assert reg["unova:bw:"+k]["id"]==i and reg["unova:bw:"+k]["state"]=="reserved"
print("UNOVA_DRIFTVEIL_CITY_APPROVED_V1_GEOMETRY_QA_OK map=4019 source_only=true new_transfers=0")
print("approved_geometry_sha256=f5842ee54bf7ab20e72847385beaba6d793ed1cf0079b6bd9efa810c10b8425c approved_comparison_sha256="+g["output"]["comparison"])
