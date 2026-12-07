"""Audit the exact Wyndon R1 Nessa encounter identity before authoring a match.

Primary played captures: https://www.youtube.com/watch?v=2V-k1pzYw1M
https://www.youtube.com/watch?v=dGd8CAZKryk
Corroboration by opponent and configured Gigantamax ace:
https://www.serebii.net/swordshield/championcup.shtml

Only roster, levels, lead and configured ace are asserted, not AI-dependent
midfight order. No battle, bracket advancement, badge, item or state changes.
"""
from pathlib import Path
import hashlib
import json
import re
import sys
import unittest

import galar_b08l_bede_finals_interruption as pre
from galar_postwick_pilot import check
from galar_route05 import read

DONOR = "ff6091b23603b3298ad72a7584b02a51e1d01c0e"
PINS = {
    "pokemon.txt": "039f1ec8e19aa0cd3328793ffeaf83a68ca9baef",
    "pokemon_forms_gmax.txt": "8f46404bbb6c386685e1aecb332dd7efb2336240",
    "trainer_types_CTPBS.txt": "efe1085d4e5d8195bac3f3b8be1eb90ad41563ba",
    "trainers.txt": "6a4ef92b4477c0980276710bfb02b3316c77fc9b",
    "trainers_story_mode.txt": "c571b61202e53b47e792fbec5800a31eabfe3854",
    "trainers_battle_mode.txt": "f074b22ca885b26fbdb96485be1b7623264876fd",
}
TRAINER_TYPE = "GALARIAN_SWSH_NESSA"
EXPECTED_TEAM = (("GOLISOPOD", 51), ("PELIPPER", 51), ("BARRASKEWDA", 52),
                 ("SEAKING", 52), ("DREDNAW", 53))
KEY = "galar:swsh:wyndon_stadium"


def load_pins(path):
    files = {}
    for name, expected in PINS.items():
        raw = (path / name).read_bytes()
        signed = hashlib.sha1(f"blob {len(raw)}\0".encode("ascii") + raw).hexdigest()
        check(signed == expected, f"donor mismatch: {name}")
        files[name] = raw.decode("utf-8-sig")
    return files


def sections(text, select=lambda _key: True):
    headers = list(re.finditer(r"(?m)^[ \t]*\[([^\]\r\n]+)\][ \t]*\r?$", text))
    rows = {}
    for i, match in enumerate(headers):
        key = match[1]
        if not select(key):
            continue
        check(key not in rows, "ambiguous duplicate PBS section")
        end = headers[i + 1].start() if i + 1 < len(headers) else len(text)
        rows[key] = text[match.end():end]
    return rows


def trainer_sections(text):
    return sections(text, lambda key: key.split(",")[0] == TRAINER_TYPE)


def team(body):
    return tuple((a, int(b)) for a, b in
                 re.findall(r"(?m)^\s*Pokemon\s*=\s*([A-Z0-9_]+),\s*(\d+)\s*(?:#[^\r\n]*)?$", body))


