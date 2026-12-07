"""AL01an2: check the two Recon rosters through the actual official PBS staging writer.

This is a scratch-only source test. No compiler/runtime, registered trainer, event,
receipt, award, installed map, save or Story gate.
"""
from hashlib import sha1, sha256
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.parse import quote
from urllib.request import urlopen

import alola_hala_story_readiness as readiness

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "official_rules"))
import prepare_restore

TRAINER_SCHEMA_PATH = "Data/Scripts/010_Data/002_PBS data/015_Trainer.rb"
TRAINER_SCHEMA_SHA = "7c50a1f353ce87be5b3c83c0b9e4320c6ada6582"
EFFECTS = {
    "GROWL": ("Status", None, None, "LowerTargetAttack1", "AllNearFoes", None),
    "SANDATTACK": ("Status", None, None, "LowerTargetAccuracy1", "NearOther", None),
    "BABYDOLLEYES": ("Status", None, "1", "LowerTargetAttack1", "NearOther", None),
    "HEADBUTT": ("Physical", "70", None, "FlinchTarget", "NearOther", "30"),
}
FIELDS = ("Category", "Power", "Priority", "FunctionCode", "Target", "EffectChance")
EXPECTED_EDITION = {"Ultra Sun": ("Dulse", "Zossie", "male", 0),
                    "Ultra Moon": ("Soliera", "Phyco", "female", 1)}


def pinned_gender_schema():
    url = readiness.ESS + quote(TRAINER_SCHEMA_PATH, safe="/")
    with urlopen(url, timeout=30) as response:
        blob = response.read(64_001)
    readiness.require(len(blob) <= 64_000 and
                      sha1(f"blob {len(blob)}\0".encode() + blob).hexdigest() == TRAINER_SCHEMA_SHA,
                      "Essentials trainer schema changed")
    source = blob.decode("utf-8-sig")
    for regexp in (
        r'"Pokemon"\s*=>\s*\[:pokemon,\s*"ev",\s*:Species\]',
        r'"Moves"\s*=>\s*\[:moves,\s*"\*e",\s*:Move\]',
        r'"Ability"\s*=>\s*\[:ability,\s*"e",\s*:Ability\]',
    ):
        readiness.require(re.search(regexp, source), "trainer schema field changed")
    gender = re.findall(r'"Gender"\s*=>\s*\[:gender,\s*"e",\s*\{([^}]+)\}\]', source)
    readiness.require(len(gender) == 1, "trainer gender schema changed")
    pairs = re.findall(r'"([a-z0-9]+)"\s*=>\s*([01])', gender[0])
    mapping = {k: int(v) for k, v in pairs}
    readiness.require(mapping.get("male") == 0 and mapping.get("female") == 1, "wrong trainer gender schema")
    return mapping


def indexed(body):
    pairs = prepare_restore.records(body)
    out = dict(pairs)
    readiness.require(bool(out) and len(pairs) == len(out), "missing or duplicate move records")
    return out


def stage_four(raw, canonical):
    records = indexed(canonical)
    original = indexed(raw)
    wanted = {k: records[k] for k in readiness.MOVES}
    readiness.require(set(wanted) <= original.keys(), "missing stock move")
    readiness.require(readiness.section(raw, "SANDATTACK")["FunctionCode"] == "LowerTargetAttack1",
                      "unexpected original Sand Attack")
    with TemporaryDirectory(prefix="m03-alola-recon-pbs-") as d:
        base = Path(d)
        game, stage = base / "input", base / "staged"
        stock = game / "PBS" / "moves.txt"
        stock.parent.mkdir(parents=True)
        stock.write_bytes(raw.encode("utf-8"))
        before = stock.read_bytes()
        plan = []
        with patch.multiple(prepare_restore, GAME=game, STAGE=stage, PLAN=plan):
            summary = prepare_restore.restore_records(stock, wanted)
        readiness.require(stock.read_bytes() == before and len(plan) == 1
                          and plan[0]["path"] == "PBS/moves.txt" and summary["matched"] == 4
                          and summary["changed"] >= 1, "wrong staged-only restoration scope")
        output = (stage / "PBS" / "moves.txt").read_bytes()
        result = indexed(output.decode("utf-8"))
        readiness.require(tuple(result) == tuple(original), "move order or IDs differ")
        readiness.require(plan[0]["after"] == sha256(output).hexdigest(), "staged digest differs")
        for k in original.keys() - wanted.keys():
            readiness.require(prepare_restore.fields(original[k]) == prepare_restore.fields(result[k]),
                              f"unrelated move changed: {k}")
        return output.decode("utf-8"), summary["changed"]


