import sys
from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/p) for p in ('qa/kalos_lumiose_north_windows','qa/kalos_fossil_windows','scripts/regions')]
import lumiose_north_case as c

class LumioseNorthProof(unittest.TestCase):
    def test_aliases_exclude_stock_and_compiled_refs(self):
        index={2:None,5:None}
        self.assertEqual(c.aliases(index,['Map002.rxdata','Map005.rxdata','Map010.rxdata'],{1,3,7,8,9}),
            {c.SOUTH:4,c.CITY:6})
        with self.assertRaises(ValueError): c.aliases(index,['Map002.rxdata'],set())

    def test_original_links_and_independent_scope(self):
        self.assertEqual(c.SCOPE,('R13_SUL','LUMIOSE_NORTE'))
        self.assertIn((c.SOUTH,c.CITY),c.north.GATED)
        self.assertNotIn((c.CITY,c.SOUTH),c.north.GATED)
        self.assertIn(c.north.RUNTIME,c.RUNTIME)
        self.assertNotIn(c.north.BINDINGS,c.RUNTIME)
        self.assertNotIn('KalosPrismTower.rb',c.RUNTIME)
        layout=c.w.opening_layouts(lumiose_north_mode=True)
        self.assertEqual(layout[c.SOUTH]['links'][c.CITY],{'event':3,'trigger':[27,22],'standing':[27,21]})
        self.assertEqual(layout[c.CITY]['links'][c.SOUTH],{'event':1,'trigger':[4,0],'standing':[4,1]})

    def test_authored_dark_gate_does_not_transfer_on_false_branch(self):
        page=c.w.event_page(warp=(21,4,1),touch=True)
        c.north.gate(page)
        commands=[(cmd.attrs['@code'],cmd.attrs['@indent'],cmd.attrs['@parameters']) for cmd in page.attrs['@list']]
        self.assertEqual(commands[0],(111,0,[12,b'BlueKalosLumioseNorth.north_open?']))
        self.assertEqual(commands[1][0:2],(201,1))
        self.assertEqual(commands[4],(355,1,[b'BlueKalosLumioseNorth.blackout']))
        self.assertEqual(sum(op==201 for op,_,_ in commands),1)

    def test_loads_exact_lumiose_harness_from_sparse_checkout(self):
        harness=c.native_harness()
        self.assertEqual(c.HARNESS,"qa/kalos_lumiose_north_windows/check_lumiose_north.rb")
        self.assertIn(b"module KalosLumioseNorthWindowsProof",harness)
        self.assertIn(c.PROOF.encode("ascii"),harness)
        self.assertNotIn(b"KalosPowerGridWindowsProof",harness)
        self.assertIn("KalosLumioseNorthWindowsProof.run",c.HOOK)
