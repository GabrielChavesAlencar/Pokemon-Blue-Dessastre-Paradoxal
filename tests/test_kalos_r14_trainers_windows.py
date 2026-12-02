from pathlib import Path
import sys
import unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/p) for p in ('qa/kalos_r14_trainers_windows','qa/kalos_fossil_windows','scripts/regions')]
import r14_trainers_case as c

class R14TrainersProof(unittest.TestCase):
    def test_alias_does_not_override_stock_or_compiled_ref(self):
        index={2:None,5:None}
        self.assertEqual(c.aliases(index,['Map002.rxdata','Map005.rxdata','Map010.rxdata'],{1,3,7,8,9}),{c.TRAIL:4})
        with self.assertRaises(ValueError):
            c.aliases(index,['Map002.rxdata'],set())
    def test_exact_route_and_independent_author_actors(self):
        self.assertEqual(c.SCOPE,("R14",))
        self.assertEqual(c.trail.ACTIONS[c.TRAIL][1:3],(
            (3102,(15,16),"KALOS_R14_NASH","battle(:nash)"),
            (3103,(24,12),"KALOS_R14_ANINA","battle(:anina)")))
        self.assertEqual(len(c.trail.water_cells(c.TRAIL)),124)
    def test_exact_authored_trainers_only(self):
        enc,types,trainers=c.trail.PBS_NAMES
        ranger="BLUE_KALOS_R14_RANGER"; hexx="BLUE_KALOS_R14_HEX"
        t=(f"[{ranger}]\nBaseMoney = 80\n"+f"[{hexx}]\nBaseMoney = 32\n").encode()
        s=(f"[{ranger},Nash,0]\nPokemon = GOOMY,38\n"+f"[{hexx},Anina,0]\nPokemon = LITWICK,34\nPokemon = HAUNTER,34\n").encode()
        original={enc:b"must not mount",types:t+b"[OTHER]\n",trainers:s+b"[OTHER,Temporario,0]\n"}
        with patch.object(c.trail,"fragments",return_value=original):
            self.assertEqual(c.trainers_pbs(Path("."),{"R14":4}),{types:t,trainers:s})
            original[trainers]=s+s
            with self.assertRaises(ValueError): c.trainers_pbs(Path("."),{"R14":4})
    def test_harness_exact_pin_and_native_inputs(self):
        data=c.native_harness()
        for entry in (b"module LoaderWitness",b"module SceneWitness",b"KALOS_R14_NASH",
                      b"KALOS_R14_ANINA",b"result[0,2]==[1,1]",b"$player.money==money+4_128",
                      b"!flags.key?(laverre::TREVOR_COMPARISON)"):
            self.assertIn(entry,data)
        self.assertIn(c.PROOF.encode("ascii"),data)
        self.assertNotIn("KalosBallFactory.rb",c.RUNTIME)
