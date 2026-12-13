from pathlib import Path
from hashlib import sha256, sha1
import json, sys

raw = Path(__file__).with_name("unova-r04-v1-geometry.json").read_bytes()
assert sha256(raw).hexdigest() == "e66b77b4dc2c789c0e42e4f051fea754e43b3e0fb2661efa7e9440ce767fd4b8", "approved design changed"
g = json.loads(raw)
assert g["mapid"] == 4049 and g["native_size"] == [42,40] and g["preview_size"] == [72,120]
assert g["output_sha256"] == {"comparison":"77bd7f38cc175fb39ae2027ca86eaabe7435aa55de1d95930d48359e8125871d","details":"56116775be1a03d389907283e4d418d9923e9d0713d083435ffa093b2d8e3b31","map":"dc49df0dc7f5a2c491dd09cfc543a727b87ebf2781b5a99b7321aa4bfc4e3f70"}
lay = g["layout"]
assert not lay["draft_has_collision"] and lay["introduced_joins"] == lay["introduced_live_events"] == 0
assert lay["overpass_elevated_not_walking_path"]
left, top, right, bottom = lay["overpass_deck"]
assert left == 0 and right == 72 and top < lay["desert_spur"]["second_underpass"][1] < bottom
west = lay["desert_spur"]["second_underpass"][0]
east = lay["desert_spur"]["turn_from_north_road_below_freeway"][0]
assert west < 24 < 49 < east and 47 < lay["desert_spur"]["turn_north_at_west"][1] < 49
assert lay["south_road_ends_y"] == min(v[1] for v in lay["ground_roads"][0])
assert lay["south_road_ends_y"] > max(v[1] for v in lay["ground_roads"][1])
assert [(s["role"],s["high"]) for s in lay["stairs_lateral"]] == [
    ("upper_west_work_cut","west"),("middle_west_work_cut","west"),("lower_west_work_cut","west"),
    ("east_work_cut","east"),("coast","east")]
assert len(lay["construction_excavation"]) == 18 and len(lay["pockets_visual_only"]) == 10
a = g["anchors"]
assert [a[q]["id"] for q in ("castelia","nimbasa","desert_resort")] == [4010,4038,4016]
assert all(not a[k]["new_transfer"] for k in ("castelia","nimbasa","desert_resort"))
assert a["desert_resort"]["source_remains_closed"] and lay["desert_spur"]["link_only_as_reference"]
assert [(a[k]["event"],a[k]["xy"]) for k in ("cheren","juniper")] == [(2,[24,26]),(3,[20,2])]
expected = ["288fd1a3c1263679fa2b2d0802eca1768e8cd896","fc670b36343a561de553f9e50339a6ea3bf3acfc","c79dfd95b56a599b589fbfbd9d301dd164d2d7d5","7a4e1457d78fb42b2085dba863b31ff5bf7e69cf"]
files = {}
for name, digest in zip(["un05_composed_a_route4_native.py","un05_composed_a_route4_native.rb","un05_route4_kanto_layout.py","un05_nimbasa_kanto_layout.py"], expected, strict=True):
    data = (Path(sys.argv[1]) / "qa/unova_campaign" / name).read_bytes()
    assert sha1(f"blob {len(data)}\0".encode() + data).hexdigest() == digest, name
    files[name] = data.decode()
binder, native, route, town = files.values()
for gate in (a["castelia"]["guard"],a["nimbasa"]["route_guard"]):
    assert gate in binder
for ev in ('"source"=>4010,"event"=>1','"source"=>4049,"event"=>4','"source"=>4038,"event"=>1','"source"=>4049,"event"=>1'):
    assert ev in native, ev
assert "northern Nimbasa or western desert exit opened early" in route and '"route_05_open":False' in town
print("UNOVA_R04_APPROVED_V1_GEOMETRY_QA_OK map=4049 preview=72x120 source_only=true new_transfers=0")
print("approved_geometry_sha256=" + sha256(raw).hexdigest() + " approved_comparison_sha256=" + g["output_sha256"]["comparison"])
