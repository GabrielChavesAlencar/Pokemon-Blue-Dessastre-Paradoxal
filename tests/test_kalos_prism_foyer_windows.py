import sys
from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/p) for p in ('qa/kalos_prism_foyer_windows','qa/kalos_fossil_windows','scripts/regions')]
import prism_foyer_case as c

class PrismFoyerProof(unittest.TestCase):
    def test_aliases_exclude_stock_and_compiled_refs(self):
        index={2:None,5:None}
        self.assertEqual(c.aliases(index,['Map002.rxdata','Map005.rxdata','Map010.rxdata'],{1,3,7,8,9}),
            {c.CITY:4,c.FOYER:6})
        with self.assertRaises(ValueError): c.aliases(index,['Map002.rxdata'],set())

    def test_authored_lobby_layout_and_scope(self):
        self.assertEqual(c.SCOPE,('LUMIOSE_NORTE','TORRE_PRISMA_ENTRADA'))
        self.assertEqual(c.tower.GATES[c.CITY,c.FOYER][0],'entry')
        self.assertNotIn(c.north.BINDINGS,c.RUNTIME)
        self.assertEqual(c.tower.ACTIONS[c.FOYER],((2901,(7,6),'KALOS_PRISM_GUIDE','guide'),))
        layout=c.w.opening_layouts(prism_tower_mode=True)
        self.assertEqual(layout[c.CITY]['links'][c.FOYER],{'event':4,'trigger':[18,8],'standing':[18,9]})
        self.assertEqual(layout[c.FOYER]['links'][c.CITY],{'event':1,'trigger':[9,14],'standing':[9,13]})

    def test_dark_gate_runs_author_handler_without_unconditional_port(self):
        page=c.w.event_page(warp=(21,9,13),touch=True)
        c.tower.gate(page,'entry')
        commands=[(cmd.attrs['@code'],cmd.attrs['@indent'],cmd.attrs['@parameters']) for cmd in page.attrs['@list']]
        self.assertEqual(commands[0],(111,0,[12,b'BlueKalosPrismTower.entry_open?']))
        self.assertEqual(commands[1][0:2],(201,1))
        self.assertEqual(commands[4],(355,1,[b'BlueKalosPrismTower.entry_blocked']))
        self.assertEqual(sum(op==201 for op,_,_ in commands),1)

    def test_sparse_checked_proof_bytes_and_expected_class(self):
        harness=c.native_harness()
        self.assertEqual(c.HARNESS,"qa/kalos_prism_foyer_windows/check_prism_foyer.rb")
        self.assertIn(b"module KalosPrismFoyerWindowsProof",harness)
        self.assertIn(c.PROOF.encode("ascii"),harness)
        self.assertIn("KalosPrismFoyerWindowsProof.run",c.HOOK)
