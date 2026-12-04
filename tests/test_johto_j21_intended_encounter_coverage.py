"""J21 source-only verification with actual Johto producers, no game data."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts/regions"))
import build_johto_routes_stage10 as routes
import johto_corridor_encounters as corridor
from johto_qa import pbs_headers
from johto_j21_authored_encounter_check import verify_authored_fragments
from johto_j21_encounter_receipt import compare


ROUTES = "PBS/encounters_johto_routes.txt"
CORRIDOR = "PBS/encounters_johto_azalea_corridor.txt"


def generate_sources():
    spec = json.loads((ROOT / "data/regions/johto-stage10-routes.json").read_text("utf-8"))
    species = {slot[1] for row in spec["routes"] for k in ("land", "night") for slot in row[k]}
    species |= {slot[0] for row in spec["trainers"] for k in ("normal", "master") for slot in row[k]}
    # Minimal inert text files satisfy source learnset lookups only.
    with tempfile.TemporaryDirectory(prefix="johto-j21-source-") as temporary:
        output = Path(temporary)
        pbs = output / "PBS"
        pbs.mkdir()
        (pbs / "trainer_types.txt").write_text("[YOUNGSTER]\nName = Youngster\n[BUGCATCHER]\nName = Bug Catcher\n",
                                               encoding="utf-8")
        (pbs / "moves.txt").write_text("[TACKLE]\nName = Tackle\n", encoding="utf-8")
        (pbs / "pokemon.txt").write_text("\n".join(f"[{name}]\nName = {name}\nMoves = 1,TACKLE\n"
                                                for name in sorted(species)), encoding="utf-8")
        offline, note = routes.build_pbs(spec, output)
    if note.get("pbs_compiled") is not False or note.get("can_install") is not False:
        raise ValueError("Producer fixture claimed native coverage")
    known = [{"destination_id": key, "source_id": src, "symbol": tag}
             for key, (src, tag) in corridor.SOURCE_MAPS.items()]
    base = {ROUTES: offline[ROUTES]}
    return {**base, CORRIDOR: corridor.build(known, base, {}, pbs_headers)}


class JohtoJ21IntendedEncountersTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.baseline = (ROOT / "data/regions/johto-j21-preview-encounter-inventory.json").read_bytes()
        cls.fragments = generate_sources()

    def test_both_real_source_producers_match_all_seven_maps_and_eleven_methods(self):
        proof = verify_authored_fragments(self.baseline, self.fragments)
        actual = {(r["legacy_map_id"], r["version"], r["method"], r["pbs_step_chance"])
                  for r in proof["authored_methods"]}
        self.assertEqual(actual, {(id_, 0, method, 21) for id_ in (625, 626, 627, 629)
                                   for method in ("Land", "LandNight")} |
                                 {(id_, 0, "Cave", 7) for id_ in (631, 632, 633)})
        self.assertEqual(proof["maps_or_versions"], 7)
        self.assertEqual(len(actual), 11)
        self.assertEqual(sum(r["species_slots"] for r in proof["authored_methods"]), 36)
        self.assertFalse(proof["ready"])
        self.assertFalse(proof["can_install"])

    def test_wrong_source_owner_version_chance_or_method_rejected(self):
        for label, altered in {
                "swap producer ownership": {ROUTES: self.fragments[CORRIDOR], CORRIDOR: self.fragments[ROUTES]},
                "unsupported map version": {**self.fragments, ROUTES: self.fragments[ROUTES].replace(b"[625]", b"[625,1]", 1)},
                "method case drift": {**self.fragments, ROUTES: self.fragments[ROUTES].replace(b"LandNight", b"Landnight", 1)},
                "authored rate drift": {**self.fragments, CORRIDOR: self.fragments[CORRIDOR].replace(b"Cave,7", b"Cave,8", 1)},
                "duplicate map header": {**self.fragments, ROUTES: self.fragments[ROUTES] + b"\n[625,0]\n"},
                "weight total drift": {**self.fragments, CORRIDOR: self.fragments[CORRIDOR].replace(b"35,MAREEP", b"36,MAREEP", 1)},
        }.items():
            with self.subTest(label=label), self.assertRaises(ValueError):
                verify_authored_fragments(self.baseline, altered)

    def test_source_audit_cannot_proxy_a_native_receipt_without_real_opt_in(self):
        proof = verify_authored_fragments(self.baseline, self.fragments)
        self.assertIsNone(proof["native_compiled_observation"])
        native = compare(self.baseline)
        expected = native["expected_methods"]
        self.assertEqual(len(expected), 11)
        self.assertTrue(all(row["status"] == "NOT_OBSERVED" for row in expected))
        self.assertFalse(native["receipt_applied"])
        self.assertFalse(native["independently_verified_snapshot"])

    @unittest.skipUnless(shutil.which("ruby"), "Inert compiler fixture needs Ruby")
    def test_read_only_probe_explains_difference_without_setting_any_marker(self):
        result = subprocess.run(["ruby", str(ROOT / "tests/johto_j21_registry_queries.rb"),
                                 str(ROOT / "scripts/regions/JohtoMainCompile.rb")],
                                check=True, capture_output=True, text=True, timeout=15)
        calls = json.loads(result.stdout)
        proof = verify_authored_fragments(self.baseline, self.fragments)
        authored_keys = {(m["legacy_map_id"], m["version"]) for m in proof["authored_methods"]}
        native_key_queries = {tuple(v) for v in calls["encounter_checks"]}
        self.assertEqual(native_key_queries, {(625, 0), (626, 0), (627, 0)})
        self.assertEqual(authored_keys - native_key_queries, {(629, 0), (631, 0), (632, 0), (633, 0)})
        self.assertFalse(calls["runtime_or_rights_proven"])
        print("JOHTO_J21_INTENDED_ENCOUNTER_PBS_ONLY maps=7 methods=11 slots=36 "
              "legacy_exists_queries=3 native_method_observations=0 can_install=false")


if __name__ == "__main__":
    unittest.main()
