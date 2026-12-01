"""Synthetic read-only checks, not a Windows runtime/gameplay validation."""
from __future__ import annotations

import contextlib
from dataclasses import replace
import hashlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from qa.unified_campaign import preflight
from qa.unified_campaign.johto_mapping import RemapBlocked
from qa.unified_campaign.legacy_save_arrival import Arrival, SlotOrigin, plan_arrival
from server.ruby_marshal import RubyObject, integer


def fixture_marshal(value):
    """Tiny test writer for valid inert RMXP fixture objects."""
    def symbol(value):
        encoded = value.encode("ascii")
        return b":" + integer(len(encoded)) + encoded

    def encode(value):
        if type(value) is int:
            return b"i" + integer(value)
        if isinstance(value, bytes):
            return b'"' + integer(len(value)) + value
        if isinstance(value, dict):
            return b"{" + integer(len(value)) + b"".join(encode(k) + encode(v) for k, v in value.items())
        if isinstance(value, RubyObject):
            return b"o" + symbol(value.name) + integer(len(value.attrs)) + b"".join(
                symbol(k) + encode(v) for k, v in value.attrs.items())
        raise TypeError(f"Unsupported fixture value {type(value).__name__}")

    return b"\x04\x08" + encode(value)


def sha(value):
    return hashlib.sha256(value).hexdigest()


class UnifiedCampaignPreflightTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.game = Path(temp.name).resolve() / "temporary-game-fixture"
        (self.game / "Data").mkdir(parents=True)
        self.put("Game.exe", b"synthetic, never executable")
        self.put("Data/Save01.rxdata", b"synthetic save, not to be opened")
        self.put("Game.rxdata", b"synthetic older save, not to be opened")

    def put(self, rel, contents):
        path = self.game / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(contents if isinstance(contents, bytes) else json.dumps(contents).encode("utf-8"))
        return path

    def native_index(self, entries):
        self.put("Data/MapInfos.rxdata", fixture_marshal({
            mid: RubyObject("RPG::MapInfo", {"@name": name.encode("utf8"), "@parent_id": 0})
            for mid, name in entries.items()
        }))

    def native_map(self, mid):
        return self.put(preflight.map_path(mid), fixture_marshal(RubyObject("RPG::Map", {
            "@width": 3, "@height": 3, "@tileset_id": 1, "@events": {},
            "@fixture_mid": mid,
        })))

    def snapshot(self):
        return {str(path.relative_to(self.game)): sha(path.read_bytes())
                for path in self.game.rglob("*") if path.is_file()}

    def rows(self, report):
        return {row["id"]: row for row in report["maps"]}

    def kanto_receipt(self, *, real_hash_ids=(), override=None):
        joins = {**preflight.rock_destinations(), **preflight.lavender_destinations()}
        filler_keys = [i for i in range(1, 300) if str(i) not in joins][:160]
        mapping = {**{str(sid): position for position, sid in enumerate(filler_keys, 1)}, **joins}
        self.assertEqual(len(mapping), 178)
        self.put(preflight.KANTO_RECEIPT, {
            "schema": 1, "source": "Essentials FRLG 21.1", "maps": mapping,
            "installed_sha256": {
                **{preflight.map_path(mid): sha((self.game / preflight.map_path(mid)).read_bytes())
                   for mid in real_hash_ids}, "Data/Save01.rxdata": "1" * 64,
            }, **(override or {}),
        })
        self.put(preflight.KANTO_MARKER, f"BLUE_KANTO_READY_V1,178,{mapping['7']}\n".encode("ascii"))

    def johto_receipt(self, *, real_hash_ids=(), override=None):
        hashes = {preflight.map_path(mid): "a" * 64 for mid in range(600, 700)}
        hashes.update({preflight.map_path(mid): sha((self.game / preflight.map_path(mid)).read_bytes())
                       for mid in real_hash_ids})
        hashes["../ignored-must-not-be-opened"] = "0" * 64
        self.put(preflight.JOHTO_RECEIPT, {
            "schema": 1, "region": "JOHTO", "status": "EXPERIMENTAL_PRIVATE_UNVERIFIED",
            "source_bundle_sha256": preflight.JOHTO_SOURCE_SHA, "native_gameplay_verified": False,
            "map_ids": list(range(600, 700)), "start": [674, 6, 7],
            "town": [600, 10, 26, 2], "npc": [600, 10, 25, 2], "file_hashes": hashes,
            **(override or {}),
        })
        self.put(preflight.JOHTO_MARKER, (preflight.JOHTO_READY_LINE + "\n").encode("ascii"))

    def test_declared_conflict_vs_orphans_unknown_and_absent(self):
        self.native_index({604: "Synthetic Rock map", 609: "Index only", 802: "Existing Hoenn"})
        for mid in (604, 621, 802):
            self.native_map(mid)
        before = self.snapshot()
        report = preflight.scan(self.game)
        r = self.rows(report)
        self.assertEqual(report["declared_overlap"], list(range(604, 622)))
        self.assertEqual(report["inventory"]["index_only"], [609])
        self.assertEqual(report["inventory"]["file_only"], [621])
        self.assertEqual(r[604]["declared_by"], ["Johto", "Kanto"])
        self.assertEqual(r[604]["ownership"], "unknown")
        self.assertEqual(r[621]["inventory"], "file_only")
        self.assertEqual(r[620]["inventory"], "absent_not_assessed")
        self.assertFalse(r[802]["declared_by"])
        self.assertEqual(report["allocations"], [])
        self.assertFalse(report["safe_to_merge"])
        self.assertFalse(report["playable_verified"])
        self.assertEqual(before, self.snapshot())

    def test_kanto_claims_require_matching_sha_not_just_receipt_entry(self):
        self.native_index({604: "Synthetic Kanto", 609: "Unknown"})
        self.native_map(604)
        self.native_map(609)
        self.kanto_receipt(real_hash_ids=(604,))
        rows = self.rows(preflight.scan(self.game))
        self.assertEqual(rows[604]["receipt_hash_matched"], ["Kanto"])
        self.assertEqual(rows[609]["claimed_by_receipt"], ["Kanto"])
        self.assertEqual(rows[609]["receipt_hash_matched"], [])

    def test_johto_receipt_hash_only_counts_files_with_johto_index_label(self):
        self.native_index({604: "[Johto preview] Goldenrod", 609: "[Kanto] Lavender"})
        self.native_map(604)
        self.native_map(609)
        self.johto_receipt(real_hash_ids=(604, 609))
        before = self.snapshot()
        report = preflight.scan(self.game, johto_receipt=self.game / preflight.JOHTO_RECEIPT)
        rows = self.rows(report)
        self.assertEqual(rows[604]["receipt_hash_matched"], ["Johto"])
        self.assertEqual(rows[609]["receipt_hash_matched"], [])
        self.assertEqual(report["receipt_evidence"]["Johto"]["state"], "partial_or_drifted")
        self.assertEqual(before, self.snapshot())

    def test_forged_pin_and_external_receipt_rejected(self):
        self.native_index({604: "[Johto preview] Goldenrod"})
        self.native_map(604)
        self.johto_receipt(real_hash_ids=(604,), override={"source_bundle_sha256": "0" * 64})
        report = preflight.scan(self.game)
        self.assertIn("Johto", report["receipt_errors"])
        self.assertEqual(self.rows(report)[604]["ownership"], "unknown")
        report = preflight.scan(self.game, johto_receipt=self.game / "untrusted.json")
        self.assertIn("Johto", report["receipt_errors"])

    def test_ambiguous_receipts_never_choose_a_winner(self):
        self.native_index({604: "[Johto preview] Goldenrod"})
        self.native_map(604)
        self.kanto_receipt(real_hash_ids=(604,))
        self.johto_receipt(real_hash_ids=(604,))
        report = preflight.scan(self.game)
        self.assertIn("AMBIGUOUS_RECEIPT_OWNERSHIP", report["blocking_reasons"])
        self.assertEqual(self.rows(report)[604]["ownership"], "conflicting_receipt_evidence")

    def test_legacy_slot_keeps_kanto_position_with_old_and_staged_receipts(self):
        self.native_index({604: "Rota 9"})
        self.native_map(604)
        self.kanto_receipt(real_hash_ids=(604,))
        before = self.snapshot()
        slot = b"synthetic old slot 604,1,1,2"
        point = (604, 1, 1, 2)
        revision = "a" * 40
        old = SlotOrigin(sha(slot), revision, before[str(Path("Data/MapInfos.rxdata"))],
                         before[str(Path(preflight.KANTO_RECEIPT))],
                         before[str(Path(preflight.map_path(604)))], "Kanto", "ROUTE_9", point)
        dest = Arrival("Kanto", "ROUTE_9", old.map_sha256, point)
        kwargs = dict(revision=revision, slot_bytes=slot, position=point, origin=old, verify_passable=lambda _: True)
        self.assertEqual(plan_arrival(self.game, self.game, arrival=dest, **kwargs), point)
        with self.assertRaisesRegex(RemapBlocked, "protected_kanto_save_position"):
            plan_arrival(self.game, self.game, arrival=replace(dest, point=(604, 1, 2, 2)), **kwargs)
        self.assertEqual(before, self.snapshot())

    def test_legacy_slot_requires_provenance_and_a_verified_johto_destination(self):
        self.native_index({604: "[Johto preview] Synthetic origin"})
        self.native_map(604)
        self.johto_receipt(real_hash_ids=(604,))
        source = self.game
        origin_files = self.snapshot()
        self.game = source.parent / "staged-fixture"
        (self.game / "Data").mkdir(parents=True)
        self.native_index({390: "Synthetic destination"})
        staged_map = self.native_map(390)
        staged_before = self.snapshot()
        slot = b"synthetic old slot 604,1,1,2"
        revision = "b" * 40
        old = SlotOrigin(sha(slot), revision, origin_files[str(Path("Data/MapInfos.rxdata"))],
                         origin_files[str(Path(preflight.JOHTO_RECEIPT))],
                         origin_files[str(Path(preflight.map_path(604)))], "Johto", "QA_SAME_ROOM", (604, 1, 1, 2))
        dest = Arrival("Johto", old.symbol, sha(staged_map.read_bytes()), (390, 2, 1, 2))
        kwargs = dict(revision=revision, slot_bytes=slot, position=(604, 1, 1, 2), origin=old,
                      arrival=dest, verify_passable=lambda arrival: arrival == dest)
        self.assertEqual(plan_arrival(source, self.game, **kwargs), dest.point)
        self.assertEqual(plan_arrival(source, self.game, **kwargs), dest.point)
        cases = (
            (dict(origin=None), "unverified_legacy_slot_origin"),
            (dict(slot_bytes=b"other synthetic slot"), "unverified_legacy_slot_origin"),
            (dict(position=(604, 2, 1, 2)), "unverified_legacy_slot_origin"),
            (dict(origin=replace(old, index_sha256="c" * 64)), "unverified_legacy_map_owner"),
            (dict(origin=replace(old, receipt_sha256="c" * 64)), "legacy_profile_evidence_changed"),
            (dict(arrival=replace(dest, symbol="WRONG_ROOM")), "unverified_destination_identity"),
            (dict(arrival=replace(dest, point=(621, 2, 1, 2))), "protected_destination"),
            (dict(arrival=replace(dest, map_sha256="c" * 64)), "unverified_destination_map"),
            (dict(arrival=replace(dest, point=(390, 3, 1, 2))), "destination_arrival_not_passable"),
            (dict(verify_passable=lambda _: False), "destination_arrival_not_passable"),
        )
        for change, reason in cases:
            with self.subTest(reason=reason), self.assertRaisesRegex(RemapBlocked, reason):
                plan_arrival(source, self.game, **(kwargs | change))
        self.assertEqual(staged_before, self.snapshot())
        self.game = source
        self.assertEqual(origin_files, self.snapshot())

    def test_missing_or_invalid_native_index_and_unsafe_paths(self):
        with self.assertRaises(FileNotFoundError):
            preflight.scan(self.game)
        self.put("Data/MapInfos.rxdata", b"invalid marshal data")
        with self.assertRaises(ValueError):
            preflight.scan(self.game)
        self.native_index({604: "Synthetic Kanto"})
        self.put("Data/Map0604.rxdata", b"non-canonical")
        with self.assertRaises(ValueError):
            preflight.scan(self.game)
        (self.game / "Data/Map0604.rxdata").unlink()
        self.native_map(604)
        self.put("Johto pilot.json", {})
        with self.assertRaises(ValueError):
            preflight.scan(self.game)

    def test_symlink_does_not_get_followed(self):
        self.native_index({604: "Synthetic Kanto"})
        try:
            (self.game / "Data/Map604.rxdata").symlink_to(self.game / "Data/Save01.rxdata")
        except (OSError, NotImplementedError):
            self.skipTest("Simbolic links unavailable in this fixture environment")
        with self.assertRaises(ValueError):
            preflight.scan(self.game)

    def test_save_and_unknown_receipt_paths_are_not_opened(self):
        self.native_index({604: "[Johto preview] Goldenrod"})
        self.native_map(604)
        self.kanto_receipt(real_hash_ids=(604,))
        self.johto_receipt(real_hash_ids=(604,))
        original = Path.open
        seen = []

        def observed_open(path, *args, **kwargs):
            seen.append(path.relative_to(self.game).as_posix())
            return original(path, *args, **kwargs)

        with patch.object(Path, "open", observed_open):
            preflight.scan(self.game)
        self.assertIn("Data/Map604.rxdata", seen)
        self.assertNotIn("Game.exe", seen)
        self.assertNotIn("Game.rxdata", seen)
        self.assertNotIn("Data/Save01.rxdata", seen)
        self.assertNotIn("../ignored-must-not-be-opened", seen)

    def test_cli_requires_game_and_fails_closed_as_machine_readable_json(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            preflight.main([])
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            code = preflight.main(["--game", str(self.game)])
        self.assertEqual(code, 2)
        report = json.loads(stdout.getvalue())
        self.assertEqual(report["status"], "BLOCKED_INVALID_INVENTORY")
        self.assertFalse(report["safe_to_merge"])
        self.assertNotIn(str(self.game), stdout.getvalue())

    def test_pure_helper_accepts_neutral_scopes_never_allocates(self):
        rows = preflight.classify({20}, {20, 21}, {"X": [20, 22], "Y": [20]}, {"X": [20]}, {"X": [20]})
        self.assertEqual([r["id"] for r in rows], [20, 21, 22])
        self.assertEqual(rows[2]["inventory"], "absent_not_assessed")
        with self.assertRaises(ValueError):
            preflight.classify({20}, set(), {}, {"X": [20]}, {"X": [20]})


if __name__ == "__main__":
    unittest.main()
