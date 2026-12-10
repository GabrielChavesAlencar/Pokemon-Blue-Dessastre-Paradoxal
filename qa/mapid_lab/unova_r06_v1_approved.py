from hashlib import sha256, sha1
from pathlib import Path
import json, sys

raw=Path(__file__).with_name("unova-r06-v1-geometry.json").read_bytes()
assert sha256(raw).hexdigest()=="e4c34f340161847175fe62d63707eaa4bf8b80216e74160f2520e06110c2eae3", "approved geometry changed"
g=json.loads(raw)
assert g["map_id"]==4051 and g["draft_cells"]==[64,52] and g["original_px"]==[1024,820]
assert g["tile_px"]==32 and g["uniform_scale_on_native"]==2
assert g["geometry_sha256"]=="1c06d5e8f3d5a1f6d894452e89aab1b1f606733c33564a74d92b04c6214127c6"
assert g["files"]["full"]["sha256"]=="cf9d8ed06ced7fc0c54357e9c376d77b2c8c97409fbe9b53ca0ef7198a443863"
assert g["files"]["art"]["sha256"]=="d81f054652a272d7481eee19cad0789b0c7b06eb33bf7d5f9c4a1d488c26f66b"
bridges=g["bridges"]
assert len(bridges)==5 and [b["cross"] for b in bridges]==["N–S","E–O","E–O","E–O","E–O"]
assert bridges[0]["box"][2]<bridges[1]["box"][0]<bridges[2]["box"][0]
assert all(bridges[i]["box"][3]<bridges[i+1]["box"][1] for i in (2,3))
assert len(g["rain_pools"])==3 and len(g["east_south_facing_ledge_pair"])==2
assert [q["door"] for q in g["houses"]]==[[329,114],[633,222]]
trees=g["whole_tree_positions_in_source_units"]
assert len(trees)==g["whole_tree_count"]==len({tuple(t) for t in trees})==431
assert all(0<=x<1024 and 0<=y<820 and style in (0,1) for x,y,style in trees)
a=g["anchors"]
assert a["Driftveil"]["existing_reserved_border"]==[33,23]
assert a["Driftveil"]["native_transfer_not_proven_in_audited_pair"]
assert a["Chargestone"]["proposal_opens_nothing"] and a["Chargestone"]["target"]==4014
assert "appearance only" in a["Mistralton_Cave"]["scope"]
assert set(("warp","NPC","Surf permission","story gate bypass"))<=set(g["does_not_add"])
assert g["native_QA"]["only_mounted_in_scratch"]==[4014,4051] and not g["native_QA"]["campaign_active"]
files=[]
for name,sig in zip(["un06_chargestone_entry_native.py","un06_chargestone_entry_native.rb","un05_route6_chargestone_contact_layout.py"],["5376500c5aad53c6ea276c7ed1e3cc31698d55b7","62917874cd0642ab6b790d24a5ef61c825b9d940","e6979e7862e2272ac416ded3bd43b3faf63869a2"],strict=True):
    b=(Path(sys.argv[1])/"qa/unova_campaign"/name).read_bytes()
    assert sha1(f"blob {len(b)}\0".encode()+b).hexdigest()==sig,name
    files.append(b.decode())
binder,guard,layout=files
assert "BlueUnovaChargestoneEntry.open?" in binder and '"temporary_maps":[4014,4051]' in binder
assert 'include?("QUAKE")' in guard and '"threshold"=>[21,0],"destination"=>4014,"arrival"=>[19,28]' in guard
assert '"threshold"=>[19,29],"destination"=>4051,"arrival"=>[21,1]' in guard
assert "EAST=(33,23)" in layout and '"cave_open":False' in layout
print("UNOVA_R06_APPROVED_V1_GEOMETRY_QA_OK map=4051 preview=64x52 bridges=5 trees=431 source_only=true new_transfers=0")
print("approved_geometry_sha256="+sha256(raw).hexdigest()+" approved_comparison_sha256="+g["files"]["full"]["sha256"])