def audit(files, registry, manifest, attempt, prereq, segment):
    gate = pre.audit(attempt, prereq, segment)
    check(gate["locker_return_observed"] and not gate["cup_advanced"],
          "require the same attempt and return after the Bede interruption")
    species = sections(files["pokemon.txt"])
    check(all(name in species for name, _ in EXPECTED_TEAM), "missing original species binding")
    forms = sections(files["pokemon_forms_gmax.txt"])
    drednaw = forms.get("DREDNAW,1", "")
    check(re.search(r"(?m)^FormName = Gigantamax\r?$", drednaw) is not None and
          re.search(r"(?m)^GmaxMove = GMAXSTONESURGE\r?$", drednaw) is not None,
          "wrong or missing Drednaw Gigantamax form")
    check(re.search(r"(?m)^\[GALARIAN_SWSH_NESSA\]\r?$", files["trainer_types_CTPBS.txt"]) is not None,
          "missing trainer type identity")
    for filename in ("trainers.txt", "trainers_story_mode.txt"):
        check(not trainer_sections(files[filename]), "new story candidate requires independent binding review")
    battle = trainer_sections(files["trainers_battle_mode.txt"])
    check(set(battle) == {f"{TRAINER_TYPE},Nessa ({s})" for s in ("1v1", "2v2", "3v3")},
          "unexpected existing Battle Mode set")
    one = battle[f"{TRAINER_TYPE},Nessa (1v1)"]
    check(len(team(one)) == 6 and team(one)[0] == ("QUAGSIRE", 1) and
          set(level for _, level in team(one)) == {1}, "do not mistake the Battle Mode roster for R1")
    old_ace = re.search(r"(?ms)^Pokemon\s*=\s*DREDNAW,\s*1\b(.*?)(?=^Pokemon|\Z)", one)
    check(old_ace is not None and re.search(r"(?m)^\s*NoDynamax\s*=\s*true\s*$", old_ace[1]),
          "Battle Mode ace mismatch changed; reassess, never import it blindly")
    venues = [m for m in manifest["maps"] if m["key"] == KEY]
    check(len(venues) == 1 and venues[0]["id"] == 7036 and venues[0]["state"] == "reference_only"
          and registry["maps"][KEY]["id"] == 7036 and registry["maps"][KEY]["state"] == "reserved",
          "new or ambiguous pitch evidence requires review")
    check(not any(r.get("map") == KEY for r in manifest["roles"]),
          "new Stadium actor binding requires independent verification")
    return {"marker": "MAPID_GALAR_B08M_NESSA_R1_DONOR_AUDIT_OK",
            "after_special_bede_not_numbered": True, "first_official_round": 1,
            "story_opponent": "NESSA", "source_team": EXPECTED_TEAM,
            "dynamax_executed": False, "donor_species_available": 5,
            "base_drednaw_gmax_form": 1, "wrong_battle_mode_profiles": 3,
            "story_roster_installed": False, "stadium_role_bound": False,
            "why_blocked": ["dedicated_story_trainer", "owned_7036_pitch_and_nessa_event"],
            "native": False, "battles_started": 0, "new_ids": 0}


class Contract(unittest.TestCase):
    def setUp(self):
        self.files = SOURCE.copy()
        self.registry, self.manifest = read("extended_registry.json"), read("galar_lab_candidate.json")
        self.segment = pre.sample()

    def run_one(self):
        return audit(self.files, self.registry, self.manifest, "qa-A", pre.entry.fixtures(), self.segment)

    def test_safe_reference_only(self):
        out = self.run_one()
        self.assertEqual(out["source_team"], EXPECTED_TEAM)
        self.assertFalse(out["native"] or out["story_roster_installed"] or out["stadium_role_bound"])

    def test_round_does_not_skip_bede_or_locker(self):
        self.segment = self.segment[:-1]
        with self.assertRaisesRegex(ValueError, "complete pre-round"):
            self.run_one()

    def test_missing_species_stops(self):
        self.files["pokemon.txt"] = self.files["pokemon.txt"].replace("[GOLISOPOD]", "[GOLISOPOD_OTHER]")
        with self.assertRaisesRegex(ValueError, "species binding"):
            self.run_one()

    def test_wrong_gmax_move_stops(self):
        self.files["pokemon_forms_gmax.txt"] = self.files["pokemon_forms_gmax.txt"].replace("GMAXSTONESURGE", "ROCKSLIDE")
        with self.assertRaisesRegex(ValueError, "Gigantamax form"):
            self.run_one()

    def test_story_profile_not_assumed_to_be_cup_round(self):
        self.files["trainers_story_mode.txt"] += "\n[GALARIAN_SWSH_NESSA,Fake story slot]\nPokemon = DREDNAW,53\n"
        with self.assertRaisesRegex(ValueError, "independent binding"):
            self.run_one()

    def test_pbs_change_is_not_an_implicit_trainer(self):
        b = self.files["trainers_battle_mode.txt"]
        self.files["trainers_battle_mode.txt"] = b.replace("Nessa (1v1)", "Nessa (cup)")
        with self.assertRaisesRegex(ValueError, "Battle Mode set"):
            self.run_one()

    def test_reference_not_mislabeled_installed(self):
        next(m for m in self.manifest["maps"] if m["key"] == KEY)["state"] = "installed"
        with self.assertRaisesRegex(ValueError, "pitch evidence"):
            self.run_one()


if __name__ == "__main__":
    check(len(sys.argv) == 2, "one verified source folder required")
    SOURCE = load_pins(Path(sys.argv.pop()))
    case = Contract()
    case.setUp()
    print(json.dumps(case.run_one(), sort_keys=True))
    unittest.main(verbosity=2)
