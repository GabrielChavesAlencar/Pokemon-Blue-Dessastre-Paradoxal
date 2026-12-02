from pathlib import Path
from unittest.mock import patch
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/p) for p in ('qa/kalos_prism_clemont_windows','qa/kalos_fossil_windows','scripts/regions')]
import prism_clemont_case as c

class PrismClemontProof(unittest.TestCase):
    def test_exact_scope_and_safely_resolved_aliases(self):
        index={2:None,5:None}
        self.assertEqual(c.aliases(index,['Map002.rxdata','Map005.rxdata','Map010.rxdata'],{1,3,7,8,9}),
            {c.QUIZ:4,c.ARENA:6})
        with self.assertRaises(ValueError): c.aliases(index,['Map002.rxdata'],set())
        self.assertEqual(c.SCOPE,('TORRE_PRISMA_QUIZ','TORRE_PRISMA_ARENA'))
        self.assertNotIn(c.north.BINDINGS,c.RUNTIME)

    def test_authored_arena_gate_and_leader(self):
        layout=c.w.opening_layouts(prism_tower_mode=True)
        self.assertEqual(layout[c.QUIZ]['links'][c.ARENA],{'event':2,'trigger':[15,2],'standing':[15,3]})
        self.assertEqual(layout[c.ARENA]['links'][c.QUIZ]['trigger'],[10,16])
        self.assertEqual(c.tower.GATES[c.QUIZ,c.ARENA][0],'arena')
        self.assertEqual(c.tower.ACTIONS[c.ARENA],((2901,(10,4),'KALOS_LEADER_CLEMONT','clemont'),))

    def test_author_pbs_scopes_exactly_clemont(self):
        species={r[2] for r in c.tower.TRAINERS}|{r[0] for r in c.tower.CLEMONT}
        moves={m for r in c.tower.CLEMONT for m in r[4].split(",")}
        abilities={r[3] for r in c.tower.CLEMONT}
        cat={"trainer_types":set(),"pokemon":species,"moves":moves,"abilities":abilities}
        with patch.object(c.tower,"catalogue",side_effect=lambda _,key: cat[key]):
            pbs=c.clemont_pbs(Path("."))
        tp,tr=(pbs[k].decode() for k in c.tower.PBS_NAMES)
        self.assertEqual([s for s in tp.splitlines() if s.startswith("[")],["[BLUE_KALOS_PRISM_LEADER]"])
        self.assertEqual([s for s in tr.splitlines() if s.startswith("[")],["[BLUE_KALOS_PRISM_LEADER,Clemont,0]"])
        self.assertEqual([s for s in tr.splitlines() if s.startswith("Pokemon")],
            ["Pokemon = EMOLGA,35","Pokemon = MAGNETON,35","Pokemon = HELIOLISK,37"])
        self.assertIn("Pokemon = MAGNETON,35\n    Ability = STURDY\n    Moves = THUNDERBOLT,ELECTRICTERRAIN,MIRRORSHOT",tr)
        self.assertEqual(c.tower.TYPES["BLUE_KALOS_PRISM_LEADER"][2]*37,5920)

    def test_sparse_pinned_native_harness(self):
        harness=c.native_harness()
        self.assertIn(b"module KalosPrismClemontWindowsProof",harness)
        self.assertIn(c.PROOF.encode("ascii"),harness)
        self.assertIn("KalosPrismClemontWindowsProof.run",c.HOOK)
