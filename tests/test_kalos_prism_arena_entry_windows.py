from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/p) for p in ('qa/kalos_prism_arena_entry_windows','qa/kalos_fossil_windows','scripts/regions')]
import prism_arena_entry_case as c

class PrismArenaEntryProof(unittest.TestCase):
    def test_aliases_exclude_stock_and_compiled_refs(self):
        index={2:None,5:None}
        self.assertEqual(c.aliases(index,['Map002.rxdata','Map005.rxdata','Map010.rxdata'],{1,3,7,8,9}),
            {c.QUIZ:4,c.ARENA:6})
        with self.assertRaises(ValueError): c.aliases(index,['Map002.rxdata'],set())

    def test_authored_arena_and_no_playable_leader_payload(self):
        self.assertEqual(c.SCOPE,('TORRE_PRISMA_QUIZ','TORRE_PRISMA_ARENA'))
        self.assertEqual(c.tower.GATES[c.QUIZ,c.ARENA][0],'arena')
        self.assertNotIn(c.north.BINDINGS,c.RUNTIME)
        self.assertEqual(c.tower.ACTIONS[c.ARENA],((2901,(10,4),'KALOS_LEADER_CLEMONT','clemont'),))
        layout=c.w.opening_layouts(prism_tower_mode=True)
        self.assertEqual(layout[c.QUIZ]['links'][c.ARENA],{'event':2,'trigger':[15,2],'standing':[15,3]})
        self.assertEqual(layout[c.ARENA]['links'][c.QUIZ]['trigger'],[10,16])
        self.assertFalse(hasattr(c,'trainer_fragments'))

    def test_gate_runs_author_denial_without_unconditional_port(self):
        page=c.w.event_page(warp=(21,10,15),touch=True)
        c.tower.gate(page,'arena')
        commands=[(cmd.attrs['@code'],cmd.attrs['@indent'],cmd.attrs['@parameters']) for cmd in page.attrs['@list']]
        self.assertEqual(commands[0],(111,0,[12,b'BlueKalosPrismTower.arena_open?']))
        self.assertEqual(commands[1][0:2],(201,1))
        self.assertEqual(commands[4],(355,1,[b'BlueKalosPrismTower.arena_blocked']))
        self.assertEqual(sum(op==201 for op,_,_ in commands),1)

    def test_sparse_pinned_native_harness(self):
        harness=c.native_harness()
        self.assertIn(b"module KalosPrismArenaEntryWindowsProof",harness)
        self.assertIn(c.PROOF.encode("ascii"),harness)
        self.assertIn("KalosPrismArenaEntryWindowsProof.run",c.HOOK)
