"""B07b dry White Hill Station room, isolated from both rail and snowy trail.

Observed departure from the station to Route 10:
https://www.youtube.com/watch?v=0MUSDGHlpfc
Observed indoor Poké Mart:
https://bulbapedia.bulbagarden.net/wiki/File:Pok%C3%A9_Mart_interior_2_SwSh.png
White Hill Station at Route 10's south end, Wyndon beyond:
https://bulbapedia.bulbagarden.net/wiki/Galar_Route_10#White_Hill_Station
Only authored dry indoor shell on verified Kanto palette, not a lifted source
layout, railway timetable, actor, shop, item or actual route/station linkage.
"""
from copy import deepcopy
from hashlib import sha256
import json
import unittest

from galar_b04b_hulbury_sealed import rectangle
from galar_b05a_route06_terraces import walk
import galar_b05e_ballonlea_stadium_shell as indoor
import galar_b06c_outer_spikemuth_sealed as coast
import galar_b06e_hotel_ionia_dry_shells as roles
import galar_b07a_spikemuth_dry_alley as previous
from galar_postwick_pilot import check, dry_cells, loads, map_bytes, table_values
from galar_route05 import read

MID, SIZE = 7033, (35, 26)
REGISTRATIONS = ((7010, "wyndon", "Wyndon", "C11"), (7020, "route_10", "Rota 10", "R10"),
                 (7033, "white_hill_station", "White Hill Station", "named_area"))
PREVIOUS_SHA = ("dbb10edc54cf1f51be50e790b9b60fed544f14b11b7cafd00fc6855c6205b087",
                "befa604ceff486af0c1c132c2fd0025181cb32986f7dbca7f9abbf65b10b41f4")
CAP = {"rail": (18, 4), "route10": (18, 25), "mart": (7, 11)}
MARK = {"rail": (18, 5), "route10": (18, 24), "mart": (7, 12), "hall_center": (18, 16),
        "front_hall": (18, 21), "mart_aisle": (10, 14), "ticket_line": (18, 10)}
HALL = rectangle(8, 12, 27, 21) | rectangle(16, 20, 20, 24) | rectangle(16, 5, 20, 13)
SHOP_RECESS = rectangle(4, 12, 9, 16)
COUNTER = rectangle(4, 11, 10, 11)
RAIL_BARRIER = rectangle(14, 4, 22, 4)
TRIM = (COUNTER | RAIL_BARRIER) - {CAP["rail"], CAP["mart"]}
MART_CUT = rectangle(10, 12, 10, 21)
RAIL_CUT = rectangle(16, 9, 20, 9)


def layout():
    w, h = SIZE
    return ["".join("." if (x, y) in HALL | SHOP_RECESS else "T" if (x, y) in TRIM else "B"
                    for x in range(w)) for y in range(h)]


def reservations(reg, cat):
    previous.no_allocations(reg, cat)
    index = reg["maps"]
    for mid, short, name, source in REGISTRATIONS:
        key = "galar:swsh:" + short
        check([k for k, v in index.items() if v.get("id") == mid] == [key] and
              index[key]["owner"] == "galar" and index[key]["state"] == "reserved" and
              [m for m in cat["maps"] if m["id"] == mid or m["key"] == key] ==
              [{"id": mid, "key": key, "name": name, "source_code": source, "state": "reference_only"}],
              "White Hill and both route/city entries must remain reference-only")


