"""ID-less authored Ballonlea stadium shell. This is not a game layout rip.

GD02/GD05 name one stadium, with Opal and later Bede sharing the site.
A geometric foyer and a separate field are proposed for review, without
registering an interior, inventing quiz/battle mechanics or opening an exit.
The Kanto role observation in this directory is metadata from the verified
K11 observation at 67ac7dbc893c07b166052eb5afdc434351518d5a, not a map/PNG.
"""
from copy import deepcopy
from hashlib import sha256
import json
import unittest
from pathlib import Path

from galar_b04b_hulbury_sealed import rectangle
from galar_b05a_route06_terraces import AUTHOR_ARCHIVE_SHA, walk
import galar_b05c_glimwood_sealed as forest
import galar_b05d_ballonlea_sealed as city
from galar_postwick_pilot import check, dry_cells, loads, map_bytes, table_values
from galar_route05 import read

SIZE = (33, 28)
CITY_SHA = "7e5b3fb318c2f87d976b3b7927a941b890a611531719070d234aeb88b64e4724"
ROLE = {".": (760, 0, 0), "B": (542, 15, 0), "T": (416, 15, 0)}
MEMBERS = {
    "Data/Map007.rxdata": [11087, "eb0012c373fed06426a1efcf27cb9a20099b224cb9f590f646affede3c86f6cd"],
    "Data/Tilesets.rxdata": [138751, "580cf7c888cd318c7e87e595fd215ba09923306ecbf3abe103660c32e1d66c14"],
    "Graphics/Tilesets/Interior general.png":
        [134214, "4676b506cd3b59014056e99ed8517cc9116a28a8c15f0728a4a0a8eeabedc440"],
}
FOYER_MARKS = {
    "street_arrival": (16, 26), "foyer_center": (16, 21), "left_waiting": (5, 22),
    "right_waiting": (27, 22), "field_approach": (16, 14),
}
FIELD_MARKS = {"foyer_return": (16, 12), "field_south": (16, 10),
               "field_center": (16, 7), "field_north": (16, 4)}
CAPS = {"street": (16, 27), "field": (16, 13)}
FOYER = rectangle(5, 18, 27, 26) | rectangle(14, 14, 18, 21) | \
        rectangle(3, 20, 7, 24) | rectangle(25, 20, 29, 24)
FIELD = rectangle(7, 3, 25, 12)
TRIM = rectangle(1, 0, 31, 0) | rectangle(7, 2, 25, 2)


def role_observation():
    return json.loads(Path(__file__).with_name("galar_b05e_kanto_interior_role_observation.json").read_text())


def reservations(registry, catalogue):
    forest.reservations(registry, catalogue)
    def stadium_key(key):
        name = key.lower()
        return "ballonlea" in name and any(part in name for part in ("stadium", "arena", "gym", "estadio"))
    check(not any(stadium_key(key) for key in registry["maps"]) and
          not any(stadium_key(row["key"]) for row in catalogue["maps"]),
          "a stadium reservation now needs separate review; the shell must have no ID")


def layout():
    w, h = SIZE
    return ["".join("." if (x, y) in FOYER | FIELD else "T" if (x, y) in TRIM else "B"
                    for x in range(w)) for y in range(h)]


def check_exterior(city_rows, outside):
    # Read-only recheck of the same exterior and forest. Neither is staged.
    report = city.compile_city(city_rows, outside, forest.layout())
    check(report["reference_map_id"] == 7007 and report["map_sha256"] == CITY_SHA and
          report["stadium_forecourts"] == 1 and report["events"] == report["transfers"] == 0 and
          not report["installed"], "requires the exact existing single-facade exterior")
    exterior_stand, exterior_cap = city.MARKS["stadium_approach"], city.CAPS["stadium_approach"]
    sx, sy = exterior_stand
    cx, cy = exterior_cap
    check((cx-sx, cy-sy) == (0, -1) and city_rows[cy][cx] == "X",
          "the exterior stance must face the sealed existing front")
    return {"exterior_reference_map_id": 7007, "interior_map_id": None,
            "opposite_local_facings": ["north", "south"], "enabled": False,
            "world_alignment_verified": False}


