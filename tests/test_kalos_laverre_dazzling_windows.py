from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/p) for p in ('qa/kalos_laverre_dazzling_windows','qa/kalos_fossil_windows','scripts/regions')]
import laverre_dazzling_case as c

class LaverreDazzlingProof(unittest.TestCase):
    def test_aliases_and_authored_arena(self):
        index={2:None,5:None}
        self.assertEqual(c.aliases(index,['Map002.rxdata','Map005.rxdata','Map010.rxdata'],{1,3,7,8,9}),{c.EAST:4,c.ARENA:6})
        self.assertEqual(c.SCOPE,('LAVERRE_ALA_LESTE','LAVERRE_VALERIE'))
        self.assertEqual(c.gym.GATES[c.EAST,c.ARENA][0],"arena")
        self.assertEqual(c.gym.ACTIONS[c.ARENA],((3301,(10,4),"KALOS_FAIRY_VALERIE","valerie"),))

    def test_exact_two_token_reversible_detached_projection(self):
        old=(ROOT/"scripts"/"regions"/"KalosLaverreGym.rb").read_bytes()
        projected=c.project_detached_reward(old)
        self.assertEqual(projected.count(c.ITEM),2)
        self.assertEqual(projected.replace(c.ITEM,b"TM99"),old)
        self.assertEqual(old.count(b":TM99"),2)
        self.assertIn(b'local["laverre_tm99_received"] = true',projected)
        with self.assertRaises(ValueError):
            c.project_detached_reward(old+b"# changed")

    def test_native_harness_keeps_stock_guard_and_rollback(self):
        h=c.native_harness()
        for term in [b"module KalosLaverreDazzlingWindowsProof",b'def self.fly_disabled?(route)',
                     b'KalosLaverreDazzlingItemQA.rollback(machine)',b'wrong.move==:WATERFALL',
                     b'receiver.call(id,quantity)']:
            self.assertIn(term,h)
        self.assertIn(c.PROOF.encode("ascii"),h)
