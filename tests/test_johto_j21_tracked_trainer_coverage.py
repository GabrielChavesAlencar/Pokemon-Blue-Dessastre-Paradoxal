"""J21 compare real tracked Johto source rows to inert compiler gate queries."""
from copy import deepcopy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts/regions"))
import build_johto_routes_stage10 as routes
import build_johto_violet_stage11 as violet
from build_johto_rival_pbs_v2 import RIVAL_TYPE, RIVAL_NAME
from johto_qa import TRAINER_SPRITES


def load(name):
    return json.loads((ROOT / "data/regions" / name).read_text("utf-8"))


def build_declared():
    story = load("johto-stage08-story.json")
    stage10 = load("johto-stage10-routes.json")
    stage11 = load("johto-stage11-violet.json")
    routes.validate_contract(stage10)
    violet.validate_contract(stage11)
    route_mids = {r["symbol"]: r["map_id"] for r in stage10["routes"]}
    violet_mids = {r["symbol"]: r["id"] for r in stage11["interiors"]}
    rival, = [row for row in story["npcs"] if row["key"] == "JH_ROUTE29_NPC_RIVAL" and row["handler"] == "rival"]
    known = {rival["key"]: (rival["symbol"], route_mids[rival["symbol"]], RIVAL_TYPE, RIVAL_NAME,
                            (0, 1, 2), rival["sprite"])}
    for row in stage10["trainers"]:
        known[row["key"]] = (row["symbol"], row["map_id"], row["trainer_type"], row["name"],
                              (0, 1), row["sprite"])
    # These links reflect the exact event IDs and callbacks verified by the
    # Johto-only stage 11 validator, not arbitrary case-sensitive filenames.
    team_by_event = {
        "JH_VIOLET_FALKNER": ("BLUE_JOHTO_FALKNER", "Falkner"),
        "JH_SPROUT_SAGE_NICO": ("BLUE_JOHTO_SAGE", "Nico"),
        "JH_SPROUT_SAGE_TROY": ("BLUE_JOHTO_SAGE", "Troy"),
        "JH_SPROUT_ELDER_LI": ("BLUE_JOHTO_ELDER", "Li"),
    }
    if set(team_by_event.values()) != {(t["type"], t["name"]) for t in stage11["trainers"]}:
        raise ValueError("Violet PBS binding disagrees with source actor")
    for row in stage11["npcs"]:
        pair = team_by_event.get(row["key"])
        if pair:
            known[row["key"]] = (row["source"], violet_mids[row["source"]], *pair, (0, 1), row["sprite"])
    return known


def verify_inventories(known, inventory, art):
    matching = len(known) == len(inventory["trainers"]) == len(art["trainer_event_sprite_references"]) == 10
    if not matching:
        raise ValueError("This inventory must cover exactly ten previously authored trainer actors")
    idents, seen = [], set()
    for row in inventory["trainers"]:
        event, pbs_type = row["event_key"], row["trainer_type"]
        candidate = (row["map_key"], row["legacy_preview_map_id"], pbs_type,
                     row["trainer_name"], tuple(row["pbs_versions"]))
        if event in seen or event not in known or candidate != known[event][:-1]:
            raise ValueError("Trainer inventory disagrees with the reviewed event source")
        seen.add(event)
        idents += [(pbs_type, row["trainer_name"], n) for n in row["pbs_versions"]]
    sprite_seen = set()
    for row in art["trainer_event_sprite_references"]:
        event = row["event_key"]
        char = row["overworld_character"]
        if event in sprite_seen or event not in known:
            raise ValueError("Trainer sprite event repeated or not in trainer source")
        role, mid, kind, _, _, sprite_name = known[event]
        if (row["map_key"], row["legacy_preview_map_id"], row["battle_front_dependency_key"],
                char["declared_character_name"], char["expected_png_path"]) != (
                    role, mid, kind, sprite_name, f"Graphics/Characters/{sprite_name}.png"):
            raise ValueError("Trainer sprite reference disagrees with the reviewed event source")
        sprite_seen.add(event)
    fronts = art["battle_front_dependencies_by_trainer_type"]
    if set(fronts) != {v[2] for v in known.values()}:
        raise ValueError("Unexpected battle front reference")
    for kind, row in fronts.items():
        if kind in TRAINER_SPRITES:
            if (row.get("expected_target_path"), row.get("declared_native_game_donor_path")) != (
                    f"Graphics/Trainers/{kind}.png", f"Graphics/Trainers/{TRAINER_SPRITES[kind]}.png"):
                raise ValueError("Custom front alias does not match the source reference")
        elif (row.get("expected_stock_lookup_stem") != f"Graphics/Trainers/{kind}"
              or row.get("exact_format_or_donor_path") is not None):
            raise ValueError("Stock sprite stem was misrepresented as an exact asset")
    if len(idents) != 21 or len(set(idents)) != 21:
        raise ValueError("Unique trainer type/name/version count changed")
    return set(idents)


