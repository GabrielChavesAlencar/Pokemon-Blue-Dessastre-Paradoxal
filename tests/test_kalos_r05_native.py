"""Structural tests for the actual source graph; not a playthrough receipt."""
import importlib.util
import os
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("camphrier_overlay",ROOT/"qa/kalos_r05_native/overlay.py")
q=importlib.util.module_from_spec(spec)
spec.loader.exec_module(q)
r=importlib.util.spec_from_file_location("r04_contract",Path(__file__).with_name("test_kalos_r04_native_overlay.py"))
refs=importlib.util.module_from_spec(r)
r.loader.exec_module(refs)


class R05Contract(unittest.TestCase):
    def verify_graph(self,sheets,exact=False):
        ids=q.aliases({1,2},{"Map001.rxdata","Map002.rxdata","Map003.rxdata"})
        files,steps,meta=q.make(sheets,ids,"Object ball")
        self.assertEqual(len(files),20)
        self.assertNotIn(3,ids.values())
        self.assertEqual(meta["start"],(ids["LUMIOSE_SUL"],15,18))
        self.assertEqual(meta["steps"]|{"W":226},{"A":3,"B":1,"D":3,"P":2,"T":8,"W":226})
        if exact:
            self.assertEqual(meta["steps"]["W"],226)
        self.assertNotIn("R06",meta["transfers"])
        self.assertNotIn("PARFUM_JARDIM",meta["transfers"])
        direct=set()
        guarded={}
        for key,mid in ids.items():
            obj=q.r04.loads(files[f"Map{mid:03d}.rxdata"]).attrs
            for ev in obj["@events"].values():
                page,=ev.attrs["@pages"]
                ops=[x.attrs for x in page.attrs["@list"]]
                for op in ops:
                    if op["@code"]==201:
                        mode,target,x,y,direction,fade=op["@parameters"]
                        self.assertEqual(mode,0)
                        self.assertIn(target,ids.values())
                        direct.add((mid,target))
                        if ops[0]["@code"]==111:
                            guarded[key,target]=ops[0]["@parameters"]
        self.assertEqual(len(direct),38)
        self.assertTrue(all((b,a) in direct for a,b in direct))
        self.assertEqual(guarded["LUMIOSE_SUL",ids["R05"]],[12,b"BlueKalosCamphrier.r05_open?"])
        self.assertNotIn(("R05",ids["LUMIOSE_SUL"]),guarded)
        self.assertEqual(guarded["R07_LESTE",ids["R06"]],[12,b"BlueKalosCamphrier.r06_open?"])
        self.assertNotIn(("R06",ids["R07_LESTE"]),guarded)

    def test_requires_full_index_and_author_transfer_contract(self):
        with self.assertRaisesRegex(ValueError,"Missing indexed"):
            q.aliases({1,2},{"Map002.rxdata"})
        self.verify_graph(refs.structural_sheets())

    @unittest.skipUnless(os.getenv("KALOS_AUTHOR_QA"),"canonical donor unavailable")
    def test_genuine_donor_walk(self):
        p=Path(os.environ["KALOS_AUTHOR_QA"]).resolve(strict=True)
        stock=q.r04.loads(q.r04.read(p,"Data/Tilesets.rxdata"))
        self.verify_graph({r:q.r04.native_role(p,r,int(r),stock)[0] for r in ("5","7")},True)
