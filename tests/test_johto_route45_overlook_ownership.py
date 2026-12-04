"""Detached identity and composition tests. No Game.exe or production assets."""
from copy import deepcopy
import hashlib
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "regions"))
import johto_blackthorn_approach as j16
import johto_dark_cave_access as cave
import johto_route45_overlook as spur


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


class JohtoRoute45OverlookOwnershipTests(unittest.TestCase):
    def setUp(self):
        self.review = spur.Review(
            join=(2, 2), overlook=(5, 2), footprint=frozenset({(3, 2), (4, 2), (5, 2)}),
            reviewed_blocked_chips=frozenset({1}), reviewed_dry_tags=frozenset({1}),
        )

    def plan(self, ids):
        room = lambda data: SimpleNamespace(data=data)
        maps = {mid: room(role.encode()) for role, mid in ids.items()}
        rows = [
            {"symbol": role, "source_id": spur.SOURCE[role], "destination_id": mid}
            for role, mid in ids.items()
        ]
        city, route45, route46 = (ids[role] for role in (spur.CITY, spur.R45, spur.R46))
        links = [None, None, [city, 3, [9, 1], [route45, 4, 1, 2]],
                 [route45, 4, [5, 10], [route46, 4, 2, 2]]]
        if spur.CAVE in ids:
            links.append([route45, 5, [5, 11], [ids[spur.CAVE], 4, 2, 2]])
        registration = {"method": "BlueJohtoBlackthornApproach.register", "links": links}
        historical = [[role, mid, digest(maps[mid].data)] for role, mid in ids.items() if mid in spur.PROTECTED]
        if historical:
            registration.update(isolated_review={"scope": j16.SCOPE, "copies": historical},
                                needs_reviewed_isolated_root=True)
        plan = {"ready": False, "preserves_ice_west_and_legacy": True, "no_waterfall_or_clair": True,
                "logical_ids": ids, "maps": maps, "side_routes": tuple(r for r in ids if r != spur.CITY),
                "pending_registration": registration}
        return plan, rows

    def build(self, plan, rows):
        city, r45 = [plan["logical_ids"][role] for role in (spur.CITY, spur.R45)]
        def native_back(_room, name):
            index = int(name[-1])
            args = [0, city if index == 2 else r45, 6, 8, 2, 0]
            return SimpleNamespace(attrs={"@pages": [
                SimpleNamespace(attrs={"@list": [SimpleNamespace(attrs={"@parameters": args})]})
            ]})
        with (patch.object(spur, "_event_script"), patch.object(spur, "_event", side_effect=native_back),
              patch.object(spur, "_exact_transfer", return_value=(6, 6)),
              patch.object(spur, "serialize", side_effect=lambda room: room.data),
              patch.object(j16, "serialize_reviewed_map", side_effect=lambda room: room.data),
              patch.object(spur, "_overlook_data", return_value=SimpleNamespace(data=b"new terrain"))):
            return spur.build(blackthorn_approach=plan, stage_rows=rows, native_tilesets=[], review=self.review)

    def test_detached_r45_only_refreshes_own_hash(self):
        plan, rows = self.plan({spur.CITY: 590, spur.R45: 675, spur.R46: 677, spur.CAVE: 676})
        before = deepcopy(plan)
        out = self.build(plan, rows)
        self.assertEqual(plan, before)
        self.assertEqual(list(out["maps"]), [675])
        self.assertEqual(out["pending_registration"]["isolated_review"]["copies"], [
            [spur.R45, 675, digest(b"new terrain")],
            [spur.R46, 677, digest(spur.R46.encode())],
            [spur.CAVE, 676, digest(spur.CAVE.encode())],
        ])
        self.assertEqual(out["pending_registration"]["links"], before["pending_registration"]["links"])
        self.assertTrue(out["pending_registration"]["needs_reviewed_isolated_root"])
        self.assertNotIn("reviewed_root", out["pending_registration"]["isolated_review"])
        self.assertIs(out["ready"], False)
        self.assertEqual(out["files"], {})

    def test_fails_closed_for_unproved_or_tampered_historical_maps(self):
        for invalidate in ("missing", "ambiguous", "duplicate", "altered", "wrong_scope", "wrong_role"):
            with self.subTest(invalidate=invalidate):
                plan, rows = self.plan({spur.CITY: 590, spur.R45: 675, spur.R46: 677})
                reg = plan["pending_registration"]
                token = reg["isolated_review"]
                if invalidate == "missing":
                    del reg["isolated_review"]
                elif invalidate == "ambiguous":
                    rows.append({"symbol": "OTHER", "source_id": 1, "destination_id": 675})
                elif invalidate == "duplicate":
                    token["copies"][1] = token["copies"][0][:]
                elif invalidate == "altered":
                    plan["maps"][677].data = b"unreviewed bytes"
                elif invalidate == "wrong_scope":
                    token["scope"] = "LIVE_GAME"
                elif invalidate == "wrong_role":
                    token["copies"][0][0] = spur.CAVE
                with self.assertRaises(ValueError):
                    self.build(plan, rows)

    def test_refuses_kanto_even_when_hash_matches(self):
        plan, rows = self.plan({spur.CITY: 590, spur.R45: 609, spur.R46: 677})
        with self.assertRaisesRegex(ValueError, "Kanto"):
            self.build(plan, rows)

    def test_original_nonhistorical_path_has_no_detached_registration(self):
        plan, rows = self.plan({spur.CITY: 590, spur.R45: 591, spur.R46: 592})
        out = self.build(plan, rows)
        self.assertNotIn("pending_registration", out)
        self.assertEqual(list(out["maps"]), [591])

    def test_unmodified_historical_neighbor_still_requires_the_original_review(self):
        plan, rows = self.plan({spur.CITY: 590, spur.R45: 591, spur.R46: 677})
        out = self.build(plan, rows)
        self.assertEqual(out["pending_registration"], plan["pending_registration"])
        self.assertIsNot(out["pending_registration"], plan["pending_registration"])