class JohtoJ21TrackedTrainerTests(unittest.TestCase):
    def test_pinned_actor_pbs_and_sprite_sources_match_without_loading_assets(self):
        known = build_declared()
        inventory = load("johto-j21-preview-trainer-inventory.json")
        art = load("johto-j21-preview-trainer-sprite-dependencies.json")
        accepted = verify_inventories(known, inventory, art)
        self.assertEqual(len(accepted), 21)
        self.assertSetEqual(set(TRAINER_SPRITES), {"BLUE_JOHTO_RIVAL", "BLUE_JOHTO_FALKNER",
                                                 "BLUE_JOHTO_SAGE", "BLUE_JOHTO_ELDER"})
        self.assertEqual(known["JH_SPROUT_ELDER_LI"][-1], "NPC_HGSS_Elder")

    def test_snapshot_swap_and_drift_in_sprite_aliases_refused(self):
        known = build_declared()
        inventory = load("johto-j21-preview-trainer-inventory.json")
        art = load("johto-j21-preview-trainer-sprite-dependencies.json")
        wrong = deepcopy(inventory)
        wrong["trainers"][1]["trainer_name"] = wrong["trainers"][2]["trainer_name"]
        with self.assertRaisesRegex(ValueError, "trainer source|event source"):
            verify_inventories(known, wrong, art)
        wrong = deepcopy(art)
        wrong["battle_front_dependencies_by_trainer_type"]["BLUE_JOHTO_RIVAL"]["declared_native_game_donor_path"] = (
            "Graphics/Trainers/other.png")
        with self.assertRaisesRegex(ValueError, "front alias"):
            verify_inventories(known, inventory, wrong)

    def test_real_violet_validator_rejects_valid_handlers_swapped_between_events(self):
        original = load("johto-stage11-violet.json")
        altered = deepcopy(original)
        nico, troy = [next(v for v in altered["npcs"] if v["key"].endswith(label)) for label in ("NICO", "TROY")]
        nico["handler"], troy["handler"] = troy["handler"], nico["handler"]
        with self.assertRaisesRegex(ValueError, "Mapa, handler ou sprite"):
            violet.validate_contract(altered)
        altered = deepcopy(original)
        next(v for v in altered["npcs"] if v["key"] == "JH_VIOLET_FALKNER")["source"] = "JOHTO_SPROUT_TOWER"
        with self.assertRaisesRegex(ValueError, "Mapa, handler ou sprite"):
            violet.validate_contract(altered)

    @unittest.skipUnless(shutil.which("ruby"), "Inert compiler probes require Ruby")
    def test_actual_preview_compiler_gate_stubs_match_21_keys_not_full_encounter_coverage(self):
        actual = subprocess.run(["ruby", str(ROOT / "tests/johto_j21_registry_queries.rb"),
                                 str(ROOT / "scripts/regions/JohtoMainCompile.rb")],
                                check=True, capture_output=True, text=True, timeout=15)
        findings = json.loads(actual.stdout)
        wanted = verify_inventories(build_declared(), load("johto-j21-preview-trainer-inventory.json"),
                                   load("johto-j21-preview-trainer-sprite-dependencies.json"))
        observed = [tuple(row) for row in findings["trainer_checks"]]
        self.assertEqual(len(observed), 21)
        self.assertEqual(set(observed), wanted)
        encounters = load("johto-j21-preview-encounter-inventory.json")
        declared = {(r["legacy_preview_map_id"], r["encounter_version"]) for r in encounters["map_records"]}
        checked = {tuple(row) for row in findings["encounter_checks"]}
        self.assertEqual(checked, {(625, 0), (626, 0), (627, 0)})
        self.assertEqual(declared - checked, {(629, 0), (631, 0), (632, 0), (633, 0)})
        self.assertFalse(findings["runtime_or_rights_proven"])
        print("JOHTO_J21_SOURCE_KEYS_ONLY trainer_events=10 trainer_keys=21 sprite_refs=10 "
              "custom_aliases=4 stock_stems=2 gate_encounter_map_keys=3/7 gate_encounter_method_keys=0/11")


if __name__ == "__main__":
    unittest.main()
