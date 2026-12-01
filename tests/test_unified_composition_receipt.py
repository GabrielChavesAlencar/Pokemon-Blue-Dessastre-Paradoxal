import copy
import unittest

from qa.unified_campaign.composition_receipt import (
    DONOR_SHA256, PROOF_ROLES, build_receipt, verify_receipt,
)
from qa.unified_campaign.johto_mapping import RemapBlocked, RemapPlan


class ReceiptTest(unittest.TestCase):
    def setUp(self):
        self.plan = RemapPlan([(604, 374), (605, 375)], allowed_external=[170])
        self.data = dict(donor_archive=DONOR_SHA256, donor_maps={604: "a"*64, 605: "b"*64},
                         target_occupied=[604, 170], target_mapinfos="c"*64, target_tilesets="d"*64,
                         protected_maps={170: "e"*64, 604: "f"*64},
                         staged_protected={170: "e"*64, 604: "f"*64},
                         staged_maps={374: "0"*64, 375: "1"*64},
                         staged_shared={k: "2"*64 for k in PROOF_ROLES})

    def build(self, **edits):
        return build_receipt(self.plan, **(self.data | edits))

    def test_deterministic_only_staging_no_release(self):
        r = self.build()
        self.assertEqual(r, self.build(target_occupied=[170, 604]))
        self.assertFalse(r["payload"]["release_authorized"])
        self.assertEqual(r["payload"]["target"]["protected_maps"][1][0], 604)
        self.assertEqual(r["payload"]["remapped_maps"][0][:2], [604, 374])
        self.assertEqual(verify_receipt(r, self.plan, **self.data), r)

    def test_detects_stale_or_edited_evidence(self):
        r = self.build()
        for evidence in [dict(target_mapinfos="3"*64),dict(protected_maps={170:"e"*64,604:"3"*64},staged_protected={170:"e"*64,604:"3"*64}),
                         dict(staged_maps={374:"4"*64,375:"1"*64})]:
            with self.subTest(evidence=evidence), self.assertRaisesRegex(RemapBlocked,"evidence_mismatch"):
                verify_receipt(r, self.plan, **(self.data | evidence))
        altered = copy.deepcopy(r)
        altered["payload"]["release_authorized"] = 0
        with self.assertRaisesRegex(RemapBlocked,"evidence_mismatch"):
            verify_receipt(altered, self.plan, **self.data)

    def test_must_not_overwrite_an_occupied_map(self):
        with self.assertRaisesRegex(RemapBlocked,"destination_occupied"):
            self.build(target_occupied=[604,170,374])

    def test_protected_maps_must_match_target_bytes(self):
        with self.assertRaisesRegex(RemapBlocked,"protected_map_content_changed"):
            self.build(staged_protected={170:"e"*64,604:"3"*64})

    def test_external_must_exist_in_the_target(self):
        with self.assertRaisesRegex(RemapBlocked,"external_endpoint_not_in_census"):
            self.build(target_occupied=[604])

    def test_missing_or_extra_scope_is_rejected(self):
        for override in [dict(donor_maps={604:"a"*64}), dict(staged_maps={374:"a"*64,375:"a"*64,376:"a"*64}),
                         dict(protected_maps={170:"a"*64}), dict(staged_shared={})]:
            with self.subTest(override=override), self.assertRaisesRegex(RemapBlocked,"scope_mismatch"):
                self.build(**override)

    def test_invalid_archive_inventory_and_digest(self):
        for override in [dict(donor_archive="a"*64),dict(target_occupied=[]),
                         dict(target_occupied=[True,170]),dict(target_occupied=[170,170,604]),
                         dict(target_tilesets="invalid")]:
            with self.subTest(override=override), self.assertRaises(RemapBlocked):
                self.build(**override)