def compile_shell(rows, proof, city_rows, outside):
    w, h = SIZE
    check(len(rows) == h and all(len(row) == w and set(row) <= ROLE.keys() for row in rows),
          "unexpected interior tile or shape")
    model = {(x, y): role for y, row in enumerate(rows) for x, role in enumerate(row)}
    check(all(model[p] == "B" for p in CAPS.values()) and
          all(role != "." for (x, y), role in model.items() if x in (0, w-1) or y in (0, h-1)),
          "street and field thresholds must stay sealed")
    check((proof["classification"], proof["frlg_archive"], proof["palette_role"],
           proof["donor_tileset_index"], proof["donor_sheet"], proof["verified_members"]) ==
          ("recorded_author_table_observation_not_mounted", AUTHOR_ARCHIVE_SHA, "7",
           3, "Interior general", MEMBERS) and proof["map_id"] is None and
          proof["portal"] is None and not proof["installation"], "exact inert Kanto interior observation required")
    expect = {name: {"id": tile, "directions_mask": mask, "priority": priority}
              for name, (tile, mask, priority) in zip(("floor", "wall", "trim"), ROLE.values())}
    check(proof["slots"] == expect, "the three verified tile role signatures changed")
    flags = [0] * 761
    for tile, mask, _ in ROLE.values():
        flags[tile] = mask
    tiles = [ROLE[role][0] for role in model.values()] + [0] * (2*w*h)
    dry = dry_cells(w, h, tiles, flags)
    from_foyer, from_field = walk(FOYER_MARKS["street_arrival"], dry), walk(FIELD_MARKS["foyer_return"], dry)
    check(set(from_foyer) == FOYER and set(from_field) == FIELD and not set(from_foyer) & set(from_field) and
          set(FOYER_MARKS.values()) <= FOYER and set(FIELD_MARKS.values()) <= FIELD and dry == FOYER | FIELD,
          "dry foyer and field must stay isolated without an alternate crossing")
    check(CAPS["street"] == (FOYER_MARKS["street_arrival"][0], FOYER_MARKS["street_arrival"][1]+1) and
          CAPS["field"] == (FOYER_MARKS["field_approach"][0], FOYER_MARKS["field_approach"][1]-1) ==
          (FIELD_MARKS["foyer_return"][0], FIELD_MARKS["foyer_return"][1]+1),
          "review opposing local standing coordinates for each blocked threshold")
    pair = check_exterior(city_rows, outside)
    raw = map_bytes(w, h, tiles, 3)
    mounted = loads(raw)
    a = mounted.attrs
    check(mounted.name == "RPG::Map" and (a["@width"], a["@height"]) == SIZE and a["@tileset_id"] == 3 and
          a["@events"] == {} and a["@encounter_list"] == [] and
          not a["@autoplay_bgm"] and not a["@autoplay_bgs"] and
          table_values(a["@data"]) == ((3, w, h, 3), tuple(tiles)), "exact three-layer stadium round trip failed")
    return {"marker": "MAPID_GALAR_B05E_BALLONLEA_STADIUM_SHELL_OK", "size": SIZE,
            "interior_map_id": None, "palette_observation_only": True,
            "foyer_dry_cells": len(FOYER), "field_dry_cells": len(FIELD),
            "dry_landmarks": len(FOYER_MARKS) + len(FIELD_MARKS), "dry_components": 2,
            "foyer_approach_steps": from_foyer[FOYER_MARKS["field_approach"]],
            "shared_opal_bede_field_footprint_only": True, "quiz_battle_or_story_proven": False,
            "blocked_thresholds": len(CAPS), "exterior_pair": pair, "native": False,
            "installed": False, "new_ids": 0, "events": 0, "transfers": 0,
            "map_sha256": sha256(raw).hexdigest()}


def change(rows, at, tile):
    x, y = at
    rows[y] = rows[y][:x] + tile + rows[y][x+1:]


class Contract(unittest.TestCase):
    def setUp(self):
        self.rows, self.proof = layout(), role_observation()
        self.exterior, self.outside = city.layout(), read("galar_route05_source_roles.json")

    def test_idless_layout_stays_one_shared_exterior_and_inert_footprint(self):
        result = compile_shell(self.rows, self.proof, self.exterior, self.outside)
        self.assertEqual(result, compile_shell(layout(), self.proof, city.layout(), self.outside))
        self.assertEqual(result["dry_components"], 2)
        self.assertEqual(result["exterior_pair"]["opposite_local_facings"], ["north", "south"])
        self.assertIsNone(result["interior_map_id"])
        self.assertFalse(result["exterior_pair"]["enabled"] or result["quiz_battle_or_story_proven"])

    def test_refuse_opening_street_or_arena(self):
        for p in CAPS.values():
            with self.subTest(point=p), self.assertRaisesRegex(ValueError, "must stay sealed"):
                self.rows = layout()
                change(self.rows, p, ".")
                compile_shell(self.rows, self.proof, self.exterior, self.outside)

    def test_refuse_bridge_around_blocked_arena_door(self):
        change(self.rows, (17, 13), ".")
        with self.assertRaisesRegex(ValueError, "must stay isolated"):
            compile_shell(self.rows, self.proof, self.exterior, self.outside)

    def test_refuse_exterior_even_if_only_equal_collision_retile(self):
        at = city.MARKS["plaza"]
        x, y = at
        change(self.exterior, at, "," if self.exterior[y][x] != "," else "P")
        with self.assertRaisesRegex(ValueError, "exact existing single-facade exterior"):
            compile_shell(self.rows, self.proof, self.exterior, self.outside)

    def test_refuse_an_unverified_role_or_palette_pin(self):
        bad = deepcopy(self.proof)
        bad["slots"]["wall"]["directions_mask"] = 0
        with self.assertRaisesRegex(ValueError, "role signatures"):
            compile_shell(self.rows, bad, self.exterior, self.outside)
        bad = deepcopy(self.proof)
        bad["verified_members"]["Data/Map007.rxdata"][1] = "0"*64
        with self.assertRaisesRegex(ValueError, "exact inert Kanto interior"):
            compile_shell(self.rows, bad, self.exterior, self.outside)

    def test_refuse_fabricated_interior_reservation(self):
        reg, cat = read("extended_registry.json"), read("galar_lab_candidate.json")
        reservations(reg, cat)
        reg["maps"]["galar:swsh:ballonlea_stadium"] = {"id": 7099, "owner": "galar", "state": "reserved"}
        with self.assertRaisesRegex(ValueError, "shell must have no ID"):
            reservations(reg, cat)


if __name__ == "__main__":
    reservations(read("extended_registry.json"), read("galar_lab_candidate.json"))
    print(json.dumps(compile_shell(layout(), role_observation(), city.layout(),
                                    read("galar_route05_source_roles.json")), sort_keys=True))
    unittest.main(verbosity=2)
