"""Read actual authored Pryce layout and trainer sources, no mounted assets."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts/regions"))
from johto_pryce_gym import LEADER, PREFIX, TRAINER, TEAMS, _gym_pbs, _point


class JohtoJ14PryceSourceTests(unittest.TestCase):
    def test_authored_gate_actor_and_two_trainer_definitions(self):
        self.assertEqual((_point("G"), _point("P")), ((8,3),(8,1)))
        runtime = (ROOT/"scripts/regions/JohtoPryce.rb").read_text("utf-8")
        self.assertIn(f'PREFIX = "{PREFIX}"', runtime)
        species = {candidate for roster in TEAMS for candidate,_ in roster}
        pbs = _gym_pbs({},994,species)[TRAINER].decode()
        self.assertEqual([line for line in pbs.splitlines() if line.startswith("[")],
                         [f"[{LEADER},Pryce]", f"[{LEADER},Pryce,1]"])
        with self.assertRaisesRegex(ValueError,"catálogo"):
            _gym_pbs({},994,set())
