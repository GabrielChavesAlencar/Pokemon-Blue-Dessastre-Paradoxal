"""Read-only topology audit of the approved 1B on the pinned Kanto palette.

This runs on authored tile matrices and real tileset data, not player input.
It neither adds a map nor treats facade coordinates as working transfers.
"""
import json
from al00_baseline import LAB, ROOT
from alola_route01_primary import WIDTH, SPECS, HERE, compose, require
from alola_route01_primary_hau_native import route_bytes
from alola_route01_primary_home import ROUTE_WALK
from alola_route01_primary_starter import path, route_floor

KEYS = {
    "route_01": 6010, "hauoli_city": 6001, "trainers_school": 6030, "professor_lab": 6031
}
LANDMARKS = {
    "casa_marco": ((42, 36), (42, 37), 1993),
    "escola": ((14, 44), (14, 45), 1993),
    "laboratorio": ((53, 54), (53, 55), 1993),
    "hauoli": ((3, 54), (3, 54), 0),
}


def audit(sheet, registry):
    roles = registry["maps"]
    for name, mid in KEYS.items():
        key = "alola:usum:" + name
        require([k for k, row in roles.items() if row.get("id") == mid] == [key]
                and roles[key].get("owner") == "alola", "different MapID owner: " + key)
    filename, _, _, ox, oy, _ = SPECS[1]
    layer0, layer1, _ = compose()
    anchors = json.loads((HERE / filename).read_text(encoding="utf8"))["suggested_visual_anchors_only"]
    floor = route_floor(sheet)
    result = {}
    for name, (mark, approach, facade_tile) in LANDMARKS.items():
        x, y = anchors[name]
        require(mark == (x + ox, y + oy), "approved reference moved: " + name)
        require(layer1[mark[0] + mark[1] * WIDTH] == facade_tile, "wrong facade: " + name)
        try:
            steps = len(path(ROUTE_WALK, approach, floor))
        except ValueError:
            steps = None
        result[name] = {"coordinate": mark, "approach": approach, "steps_from_home": steps,
                        "floor_tile": layer0[approach[0] + approach[1] * WIDTH]}
    require(result["casa_marco"]["steps_from_home"] == 0, "known home landing no longer dry")
    require((2, 54) not in floor, "sealed Hau'oli edge became dry")
    return result


if __name__ == "__main__":
    donor = ROOT / "alola-native-harness/.blue-work/kanto-mapid-reindexed-178"
    sheet, _ = route_bytes(donor)
    names = audit(sheet, json.loads((LAB / "extended_registry.json").read_text(encoding="utf8")))
    print(json.dumps({"marker": "ALOLA_PRIMARY_OUTSKIRTS_TOPOLOGY_OK", "landmarks": names,
                      "native_transfers": 0, "installed": False}, sort_keys=True))
