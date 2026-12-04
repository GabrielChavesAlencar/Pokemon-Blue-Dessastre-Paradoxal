"""Native Ruby Marshal fixtures for Johto J16/J19 source projection."""
from dataclasses import replace
import hashlib
import os
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "regions"))
from build_johto_events import event_page, ruby
from johto_authored_well import _warp
import johto_j19_mapid_bindings as registry
import johto_j19_mapid_static_references as projection
from johto_blackthorn_approach import serialize_reviewed_map


@unittest.skipUnless(os.environ.get("JOHTO_MAPID_REFERENCE_LEDGER"), "Reviewed MapID Lab ledger not staged")
class JohtoJ16J19NativeProjectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ledger = Path(os.environ["JOHTO_MAPID_REFERENCE_LEDGER"]).read_bytes()
        cls.ids = {role: mid for (role, _, _), mid in zip(registry.SOURCE_ROLES,
                      (627, 628, 668, 669, 550, 551, 552, 590, 675, 676, 677), strict=True)}
        cls.extended = {row.role: row.map_id for row in registry.bindings_from_reviewed_ledger(cls.ledger)}

    @staticmethod
    def add(room, name, page, *, at=(1, 1)):
        events = room.attrs["@events"]
        eid = len(events) + 1
        events[eid] = ruby("RPG::Event", id=eid, name=name.encode("ascii"),
                           x=at[0], y=at[1], pages=[page])
        return events[eid]

    def native_fixture(self):
        return {role: ruby("RPG::Map", width=40, height=32, tileset_id=23, events={})
                for role in self.ids}

    def material(self, rooms, eol="\n"):
        native = {self.ids[role]: serialize_reviewed_map(room) for role, room in rooms.items()}
        reviews = tuple(projection.LegacyMapReview(role, source, self.ids[role],
                            hashlib.sha256(native[self.ids[role]]).hexdigest())
                        for role, source, _ in registry.SOURCE_ROLES)
        metadata = "".join(f"[{self.ids[role]:03d}]\nName = {label}\nSnapEdges = true\nBicycle = false\n\n"
                           for role, label in zip(projection.DEPTHS, projection.LABELS, strict=True))
        return dict(ledger=self.ledger, legacy_reviews=reviews, legacy_maps=native,
                    pbs={projection.METADATA: metadata.replace("\n", eol).encode()})

    def test_all_twelve_legacy_returns_project_only_the_typed_map_slot(self):
        rooms = self.native_fixture()
        expected = {}
        for k, (name, (origin, target)) in enumerate(projection.STATIC_RETURN_EDGES.items(), 2):
            args = [0, self.ids[target], k, 17, (2, 4, 6, 8)[k % 4], 0]
            event = self.add(rooms[origin], name, _warp(self.ids[target], (k, 17), args[4]), at=(k, 16))
            expected[name] = (event.attrs["@id"], origin, target, tuple(args))
        inputs = self.material(rooms)
        before = (dict(inputs["legacy_maps"]), dict(inputs["pbs"]))
        result = projection.project_static_references(**inputs)
        self.assertFalse(result["can_install"])
        self.assertEqual(result["status"], "JOHTO_J16_J19_STATIC_REFERENCES_ONLY")
        self.assertEqual(len(result["doors"]), 12)
        self.assertEqual(result["deferred"], ())
        self.assertFalse(result["absent_static_doors"])
        self.assertEqual((inputs["legacy_maps"], inputs["pbs"]), before)
        for patch in result["doors"]:
            eid, origin, target, orig = expected[patch.event_name]
            self.assertEqual((patch.event_id, patch.role, patch.stable_host_map_id), (eid, origin, self.extended[origin]))
            self.assertEqual((patch.page_index, patch.command_index, patch.trigger), (0, 0, (orig[2], 16)))
            self.assertEqual(patch.original_parameters, orig)
            self.assertEqual(patch.stable_parameters, (0, self.extended[target], *orig[2:]))
            self.assertEqual(patch.staged_sha256, hashlib.sha256(before[0][patch.original_host_map_id]).hexdigest())

    def test_ice_metadata_headers_only_and_line_endings_preserved(self):
        for ending in ("\n", "\r\n"):
            with self.subTest(ending=ending):
                inputs = self.material(self.native_fixture(), ending)
                result = projection.project_static_references(**inputs)
                original, updated = inputs["pbs"][projection.METADATA], result["pbs"][projection.METADATA]
                self.assertEqual(re.findall(rb"(?m)^\[([0-9]+)\]", updated), [b"1056", b"1057", b"1058"])
                strip_headers = lambda raw: re.sub(rb"(?m)^\[[0-9]+\]", b"[]", raw)
                self.assertEqual(strip_headers(original), strip_headers(updated))

    def test_dormant_dynamic_external_edges_not_projected_or_invented(self):
        rooms = self.native_fixture()
        self.add(rooms[projection.R44], "JH_J16_R44_BACK_TO_MAHOGANY", _warp(644, (5, 7), 4))
        self.add(rooms[projection.WEST], "Unknown native transfer", _warp(self.ids[projection.EAST], (5, 7), 4))
        self.add(rooms[projection.R46], "JH_J19_DARK_CAVE_GO1",
                 event_page(script="BlueJohtoDarkCave.enter(1)", touch=True))
        result = projection.project_static_references(**self.material(rooms))
        self.assertEqual(result["doors"], ())
        self.assertIn("JH_J19_DARK_CAVE_BACK1", result["absent_static_doors"])
        self.assertEqual({d.event_name: d.reason for d in result["deferred"]}, {
            "JH_J16_R44_BACK_TO_MAHOGANY": "transfer_not_whitelisted",
            "Unknown native transfer": "transfer_not_whitelisted",
            "JH_J19_DARK_CAVE_GO1": "runtime_registration_not_projected",
        })

    def test_wrong_host_or_target_dynamic_conditions_duplicates_and_bounds_refused(self):
        name = "JH_J16_BLACKTHORN_BACK4"
        for issue in ("wrong-host", "wrong-target", "variable", "conditional", "duplicate", "bounds", "event-id", "multi-page"):
            with self.subTest(issue=issue):
                rooms = self.native_fixture()
                target = projection.WEST if issue == "wrong-target" else projection.R45
                page = _warp(self.ids[target], (40 if issue == "bounds" else 5, 6), 4)
                if issue == "variable":
                    page.attrs["@list"][0].attrs["@parameters"][0] = 1
                if issue == "conditional":
                    page.attrs["@condition"].attrs["@self_switch_valid"] = True
                room = rooms[projection.WEST if issue == "wrong-host" else projection.EAST]
                event = self.add(room, name, page)
                if issue == "duplicate":
                    self.add(room, name, page)
                if issue == "event-id":
                    event.attrs["@id"] = 22
                if issue == "multi-page":
                    event.attrs["@pages"].append(page)
                with self.assertRaises(ValueError):
                    projection.project_static_references(**self.material(rooms))

    def test_byte_ownership_and_exact_pbs_fail_closed(self):
        for issue in ("altered", "foreign-id", "fake-source", "pbs-connection", "unknown-pbs-field"):
            with self.subTest(issue=issue):
                inputs = self.material(self.native_fixture())
                first, *tail = inputs["legacy_reviews"]
                if issue == "altered":
                    inputs["legacy_maps"][first.map_id] += b"altered"
                elif issue == "foreign-id":
                    inputs["legacy_reviews"] = (replace(first, map_id=609), *tail)
                elif issue == "fake-source":
                    inputs["legacy_reviews"] = (replace(first, source_id=139), *tail)
                elif issue == "pbs-connection":
                    inputs["pbs"]["PBS/map_connections_johto.txt"] = b"627,North,0,628,South,0\n"
                elif issue == "unknown-pbs-field":
                    inputs["pbs"][projection.METADATA] += b"TeleportDestination = 628,9,9\n"
                with self.assertRaises(ValueError):
                    projection.project_static_references(**inputs)


if __name__ == "__main__":
    unittest.main()
