"""Run the real Kalos staged PBS generator, with named synthetic catalogues only."""
from pathlib import Path
from tempfile import TemporaryDirectory
import re
import unittest

from kalos_opening_battle_data import ENCOUNTERS, TRAINERS, VIOLA, pbs_fragments

# Synthetic, high IDs avoid pretending this is an installed lab allocation.
IDS = {"R02": 5901, "FLORESTA": 5902, "R03": 5903}

class OpeningPBS(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory(prefix="kalos-k03-fixture-")
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        pbs = self.base / "PBS"
        pbs.mkdir()
        species = {p for rows in ENCOUNTERS.values() for _, p, *_ in rows}
        species |= {p for rows in TRAINERS.values() for _, _, _, teams in rows for p, _ in teams}
        species |= {p for p, *_ in VIOLA}
        moves = {m for _, _, team in VIOLA for m in team}
        for path, keys in ((pbs/"pokemon.txt", species), (pbs/"moves.txt", moves),
                           (pbs/"trainer_types.txt", {"STOCK_FIXTURE"})):
            path.write_text("".join(f"[{k}]\n" for k in sorted(keys)), encoding="utf-8")

    def test_distinct_sections_and_actual_viola_roster(self):
        patch = pbs_fragments(self.base, IDS)
        text = patch["PBS/encounters_kalos_opening.txt"].decode()
        sections = re.findall(r"^\[(\d+)\]\nLand,25\n((?:    .+\n)+)", text, re.M)
        self.assertEqual([int(i) for i, _ in sections], list(IDS.values()))
        for (i, rows), area in zip(sections, IDS, strict=True):
            got = [(int(chance), species, int(lo), int(hi)) for chance, species, lo, hi in
                   (row.strip().split(",") for row in rows.splitlines())]
            self.assertEqual(got, list(ENCOUNTERS[area]))
            self.assertEqual(sum(row[0] for row in got), 100)
        trainers = patch["PBS/trainers_kalos_opening.txt"].decode()
        self.assertEqual(trainers.count("[BLUE_KALOS_OPENING_TRAINER,"), 11)
        viola = trainers.split("[BLUE_KALOS_VIOLA,Viola,0]\n", 1)[1]
        self.assertEqual(re.findall(r"^Pokemon = (.+)$", viola, re.M),
                         ["SURSKIT,10", "VIVILLON,12"])
        self.assertIn("Moves = HARDEN,INFESTATION,TACKLE", viola)

    def test_decline_alias_collisions_missing_and_out_of_range(self):
        for ids, message in (
            ({**IDS, "R03": IDS["R02"]}, "sobrepostos"),
            ({"R02": 5901, "FLORESTA": 5902}, "incompletos"),
            *(({**IDS, "R03": value}, "inválido") for value in (True, 0, -1, "5903", 10001))
        ):
            with self.subTest(ids=ids), self.assertRaisesRegex(ValueError, message):
                pbs_fragments(self.base, ids)

    def test_refuse_existing_native_trainer_type_and_missing_data(self):
        pbs = self.base/"PBS"
        original = (pbs/"trainer_types.txt").read_bytes()
        (pbs/"trainer_types.txt").write_text("[BLUE_KALOS_VIOLA]\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError,"substituir"):
            pbs_fragments(self.base, IDS)
        (pbs/"trainer_types.txt").write_bytes(original)
        (pbs/"moves.txt").write_text("", encoding="utf-8")
        with self.assertRaisesRegex(ValueError,"INFESTATION"):
            pbs_fragments(self.base, IDS)

if __name__ == "__main__":
    unittest.main(verbosity=2)
