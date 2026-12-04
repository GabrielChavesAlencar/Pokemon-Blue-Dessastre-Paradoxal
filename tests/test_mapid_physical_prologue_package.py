import copy
from hashlib import sha256
import unittest

from scripts.mapid_windows.physical_prologue_package import SHAPES, checked_shared_tables, draft_overlay, draft_package


def fixture():
    # Scratch identities; never supplied to an actual install provider.
    before = set(range(1, 980))
    owners = {mid for ids, _ in SHAPES.values() for mid in ids} - {1074}
    before |= owners | {9001}
    assert len(before) == 990
    regions = {r: {"spawn": [start, 5, 7, 2],
                   "maps": {f"Data/Map{mid}.rxdata": bytes((4, 8)) + str(mid).encode() for mid in ids}}
               for r, (ids, start) in SHAPES.items()}
    return {"baseline_ids": sorted(before), "composed_ids": sorted(before | {1074}), "regions": regions}


class DraftTests(unittest.TestCase):
    def test_valid_is_never_installable(self):
        doc = draft_package(**fixture())
        self.assertEqual(doc["added"], [1074])
        for key in ("native_verified", "installable", "title_enabled"):
            self.assertFalse(doc[key])
        self.assertEqual(set(doc["regions"]), set(SHAPES))

    def test_mismatched_sets_even_with_right_counts(self):
        for values in ([1075, 1074], [1074, 1075]):
            f = fixture()
            f["composed_ids"].remove(values[0] if values[0] in f["composed_ids"] else 11)
            f["composed_ids"].append(values[1])
            with self.assertRaises(ValueError):
                draft_package(**f)

    def test_reject_unauthenticated_edits_to_existing_foreign_maps(self):
        for foreign in ("Data/Map3004.rxdata", "Data/Map9001.rxdata", "Data/Map1075.rxdata",
                        "Data/MapInfos.rxdata", "../Data/Map1002.rxdata", "Data/Map01002.rxdata"):
            f = fixture()
            f["regions"]["JOHTO"]["maps"][foreign] = bytes((4, 8, 1))
            with self.assertRaises(ValueError):
                draft_package(**f)

    def test_wrong_spawn_or_missing_scene(self):
        for change in ("spawn", "maps", "region"):
            f = fixture()
            if change == "spawn":
                f["regions"]["HOENN"]["spawn"][0] = 2000
            elif change == "maps":
                f["regions"]["SINNOH"]["maps"].pop("Data/Map3009.rxdata")
            else:
                f["regions"].pop("HOENN")
            with self.assertRaises(ValueError):
                draft_package(**f)

    def test_exact_leases_and_input_preserved(self):
        f = fixture()
        paths = {k for z in f["regions"].values() for k in z["maps"]}
        new_path = "Data/Map1074.rxdata"
        f["old_maps"] = {k: bytes((4, 8, 99)) + k.encode() for k in paths - {new_path}}
        f["leases"] = {k: sha256(v).hexdigest() for k, v in f["old_maps"].items()}
        f["leases"][new_path] = None
        before = copy.deepcopy(f)
        maps, report = draft_overlay(**f)
        self.assertEqual(set(maps), paths)
        self.assertEqual(f, before)
        self.assertFalse(report["installable"])
        for corrupt in ("foreign_lease", "existing_new", "modified_old"):
            bad = copy.deepcopy(f)
            if corrupt == "foreign_lease":
                bad["leases"]["Data/Map3004.rxdata"] = None
            elif corrupt == "existing_new":
                bad["old_maps"][new_path] = bytes((4, 8, 7))
            else:
                bad["old_maps"]["Data/Map1002.rxdata"] += b"drift"
            with self.assertRaises(ValueError):
                draft_overlay(**bad)

    def test_index_and_tileset_delta_only(self):
        from scripts.regions.stage import serialize
        from server.ruby_marshal import RubyObject
        f = fixture()
        before = {i: RubyObject("RPG::MapInfo", {"@name": b"old", "@parent_id": 0})
                  for i in f["baseline_ids"]}
        after = before | {1074: RubyObject("RPG::MapInfo", {
            "@name": b"BlueLab_johto_Elm Laboratory", "@parent_id": 1002})}
        tiles = [None, RubyObject("RPG::Tileset", {"@id": 1})]
        new = tiles + [RubyObject("RPG::Tileset", {"@id": 2, "@tileset_name": b"BLUE_JOHTO_ELM_INSIDE"})]
        room = RubyObject("RPG::Map", {"@tileset_id": 2})
        def check(a=after, t=new, l=room):
            return checked_shared_tables(*(serialize(c) for c in [before, a, tiles, t, l]))
        self.assertEqual(check(), (tuple(f["baseline_ids"]), tuple(f["composed_ids"]), 2))
        with self.assertRaises(ValueError):
            check(a=after | {9001: RubyObject("RPG::MapInfo", {"@name": b"moved"})})
        with self.assertRaises(ValueError):
            check(t=[None, RubyObject("RPG::Tileset", {"@id": 1, "@name": b"changed"}),new[2]])
        with self.assertRaises(ValueError):
            check(l=RubyObject("RPG::Map", {"@tileset_id": 1}))


if __name__ == "__main__":
    unittest.main()