class JohtoDarkCaveDetachedTests(unittest.TestCase):
    def inputs(self, with_blackthorn=True):
        early = cave.Passage(
            outside=cave.Endpoint((1, 2), (1, 1), 8),
            inside=cave.Endpoint((9, 8), (9, 7), 8),
            outside_walk=((1, 1),), inside_walk=((9, 7),),
        )
        rows = [{"symbol": role, "source_id": cave.ORIGIN[role], "destination_id": mid}
                for role, mid in cave.LEGACY.items()]
        maps = {mid: SimpleNamespace(attrs={"@events": {}}) for mid in cave.LEGACY.values()}
        ids = dict(cave.LEGACY)
        plan = None
        if with_blackthorn:
            plan, side_rows = JohtoRoute45OverlookOwnershipTests().plan(
                {spur.CITY: 590, spur.R45: 675, spur.R46: 677, spur.CAVE: 676})
            ids.update({r: plan["logical_ids"][r] for r in (spur.R45, spur.R46, spur.CAVE)})
            rows.extend(side_rows)
        return dict(source_rows=rows, registry=ids, effective_maps=maps, effective_pbs={},
                    native_tilesets=[], dry_tags=frozenset({1}), reviewed_water_tags=frozenset(),
                    early=early, blackthorn=plan)

    def build(self, inputs):
        go4 = SimpleNamespace(attrs={"@id": 5, "@x": 5, "@y": 11})
        def add(room, name, _point, _page):
            if hasattr(room, "data"):
                room.data += name.encode()
            return SimpleNamespace(attrs={"@id": 1})
        with (patch.object(j16, "serialize_reviewed_map", side_effect=lambda room: room.data),
              patch.object(cave, "serialize", side_effect=lambda room: room.data),
              patch.object(cave, "_independent"),
              patch.object(cave, "_map_event", return_value=go4),
              patch.object(cave, "_transfer") as transfer,
              patch.object(cave, "_ensure_geometry"),
              patch.object(cave, "_reject_native_shortcuts"),
              patch.object(cave, "event_page"), patch.object(cave, "_warp"),
              patch.object(cave, "add_event", side_effect=add) as added):
            result = cave.build(**inputs)
            return result, transfer, added

    def test_early_west_mouth_keeps_reviewed_east_unmodified(self):
        data = self.inputs()
        before = deepcopy(data["blackthorn"])
        result, transfer, added = self.build(data)
        self.assertTrue(result["existing_east_preserved"])
        self.assertTrue(result["no_intersector_path"])
        self.assertFalse(result["ready"])
        self.assertFalse(result["r46_staged_conditionally"])
        self.assertSetEqual(set(result["maps"]), {627, 628})
        self.assertEqual(result["pending_registration"]["links"], [[627, 1, [1, 2], [628, 9, 7, 8]]])
        self.assertEqual(data["blackthorn"], before)
        transfer.assert_called_once_with(data["blackthorn"]["maps"][676], cave.APPROACH + "BACK4", 675)
        self.assertEqual(added.call_count, 2)

    def test_unproved_east_fails_closed(self):
        data = self.inputs()
        data["blackthorn"]["maps"][676].data = b"tampered"
        with self.assertRaisesRegex(ValueError, "bytes"):
            self.build(data)
    def test_route46_only_reseals_its_own_detached_map(self):
        data = self.inputs()
        before = deepcopy(data["blackthorn"])
        data.update(late=cave.Passage(
            outside=cave.Endpoint((2, 1), (2, 2), 2),
            inside=cave.Endpoint((8, 4), (8, 5), 2),
            outside_walk=((2, 2),), inside_walk=((8, 5),),
        ), reviewed_water_tags=frozenset({5}))
        result, transfer, added = self.build(data)
        self.assertSetEqual(set(result["maps"]), {627, 628, 677})
        self.assertTrue(result["r46_staged_conditionally"])
        self.assertTrue(result["no_intersector_path"])
        self.assertEqual(result["pending_registration"]["links"][-1], [677, 1, [2, 1], [628, 8, 5, 2]])
        old_cert = before["pending_registration"]["isolated_review"]
        new_cert = result["prerequisite_registration"]["isolated_review"]
        self.assertEqual(new_cert["scope"], old_cert["scope"])
        for row, previous in zip(new_cert["copies"], old_cert["copies"], strict=True):
            self.assertEqual(row[:2], previous[:2])
            self.assertEqual(row[2], digest(result["maps"][677].data) if row[1] == 677 else previous[2])
        self.assertEqual(data["blackthorn"], before)
        self.assertFalse(result["ready"])
        self.assertEqual(added.call_count, 4)
        transfer.assert_called_once()

    def test_existing_west_only_path_still_works(self):
        result, transfer, _added = self.build(self.inputs(with_blackthorn=False))
        self.assertFalse(result["existing_east_preserved"])
        self.assertSetEqual(set(result["maps"]), {627, 628})
        transfer.assert_not_called()


if __name__ == "__main__":
    unittest.main()