def trainer_fragment(edition, data, gender_values, stock_species, stock_ability, staged_moves):
    name, partner, expected_gender, number = EXPECTED_EDITION[edition]
    readiness.require(readiness.VARIANTS[edition] == (name, partner, expected_gender), "edition attribution changed")
    lines = data.decode("ascii").splitlines()
    pairs = [re.fullmatch(r" *([A-Za-z]+) = ([A-Za-z0-9_,]+)", ln) for ln in lines]
    readiness.require(len(lines) == 4 and all(pairs), "unsafe party fragment")
    ordered = [(m[1], m[2]) for m in pairs]
    readiness.require(tuple(k for k, _ in ordered) == ("Pokemon", "Moves", "Ability", "Gender"),
                      "wrong fragment keys or order")
    entry = dict(ordered)
    readiness.require(entry["Pokemon"] == "FURFROU,13" and entry["Ability"] == "FURCOAT",
                      "Furfrou species, level or ability differs")
    readiness.require(entry["Gender"] == expected_gender and gender_values.get(expected_gender) == number,
                      "edition gender differs")
    readiness.require("FURCOAT" in readiness.section(stock_species, "FURFROU")["Abilities"].split(",")
                      and readiness.section(stock_ability, "FURCOAT")["Name"] == "Fur Coat", "source ability differs")
    readiness.require(tuple(entry["Moves"].split(",")) == readiness.MOVES, "wrong party moves")
    for move in readiness.MOVES:
        record = readiness.section(staged_moves, move)
        readiness.require(tuple(record.get(x) for x in FIELDS) == EFFECTS[move],
                          f"restored move effect differs: {move}")
    return sha256(data).hexdigest()


FIX_MOVES = "".join("[" + m + "]\n" + "".join(k+" = "+v+"\n" for k, v in zip(FIELDS, EFFECTS[m]) if v)
                    for m in readiness.MOVES)
FIX_SPECIES = "[FURFROU]\nAbilities = FURCOAT\n"
FIX_ABILITY = "[FURCOAT]\nName = Fur Coat\n"


class Boundaries(unittest.TestCase):
    def verify(self, edition="Ultra Sun", data=None, moves=FIX_MOVES):
        return trainer_fragment(edition, data or readiness.candidate_party_fragment(edition),
                                {"male": 0, "female": 1}, FIX_SPECIES, FIX_ABILITY, moves)

    def test_both_approved_editions(self):
        self.assertNotEqual(self.verify(), self.verify("Ultra Moon"))

    def test_reject_swapped_gender(self):
        with self.assertRaisesRegex(ValueError, "gender"):
            self.verify(data=readiness.candidate_party_fragment("Ultra Moon"))

    def test_reject_trainer_header_or_item(self):
        good = readiness.candidate_party_fragment("Ultra Sun")
        for blob in (b"[DULSE,Dulse]\n"+good, good+b"Item = POTION\n"):
            with self.assertRaisesRegex(ValueError, "unsafe"):
                self.verify(data=blob)

    def test_reject_raw_sand_attack_or_wrong_priority(self):
        for moves in (FIX_MOVES.replace("LowerTargetAccuracy1", "LowerTargetAttack1"),
                      FIX_MOVES.replace("Priority = 1", "Priority = 0")):
            with self.assertRaisesRegex(ValueError, "move effect"):
                self.verify(moves=moves)

    def test_writer_keeps_noncanonical_records_and_stock(self):
        stock = FIX_MOVES.replace("LowerTargetAccuracy1", "LowerTargetAttack1") + "[CUSTOM]\nCategory = Status\n"
        staged, count = stage_four(stock, FIX_MOVES)
        self.assertEqual(count, 1)
        self.assertEqual(readiness.section(staged, "CUSTOM")["Category"], "Status")


def main():
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(Boundaries)
    if not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful():
        raise SystemExit(1)
    stock_moves, official_moves = readiness.pinned("moves"), readiness.pinned("ref_moves")
    stock_species, stock_ability = readiness.pinned("pokemon"), readiness.pinned("abilities")
    genders = pinned_gender_schema()
    staged, count = stage_four(stock_moves, official_moves)
    variants = {edition: trainer_fragment(edition, readiness.candidate_party_fragment(edition),
                                          genders, stock_species, stock_ability, staged)
                for edition in EXPECTED_EDITION}
    print("MAPID_ALOLA_RECON_FURFROU_RESTORE_OK " + json.dumps({
        "restore_scope": "four_moves_only_official_writer",
        "staged_moves_changed": count, "variants": variants, "sand_attack": "accuracy_down_no_damage",
        "trainer_registered": False, "event_binding": False, "story_receipts": 0,
        "rewards": 0, "pak_loaded": False, "native_gameplay_tested": False,
    }, sort_keys=True))


if __name__ == "__main__":
    main()
