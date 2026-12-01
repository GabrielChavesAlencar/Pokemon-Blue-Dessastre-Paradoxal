"""Test source-authored Ambrette graph with synthetic and exact pinned tiles."""
import importlib.util
import os
from pathlib import Path
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("ambrette_qa",ROOT/"qa/kalos_ambrette_native/overlay.py")
q=importlib.util.module_from_spec(spec)
spec.loader.exec_module(q)
sp=importlib.util.spec_from_file_location("r04_model",Path(__file__).with_name("test_kalos_r04_native_overlay.py"))
m=importlib.util.module_from_spec(sp)
sp.loader.exec_module(m)


class AmbretteProof(unittest.TestCase):
    def setUp(self):
        self.ids=q.aliases({1,2},{"Map001.rxdata","Map002.rxdata","Map003.rxdata"})
        self.assertFalse({1,2,3}&set(self.ids.values()))

    def structural(self):
        shape=q.r04.opening_layouts(route_seven=True,connecting=True)["CAVERNA_CONEXAO"]
        shape["local_tile_slots"]=[[(610,0) if tuple(t)==(760,0) else (513,0) for t in row]
                                   for row in shape["local_tile_slots"]]
        cap=850
        cave=(6,m.table([15 if i==513 else 0 for i in range(cap)]).data,
              cap,{0,513,610},"structural-only",m.table([0]*cap))
        return m.structural_sheets()|{"36":cave},shape

    def verify(self,sheets,layout,authentic=False):
        maps,steps,proof=q.geometry(sheets,self.ids,"Object ball",layout)
        self.assertEqual(len(maps),28)
        self.assertEqual(proof["transfers"],q.TRANSFERS)
        self.assertEqual(proof["start"],(self.ids["R08_ALTA"],11,17))
        self.assertEqual({k:proof["walk"][k] for k in ("A","B","T")},{"A":8,"B":2,"T":8})
        self.assertNotIn("R09",self.ids)
        self.assertNotIn("CYLLAGE",self.ids)
        if authentic:
            self.assertEqual(proof["walk"]["W"],176)
        self.assertEqual(
            [r for r in steps if r[0]=="B"],
            [("B",self.ids["AMBRETTE"],33,14,6,808),("B",self.ids["R08_BAIXA"],10,3,8,808)])
        edges={}
        for area in q.CHANGED:
            obj=q.r04.loads(maps[f"Map{self.ids[area]:03d}.rxdata"])
            events=obj.attrs["@events"]
            edges[area]={}
            for eid,e in events.items():
                for cmd in e.attrs["@pages"][0].attrs["@list"]:
                    if cmd.attrs["@code"]==201:
                        self.assertEqual(cmd.attrs["@parameters"][0],0)
                        self.assertIn(cmd.attrs["@parameters"][1],self.ids.values())
                        edges[area][eid]=cmd.attrs["@parameters"][1]
            self.assertIn(601 if area=="R08_ALTA" else 701,events)
        self.assertEqual(edges["AMBRETTE"],{1:self.ids["AQUARIO_AMBRETTE"],2:self.ids["LAB_FOSSEIS"],3:self.ids["R08_ALTA"]})
        self.assertEqual(edges["R08_ALTA"],{1:self.ids["CAVERNA_CONEXAO"],2:self.ids["AMBRETTE"]})
        self.assertEqual(edges["R08_BAIXA"],{1:self.ids["AQUARIO_AMBRETTE"]})

    def test_structural_paths(self):
        self.verify(*self.structural())

    def test_frontier_drift_rejected(self):
        source=q.r04.opening_layouts
        def across(**kwargs):
            staged=source(**kwargs)
            if kwargs.get("ambrette",False):
                staged["R08_BAIXA"]["local_tile_slots"][2][10]=(401,0)
            return staged
        with patch.object(q.r04,"opening_layouts",across):
            with self.assertRaisesRegex(ValueError,"Named authored frontier"):
                q.geometry(self.structural()[0],self.ids,"Object ball",self.structural()[1])

    @unittest.skipUnless(os.getenv("KALOS_AUTHOR_QA") and os.getenv("KALOS_CAVE_AUTHOR_QA"),"authentic optional local assets")
    def test_exact_local_role5_7_36(self):
        orig=Path(os.environ["KALOS_AUTHOR_QA"]).resolve(strict=True)
        cave=Path(os.environ["KALOS_CAVE_AUTHOR_QA"]).resolve(strict=True)
        stock=q.r04.loads(q.r04.read(orig,"Data/Tilesets.rxdata"))
        c,shape=q.cave.cave_source(cave,{"36":36},stock)
        roles={r:q.r04.native_role(orig,r,int(r),stock)[0] for r in ("5","7")}
        self.verify(roles|{"36":c},shape,True)