def compile_shell(rows, proof, old):
    w, h = SIZE
    check(len(rows) == h and all(len(r) == w and set(r) <= indoor.ROLE.keys() for r in rows),
          "invalid station shell grid")
    xy = {(x, y): role for y, row in enumerate(rows) for x, role in enumerate(row)}
    check(all(xy[p] == "B" for p in CAP.values()) and
          all(role == "B" for (x, y), role in xy.items() if x in (0, w-1) or y in (0, h-1)),
          "rail, shop and snowy road thresholds must remain closed")
    check({p for p, r in xy.items() if r == "T"} == TRIM, "counter and rail trim must stay inert")
    roles.check_roles(proof)
    flags = [0] * 761
    for tile, mask, _ in indoor.ROLE.values():
        flags[tile] = mask
    flat = [indoor.ROLE[role][0] for role in xy.values()] + [0] * (2*w*h)
    dry = dry_cells(w, h, flat, flags)
    a = walk(MARK["route10"], dry)
    check(set(a) == dry == HALL | SHOP_RECESS and set(MARK.values()) <= dry,
          "unexpected path outside the indoor station hall")
    check(all(p not in dry and sum(abs(i-j) for i,j in zip(p, MARK[k])) == 1 for k,p in CAP.items()),
          "expected a distinct adjacent stance for each closed service/exit")
    steps = {}
    for k, cut, other in (("rail", RAIL_CUT, "mart"), ("mart", MART_CUT, "rail")):
        from_front = walk(MARK["route10"], dry-cut)
        check(cut <= dry and MARK[k] not in from_front and MARK[other] in from_front and
              a[MARK[k]] == walk(MARK[k], dry)[MARK["route10"]],
              "shop detour and rail aisle must remain independent dry approaches")
        steps[k] = a[MARK[k]]
    check((old["street_sha"], old["room_sha"]) == PREVIOUS_SHA and old["sealed"] == 8 and old["transfers"] == 0,
          "exact prior Spikemuth study must stay untouched")
    raw = map_bytes(w, h, flat, 3)
    parsed = loads(raw)
    p = parsed.attrs
    check(parsed.name == "RPG::Map" and (p["@width"], p["@height"], p["@tileset_id"]) == (w, h, 3) and
          p["@events"] == {} and p["@encounter_list"] == [] and not p["@autoplay_bgm"] and not p["@autoplay_bgs"] and
          table_values(p["@data"]) == ((3, w, h, 3), tuple(flat)), "exact three-layer indoor station readback")
    return {"marker": "MAPID_GALAR_B07B_WHITE_HILL_DRY_STATION_SOURCE_OK", "size": SIZE,
            "station_reference_id": MID, "dry": len(dry), "marks": len(MARK), "closed": 3,
            "dry_steps_from_route10_door_each_way": steps, "route10_outdoor_mapped": False,
            "train_service": False, "mart_service": False, "rail_platform_modeled": False,
            "direct_wyndon_connection": False, "snow_asset_or_behavior": False, "installed": False, "native": False,
            "events": 0, "transfers": 0, "new_ids": 0, "map_sha256": sha256(raw).hexdigest()}


class Contract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.proof = indoor.role_observation()
        cls.prior = previous.compile_layout(previous.street(), previous.room(), *previous.evidence())

    def test_deterministic_dry_room_not_railway(self):
        a = compile_shell(layout(), self.proof, self.prior)
        self.assertEqual(a, compile_shell(layout(), self.proof, self.prior))
        self.assertEqual((a["closed"], a["events"], a["transfers"], a["new_ids"]), (3, 0, 0, 0))
        self.assertFalse(a["train_service"] or a["mart_service"] or a["route10_outdoor_mapped"])

    def test_keep_all_three_thresholds_closed(self):
        for p in CAP.values():
            r = layout()
            coast.change(r, p, ".")
            with self.subTest(p=p), self.assertRaisesRegex(ValueError, "remain closed"):
                compile_shell(r, self.proof, self.prior)

    def test_no_invented_station_platform_or_shop_room(self):
        r = layout()
        coast.change(r, (3, 13), ".")
        with self.assertRaisesRegex(ValueError, "unexpected path"):
            compile_shell(r, self.proof, self.prior)

    def test_kanto_counter_cannot_be_walkable(self):
        p = deepcopy(self.proof)
        p["slots"]["trim"]["directions_mask"] = 0
        with self.assertRaisesRegex(ValueError, "Kanto Interior role changed"):
            compile_shell(layout(), p, self.prior)

    def test_refuse_production_route10_identity(self):
        reg, cat = read("extended_registry.json"), read("galar_lab_candidate.json")
        reservations(reg, cat)
        reg["maps"]["galar:swsh:route_10"]["state"] = "live"
        with self.assertRaisesRegex(ValueError, "remain reference-only"):
            reservations(reg, cat)

    def test_no_stage_drift(self):
        old = deepcopy(self.prior)
        old["street_sha"] = old["room_sha"]
        with self.assertRaisesRegex(ValueError, "unchanged|untouched"):
            compile_shell(layout(), self.proof, old)


if __name__ == "__main__":
    reservations(read("extended_registry.json"), read("galar_lab_candidate.json"))
    old = previous.compile_layout(previous.street(), previous.room(), *previous.evidence())
    print(json.dumps(compile_shell(layout(), indoor.role_observation(), old), sort_keys=True))
    unittest.main(verbosity=2)
