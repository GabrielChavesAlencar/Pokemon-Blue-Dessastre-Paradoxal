from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/p) for p in ('qa/kalos_route14_entry_windows','qa/kalos_fossil_windows','scripts/regions')]
import route14_entry_case as c

class Route14EntryProof(unittest.TestCase):
    def test_aliases_exclude_stock_and_compiled_refs(self):
        index={2:None,5:None}
        self.assertEqual(c.aliases(index,['Map002.rxdata','Map005.rxdata','Map010.rxdata'],{1,3,7,8,9}),
            {c.CITY:4,c.TRAIL:6})
        with self.assertRaises(ValueError): c.aliases(index,['Map002.rxdata'],set())

    def test_authored_gate_and_dry_route_scope(self):
        self.assertEqual(c.SCOPE,('LUMIOSE_NORTE','R14'))
        self.assertEqual(c.trail.GATE,(c.CITY,c.TRAIL))
        self.assertEqual(len(c.trail.water_cells(c.TRAIL)),124)
        self.assertNotIn(c.north.BINDINGS,c.RUNTIME)
        layout=c.w.opening_layouts(laverre_trail_mode=True)
        self.assertEqual(layout[c.CITY]['links'][c.TRAIL],{'event':5,'trigger':[25,0],'standing':[25,1]})
        self.assertEqual(layout[c.TRAIL]['links'][c.CITY]['trigger'],[17,28])
        self.assertEqual(layout[c.TRAIL]['landmarks']['passarela'],(15,18))
        self.assertEqual(c.trail.ACTIONS[c.TRAIL][0],(3101,(16,22),"KALOS_R14_TRAIL_SIGN","trail_sign"))

    def test_gate_runs_author_denial_without_unconditional_port(self):
        page=c.w.event_page(warp=(21,17,27),touch=True)
        c.trail.gate(page)
        commands=[(cmd.attrs['@code'],cmd.attrs['@indent'],cmd.attrs['@parameters']) for cmd in page.attrs['@list']]
        self.assertEqual(commands[0],(111,0,[12,b'BlueKalosLaverreTrail.route_open?']))
        self.assertEqual(commands[1][0:2],(201,1))
        self.assertEqual(commands[4],(355,1,[b'BlueKalosLaverreTrail.route_blocked']))
        self.assertEqual(sum(op==201 for op,_,_ in commands),1)

    def test_sparse_pinned_native_harness(self):
        harness=c.native_harness()
        self.assertIn(b"module KalosRoute14EntryWindowsProof",harness)
        self.assertIn(c.PROOF.encode("ascii"),harness)
        self.assertIn("KalosRoute14EntryWindowsProof.run",c.HOOK)
