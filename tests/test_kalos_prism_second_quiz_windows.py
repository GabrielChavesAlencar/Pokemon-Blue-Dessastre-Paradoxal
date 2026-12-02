from pathlib import Path
from unittest.mock import patch
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/p) for p in ('qa/kalos_prism_second_quiz_windows','qa/kalos_fossil_windows','scripts/regions')]
import prism_second_quiz_case as c

class PrismSecondQuizProof(unittest.TestCase):
    def test_exact_scope_and_safely_resolved_aliases(self):
        index={2:None,5:None}
        self.assertEqual(c.aliases(index,['Map002.rxdata','Map005.rxdata','Map010.rxdata'],{1,3,7,8,9}),
            {c.FOYER:4,c.QUIZ:6})
        with self.assertRaises(ValueError): c.aliases(index,['Map002.rxdata'],set())
        self.assertEqual(c.SCOPE,('TORRE_PRISMA_ENTRADA','TORRE_PRISMA_QUIZ'))
        self.assertNotIn(c.north.BINDINGS,c.RUNTIME)

    def test_authored_gate_and_second_and_third_station_events(self):
        layout=c.w.opening_layouts(prism_tower_mode=True)
        self.assertEqual(layout[c.FOYER]['links'][c.QUIZ],{'event':2,'trigger':[9,4],'standing':[9,5]})
        self.assertEqual(layout[c.QUIZ]['links'][c.FOYER],{'event':1,'trigger':[14,24],'standing':[14,23]})
        self.assertEqual(c.tower.GATES[c.FOYER,c.QUIZ][0],'entry')
        self.assertEqual(c.tower.ACTIONS[c.QUIZ][1:3],(
            (2902,(22,15),'KALOS_PRISM_BONNIE_TWO','quiz(1)'),
            (2903,(8,9),'KALOS_PRISM_BONNIE_THREE','quiz(2)')))

    def test_author_pbs_scopes_exactly_estel(self):
        species={r[2] for r in c.tower.TRAINERS}|{r[0] for r in c.tower.CLEMONT}
        moves={m for r in c.tower.CLEMONT for m in r[4].split(",")}
        abilities={r[3] for r in c.tower.CLEMONT}
        cat={"trainer_types":set(),"pokemon":species,"moves":moves,"abilities":abilities}
        with patch.object(c.tower,"catalogue",side_effect=lambda _,key: cat[key]):
            pbs=c.estel_pbs(Path("."))
        tp,tr=(pbs[k].decode() for k in c.tower.PBS_NAMES)
        self.assertEqual([s for s in tp.splitlines() if s.startswith("[")],["[BLUE_KALOS_PRISM_STAR]"])
        self.assertEqual([s for s in tr.splitlines() if s.startswith("[")],["[BLUE_KALOS_PRISM_STAR,Estel,0]"])
        self.assertIn("Pokemon = RAICHU,35\n    Gender = female",tr)
        self.assertNotIn("Ability =",tr)
        self.assertNotIn("Moves =",tr)
        self.assertEqual(c.tower.TYPES["BLUE_KALOS_PRISM_STAR"][2]*35,2100)

    def test_sparse_pinned_native_harness(self):
        harness=c.native_harness()
        self.assertIn(b"module KalosPrismSecondQuizWindowsProof",harness)
        self.assertIn(c.PROOF.encode("ascii"),harness)
        self.assertIn("KalosPrismSecondQuizWindowsProof.run",c.HOOK)
