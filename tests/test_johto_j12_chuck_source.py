"""Check actual Chuck authored asset identifiers and PBS without creating maps."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts/regions"))
from johto_chuck_gym import LEADER, PREFIX, TEAM_PBS, TEAMS, _pbs, _point, _reward


class JohtoJ12ChuckSourceTests(unittest.TestCase):
    def test_named_curtain_contract_fixed_positions_and_separate_modes(self):
        self.assertEqual((_point("G"),_point("L"),_point("R")), ((8,3),(4,5),(12,5)))
        runtime = (ROOT/"scripts/regions/JohtoChuckGym.rb").read_text("utf-8")
        self.assertIn(f'CURTAIN = "{PREFIX}CURTAIN"', runtime)
        species = {species for roster in TEAMS for species, _ in roster}
        text = _pbs({}, 992, species)[TEAM_PBS].decode("utf-8")
        self.assertEqual([line for line in text.splitlines() if line.startswith("[")],
                         [f"[{LEADER},Chuck]", f"[{LEADER},Chuck,1]"])
        self.assertEqual(_reward("TM77", {"TM77"}, {"TM77":"DYNAMICPUNCH"}), ":TM77")
        with self.assertRaisesRegex(ValueError,"Dynamic Punch"):
            _reward("TM77", {"TM77"}, {"TM77":"PROTECT"})
