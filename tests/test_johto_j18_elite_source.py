"""Read exact authored elite rosters, not engine compilation."""
import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts/regions"))
from johto_elite_series import MASTER_SUBS, TEAMS, TRAINERS, _pbs

class JohtoJ18SourceTests(unittest.TestCase):
    def test_five_authored_opponents_two_modes_and_no_kanto_collision(self):
        self.assertEqual([name for name,*_ in TEAMS],["Will","Koga","Bruno","Karen","Lance"])
        fronts = {kind for _,kind,_,_ in TEAMS}
        species = {mon for _,_,_,line in TEAMS for mon,_ in line} | set(MASTER_SUBS.values())
        result = _pbs({}, range(901,906), species, fronts)[TRAINERS].decode()
        headers = [line for line in result.splitlines() if line.startswith("[")]
        self.assertEqual(len(headers),10)
        for name,kind,_,_ in TEAMS:
            self.assertIn(f"[{kind},{name}]",headers)
            self.assertIn(f"[{kind},{name},1]",headers)
        with self.assertRaisesRegex(ValueError,"duplicada"):
            _pbs({"PBS/trainers_foreign.txt":f"[{TEAMS[0][1]},Other]".encode()},
                 range(901,906),species,fronts)
