from pathlib import Path
from unittest.mock import patch
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/p) for p in ('qa/kalos_laverre_east_seal_windows','qa/kalos_fossil_windows','scripts/regions')]
import laverre_east_seal_case as c

class LaverreEastSealProof(unittest.TestCase):
    def test_aliases_exclude_stock_and_compiled_refs(self):
        index={2:None,5:None}
        self.assertEqual(c.aliases(index,['Map002.rxdata','Map005.rxdata','Map010.rxdata'],{1,3,7,8,9}),
            {c.LOBBY:4,c.EAST:6})
        with self.assertRaises(ValueError): c.aliases(index,['Map002.rxdata'],set())

    def test_original_door_seal_and_no_later_scope(self):
        self.assertEqual(c.SCOPE,('LAVERRE_GINASIO','LAVERRE_ALA_LESTE'))
        layout=c.w.opening_layouts(laverre_gym_mode=True)
        self.assertEqual(layout[c.LOBBY]['links'][c.EAST],{'event':3,'trigger':[18,6],'standing':[17,6]})
        self.assertEqual(layout[c.EAST]['links'][c.LOBBY]['trigger'],[14,16])
        self.assertEqual(c.gym.ACTIONS[c.EAST][-1],(3303,(16,5),"KALOS_FAIRY_EAST_SEAL","seal(:east)"))
        self.assertNotIn("LAVERRE_ALA_OESTE",c.SCOPE)
        self.assertEqual(c.gym.GATES[c.EAST,"LAVERRE_VALERIE"][0],"arena")
        self.assertNotIn("LAVERRE_VALERIE",c.SCOPE)

    def test_author_pbs_only_two_east_challengers(self):
        species={m for _,t in c.gym.TRAINERS for m,_ in t}|{r[0] for r in c.gym.VALERIE}
        moves={m for r in c.gym.VALERIE for m in r[-1].split(",")}
        abilities={r[-2] for r in c.gym.VALERIE}
        cat={"trainer_types":set(),"pokemon":species,"moves":moves,"abilities":abilities}
        with patch.object(c.gym,"catalogue",side_effect=lambda _,key: cat[key]):
            pbs=c.east_pbs(Path("."))
        tp,tr=(pbs[k].decode() for k in c.gym.PBS_NAMES)
        self.assertEqual([s for s in tp.splitlines() if s.startswith("[")],["[BLUE_KALOS_LAVERRE_FURISODE]"])
        self.assertEqual(set(s for s in tr.splitlines() if s.startswith("[")),
                         {"[BLUE_KALOS_LAVERRE_FURISODE,Linnea,0]","[BLUE_KALOS_LAVERRE_FURISODE,Katherine,0]"})
        self.assertEqual(tr.count("Pokemon = "),2)
        self.assertEqual(tr.count("Gender = female"),2)
        self.assertIn("BaseMoney = 72",tp)

    def test_immutable_sparse_native_harness(self):
        h=c.native_harness()
        for text in (b"module KalosLaverreEastSealWindowsProof",b"def self.fly_disabled?(route)",
                     b'EXPECTED_KEYS={ "L"=>:linnea,"K"=>:katherine }',b"BlueKalosLaverreGym.#{handler}",b"def self.verify_direct(row,target,dest,tx,ty,facing)"):
            self.assertIn(text,h)
        self.assertIn(c.PROOF.encode("ascii"),h)
