"""Inspect the existing authored Kimono PBS without compiling its game."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts/regions"))
from johto_kimono_challenges import CLASS, ROSTERS, TRAINERS, _pbs


class JohtoJ17KimonoSourceTests(unittest.TestCase):
    def test_five_authored_people_have_separate_normal_and_master_records(self):
        self.assertEqual([name for name,*_ in ROSTERS],["Zuki","Naoko","Miki","Sayo","Kuni"])
        text = _pbs({}, {row[1] for row in ROSTERS}, {CLASS})[TRAINERS].decode()
        headers = [line for line in text.splitlines() if line.startswith("[")]
        self.assertEqual(len(headers),10)
        for name,*_ in ROSTERS:
            self.assertIn(f"[{CLASS},{name}]",headers)
            self.assertIn(f"[{CLASS},{name},1]",headers)
