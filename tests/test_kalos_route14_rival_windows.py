from pathlib import Path
from unittest.mock import patch
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/p) for p in ('qa/kalos_route14_rival_windows','qa/kalos_fossil_windows','scripts/regions')]
import route14_rival_case as c

class Route14RivalProof(unittest.TestCase):
    def test_exact_scope_and_aliases(self):
        index={2:None,5:None}
        self.assertEqual(c.aliases(index,['Map002.rxdata','Map005.rxdata','Map010.rxdata'],{1,3,7,8,9}),
            {c.CITY:4,c.TRAIL:6})
        with self.assertRaises(ValueError): c.aliases(index,['Map002.rxdata'],set())
        self.assertEqual(c.SCOPE,('LUMIOSE_NORTE','R14'))
        self.assertNotIn(c.north.BINDINGS,c.RUNTIME)

    def test_native_sign_not_a_laverre_gate(self):
        layout=c.w.opening_layouts(laverre_trail_mode=True)
        self.assertEqual(layout[c.CITY]['links'][c.TRAIL]['event'],5)
        self.assertEqual(layout[c.TRAIL]['links'][c.CITY]['trigger'],[17,28])
        self.assertNotEqual(c.trail.GATE,(c.TRAIL,'LAVERRE_ENTRADA'))
        self.assertEqual(c.trail.ACTIONS[c.TRAIL][0],(3101,(16,22),'KALOS_R14_TRAIL_SIGN','trail_sign'))

    def test_generated_pbs_projects_only_serena_version_zero_with_no_money(self):
        s={r[1] for r in c.trail.GRASS+c.trail.SURF}
        s.update(r[1] for _,t in c.trail.RODS for r in t)
        s.update(mon for _,_,team in c.trail.TRAINERS for mon,_,_ in team)
        s.update(c.trail.RIVAL_SPECIES)
        data={"pokemon":s,"trainer_types":set(),"pokemon_forms":{"MEOWSTIC,1"}}
        with patch.object(c.trail,"catalogue",side_effect=lambda _,key:data[key]):
            pbs=c.serena_pbs(Path("."),{c.TRAIL:21})
        self.assertEqual(set(pbs),set(c.trail.PBS_NAMES[1:]))
        tp,tr=(pbs[k].decode() for k in c.trail.PBS_NAMES[1:])
        self.assertEqual([s for s in tp.splitlines() if s.startswith("[")],["[BLUE_KALOS_R14_RIVAL_F]"])
        self.assertIn("BaseMoney = 0",tp)
        self.assertEqual([s for s in tr.splitlines() if s.startswith("[")],["[BLUE_KALOS_R14_RIVAL_F,Serena,0]"])
        self.assertIn("Pokemon = MEOWSTIC,35\n    Form = 1\n    Gender = Female",tr)
        self.assertEqual([s for s in tr.splitlines() if s.startswith("Pokemon")],
            ["Pokemon = MEOWSTIC,35","Pokemon = ABSOL,35","Pokemon = DELPHOX,37"])

    def test_missing_exact_stock_meowstic_form_does_not_fallback(self):
        source={c.trail.PBS_NAMES[1]:b"[BLUE_KALOS_R14_RIVAL_F]\nBaseMoney = 0\n",
                c.trail.PBS_NAMES[2]:b"[BLUE_KALOS_R14_RIVAL_F,Serena,1]\n"}
        with patch.object(c.trail,"fragments",return_value=source):
            with self.assertRaisesRegex(ValueError,"Exact Serena PBS section missing"):
                c.serena_pbs(Path("."),{c.TRAIL:21})

    def test_sparse_pinned_native_harness(self):
        harness=c.native_harness()
        self.assertIn(b"module KalosRoute14RivalWindowsProof",harness)
        self.assertIn(c.PROOF.encode("ascii"),harness)
        self.assertIn("KalosRoute14RivalWindowsProof.run",c.HOOK)
