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
            registration.update(isolated_review={"scope": spur.SCOPE, "copies": historical},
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


if __name__ == "__main__":
    unittest.main()
