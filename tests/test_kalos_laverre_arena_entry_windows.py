from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/p) for p in ('qa/kalos_laverre_arena_entry_windows','qa/kalos_fossil_windows','scripts/regions')]
import laverre_arena_entry_case as c

class LaverreArenaEntryProof(unittest.TestCase):
    def test_aliases_exclude_stock_and_compiled_refs(self):
        index={2:None,5:None}
        self.assertEqual(c.aliases(index,['Map002.rxdata','Map005.rxdata','Map010.rxdata'],{1,3,7,8,9}),
            {c.EAST:4,c.ARENA:6})
        with self.assertRaises(ValueError): c.aliases(index,['Map002.rxdata'],set())

    def test_original_gated_arena_and_leader_approach(self):
        self.assertEqual(c.SCOPE,('LAVERRE_ALA_LESTE','LAVERRE_VALERIE'))
        layout=c.w.opening_layouts(laverre_gym_mode=True)
        self.assertEqual(layout[c.EAST]['links'][c.ARENA]['trigger'],[10,2])
        self.assertEqual(layout[c.ARENA]['links'][c.EAST]['trigger'],[10,15])
        self.assertEqual(c.gym.GATES[c.EAST,c.ARENA][0],"arena")
        self.assertEqual(c.gym.ACTIONS[c.ARENA],((3301,(10,4),"KALOS_FAIRY_VALERIE","valerie"),))
        self.assertNotIn('LAVERRE_ALA_OESTE',c.SCOPE)

    def test_native_author_gate_condition_and_refusal_body(self):
        page=c.w.event_page(warp=(21,10,14),touch=True)
        c.gym.gate(page,"arena")
        commands=[(cmd.attrs['@code'],cmd.attrs['@indent'],cmd.attrs['@parameters']) for cmd in page.attrs['@list']]
        self.assertEqual(commands[0],(111,0,[12,b'BlueKalosLaverreGym.arena_open?']))
        self.assertEqual(commands[1][0:2],(201,1))
        self.assertEqual(commands[4],(355,1,[b'BlueKalosLaverreGym.arena_blocked']))
        self.assertEqual(sum(op==201 for op,_,_ in commands),1)

    def test_exact_sparse_native_harness(self):
        harness=c.native_harness()
        for part in [b"module KalosLaverreArenaEntryWindowsProof",b"def self.fly_disabled?(route)",
                     b"BlueKalosLaverreGym.arena_blocked",b"BlueKalosLaverreGym.valerie"]:
            self.assertIn(part,harness)
        self.assertIn(c.PROOF.encode("ascii"),harness)
