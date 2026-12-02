from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/p) for p in ('qa/kalos_laverre_factory_yard_windows','qa/kalos_fossil_windows','scripts/regions')]
import laverre_factory_yard_case as c

class LaverreFactoryYardProof(unittest.TestCase):
    def test_aliases_exclude_stock_and_compiled_refs(self):
        index={2:None,5:None}
        self.assertEqual(c.aliases(index,['Map002.rxdata','Map005.rxdata','Map010.rxdata'],{1,3,7,8,9}),
            {c.DISTRICT:4,c.YARD:6})
        with self.assertRaises(ValueError): c.aliases(index,['Map002.rxdata'],set())

    def test_original_yard_gate_and_limited_layout(self):
        self.assertEqual(c.SCOPE,('LAVERRE_CENTRO','FABRICA_POKEBOLAS_PATIO'))
        lay=c.w.opening_layouts(ball_factory_mode=True)
        self.assertEqual(lay[c.DISTRICT]['links'][c.YARD],{'event':5,'trigger':[21,0],'standing':[21,1]})
        self.assertEqual(lay[c.YARD]['links'][c.DISTRICT]['trigger'],[14,19])
        self.assertEqual(c.factory.GATES[c.DISTRICT,c.YARD][0],"factory")
        self.assertEqual(c.factory.ACTIONS[c.YARD],((3401,(11,14),"PATIO_STATUS","yard_status"),))
        self.assertNotIn("FABRICA_POKEBOLAS_PRODUCAO",c.SCOPE)
        self.assertNotIn("FABRICA_POKEBOLAS_COMANDO",c.SCOPE)

    def test_native_author_gate_condition_and_refusal_body(self):
        page=c.w.event_page(warp=(21,14,18),touch=True)
        c.factory.gate(page,"factory")
        commands=[(cmd.attrs['@code'],cmd.attrs['@indent'],cmd.attrs['@parameters']) for cmd in page.attrs['@list']]
        self.assertEqual(commands[0],(111,0,[12,b'BlueKalosBallFactory.factory_open?']))
        self.assertEqual(commands[1][0:2],(201,1))
        self.assertEqual(commands[4],(355,1,[b'BlueKalosBallFactory.factory_blocked']))
        self.assertEqual(sum(op==201 for op,_,_ in commands),1)

    def test_exact_sparse_native_harness_preserves_isolation_guards(self):
        harness=c.native_harness()
        for part in [b"module KalosLaverreFactoryYardWindowsProof",b"def self.fly_disabled?(route)",
                     b"BlueKalosBallFactory.factory_blocked",b"def self.blocked_port"]:
            self.assertIn(part,harness)
        self.assertIn(c.PROOF.encode("ascii"),harness)
