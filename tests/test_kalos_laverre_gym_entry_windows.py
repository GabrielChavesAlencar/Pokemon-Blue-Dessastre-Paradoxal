from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/p) for p in ('qa/kalos_laverre_gym_entry_windows','qa/kalos_fossil_windows','scripts/regions')]
import laverre_gym_entry_case as c

class LaverreGymEntryProof(unittest.TestCase):
    def test_aliases_exclude_stock_and_compiled_refs(self):
        index={2:None,5:None}
        self.assertEqual(c.aliases(index,['Map002.rxdata','Map005.rxdata','Map010.rxdata'],{1,3,7,8,9}),
            {c.DISTRICT:4,c.LOBBY:6})
        with self.assertRaises(ValueError): c.aliases(index,['Map002.rxdata'],set())

    def test_authored_gate_and_bounded_guide_scope(self):
        self.assertEqual(c.SCOPE,('LAVERRE_CENTRO','LAVERRE_GINASIO'))
        gala=c.w.opening_layouts(laverre_gym_mode=True)
        self.assertEqual(gala[c.DISTRICT]['links'][c.LOBBY],{'event':4,'trigger':[17,5],'standing':[17,6]})
        self.assertEqual(gala[c.LOBBY]['links'][c.DISTRICT]['trigger'],[10,15])
        self.assertEqual(c.gym.GATES[c.DISTRICT,c.LOBBY][0],"gym")
        self.assertEqual(c.gym.ACTIONS[c.LOBBY],((3301,(10,9),"KALOS_FAIRY_GUIDE","guide"),))
        self.assertNotIn('LAVERRE_ALA_OESTE',c.SCOPE)
        self.assertNotIn('LAVERRE_ALA_LESTE',c.SCOPE)
        self.assertNotIn('LAVERRE_VALERIE',c.SCOPE)

    def test_native_author_gate_condition_and_refusal_body(self):
        page=c.w.event_page(warp=(21,10,14),touch=True)
        c.gym.gate(page,"gym")
        commands=[(cmd.attrs['@code'],cmd.attrs['@indent'],cmd.attrs['@parameters']) for cmd in page.attrs['@list']]
        self.assertEqual(commands[0],(111,0,[12,b'BlueKalosLaverreGym.gym_open?']))
        self.assertEqual(commands[1][0:2],(201,1))
        self.assertEqual(commands[4],(355,1,[b'BlueKalosLaverreGym.gym_blocked']))
        self.assertEqual(sum(op==201 for op,_,_ in commands),1)

    def test_sparse_native_harness_has_original_bound_guide_and_guards(self):
        harness=c.native_harness()
        for part in [b"module KalosLaverreGymEntryWindowsProof",b"def self.fly_disabled?(route)",
                     b"BlueKalosLaverreGym.#{handler}",b"BlueKalosLaverreGym.gym_blocked"]:
            self.assertIn(part,harness)
        self.assertIn(c.PROOF.encode("ascii"),harness)
        self.assertIn("KalosLaverreGymEntryWindowsProof.run",c.HOOK)
