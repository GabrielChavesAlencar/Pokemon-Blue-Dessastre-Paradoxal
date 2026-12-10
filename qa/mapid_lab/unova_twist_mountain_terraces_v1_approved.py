import json,sys
from pathlib import Path
from hashlib import sha1,sha256
b=Path(__file__).with_name("unova-twist-mountain-terraces-v1-geometry.json").read_bytes()
assert sha256(b).hexdigest()=="f68dcf806107defae8cd59f8dc94ed0043938cdaacd79c71bc73a77a95816df3"
g=json.loads(b); h=g["history"]; m=g["measurements_guide_px"]
assert g["version"]=="V1" and g["preview_grid"]==[65,52] and g["tile_px"]==[32,32]
assert g["uniform_guide_scale"]==[5.12,5.12] and g["guide_exterior_crop"]==[231,239,636,560]
assert g["canonical_geometry_sha256"]=="9206a17be6b1d6d0e56ebdc5d1e9325354b1e5079bb9128ec17867f301fb84f2"
assert g["output"]["art"]=="b734eb0b0bc2eee8f7baa91207e526788da1943166d961ae3edbfe2a78d9e551" and g["output"]["original_comp"]=="872277d1af82468e212a651db05907581f3f09105429888cd2e4818aa16b0e96"
assert max(x for x,y in g["outer"])-min(x for x,y in g["outer"])==380
assert m["west_scaffold_run"]==[262,370,262,437,67] and m["central_steel_stair_width"]==[428,477,49]
assert len(g["deck_visually_traced"])==12 and len(g["ramps"])==3 and len(g["portal_visual_frames"])==15
assert {"B","Q","O","T"} <= {row[0] for row in g["portal_visual_frames"]}
assert "upper tunnel" in h["historical_routes_not_reprojected"]["B"]
assert "lower tunnel" in h["historical_routes_not_reprojected"]["Q"]
assert "winter-only" in h["historical_routes_not_reprojected"]["T"]
assert h["id"]==4069 and not h["separate_exterior_id_verified"] and h["neighbors_only"]=={"Route7":4052,"Icirrus":4024}
assert all(h[k] for k in ("no_event_implemented","no_warp_or_save","no_engine_changes"))
r=(Path(sys.argv[1])/"qa/mapid_lab/extended_registry.json").read_bytes()
assert sha1(f"blob {len(r)}\0".encode()+r).hexdigest()==h["registry_blob"]
rmap=json.loads(r)["maps"][h["reserved"]]
assert rmap["id"]==4069 and rmap["state"]=="reserved"
print("UNOVA_TWIST_MOUNTAIN_TERRACES_APPROVED_V1_GEOMETRY_QA_OK map=4069 grid=65x52 quarry=380 source_only=true new_transfers=0")
print("approved_geometry_sha256=f68dcf806107defae8cd59f8dc94ed0043938cdaacd79c71bc73a77a95816df3 approved_comparison_sha256="+g["output"]["original_comp"])
