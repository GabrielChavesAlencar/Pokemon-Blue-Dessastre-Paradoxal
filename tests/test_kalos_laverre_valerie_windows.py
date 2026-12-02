from pathlib import Path
from unittest.mock import patch
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/p) for p in ('qa/kalos_laverre_valerie_windows','qa/kalos_fossil_windows','scripts/regions')]
import laverre_valerie_case as c

class LaverreValerieProof(unittest.TestCase):
    def test_aliases_and_arena_scope(self):
        index={2:None,5:None}
        self.assertEqual(c.aliases(index,['Map002.rxdata','Map005.rxdata','Map010.rxdata'],{1,3,7,8,9}),{c.EAST:4,c.ARENA:6})
        self.assertEqual(c.SCOPE,('LAVERRE_ALA_LESTE','LAVERRE_VALERIE'))
        self.assertEqual(c.gym.GATES[c.EAST,c.ARENA][0],"arena")
        self.assertEqual(c.gym.ACTIONS[c.ARENA],((3301,(10,4),"KALOS_FAIRY_VALERIE","valerie"),))

    def test_author_pbs_only_valerie_and_no_item_update(self):
        species={m for _,t in c.gym.TRAINERS for m,_ in t}|{r[0] for r in c.gym.VALERIE}
        moves={m for r in c.gym.VALERIE for m in r[-1].split(",")}
        abilities={r[-2] for r in c.gym.VALERIE}
        cat={"trainer_types":set(),"pokemon":species,"moves":moves,"abilities":abilities}
        with patch.object(c.gym,"catalogue",side_effect=lambda _,key: cat[key]):
            pbs=c.valerie_pbs(Path("."))
        self.assertEqual(set(pbs),set(c.gym.PBS_NAMES))
        tp,tr=(pbs[k].decode() for k in c.gym.PBS_NAMES)
        self.assertEqual([s for s in tp.splitlines() if s.startswith("[")],["[BLUE_KALOS_VALERIE_LEADER]"])
        self.assertEqual([s for s in tr.splitlines() if s.startswith("[")],["[BLUE_KALOS_VALERIE_LEADER,Valerie,0]"])
        self.assertEqual([s for s in tr.splitlines() if s.startswith("Pokemon")],
            ["Pokemon = MAWILE,38","Pokemon = MRMIME,39","Pokemon = SYLVEON,42"])
        self.assertIn("BaseMoney = 160",tp)
        self.assertEqual(c.gym.TYPES["BLUE_KALOS_VALERIE_LEADER"][2]*42,6720)

    def test_exact_sparse_native_harness(self):
        h=c.native_harness()
        for term in [b"module KalosLaverreValerieWindowsProof",b'def self.fly_disabled?(route)',
                     b'EXPECTED_KEYS={ "F"=>:valerie }',b'wrong_tm.move==:WATERFALL',
                     b'result=original_reward.call(local)']:
            self.assertIn(term,h)
        self.assertIn(c.PROOF.encode("ascii"),h)
