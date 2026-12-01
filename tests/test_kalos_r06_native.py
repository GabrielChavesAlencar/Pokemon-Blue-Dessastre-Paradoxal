"""Exact authoring, movement and callback checks; only hosted motor creates native proof."""
import importlib.util
import os
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("r06",ROOT/"qa/kalos_r06_native/overlay.py")
q=importlib.util.module_from_spec(spec)
spec.loader.exec_module(q)
helper=importlib.util.spec_from_file_location("r04_test",Path(__file__).with_name("test_kalos_r04_native_overlay.py"))
orig=importlib.util.module_from_spec(helper)
helper.loader.exec_module(orig)


class Parfum(unittest.TestCase):
    def verify_authoring(self,sheets,actual=False):
        ids=q.r05.aliases({1,2},{"Map001.rxdata","Map002.rxdata"})
        maps,rows,receipt=q.parfum(sheets,ids,"Object ball")
        self.assertEqual(len(maps),20)
        self.assertEqual(receipt["transfers"],("R06","PARFUM_JARDIM","R06","R07_LESTE"))
        self.assertEqual({op:receipt["steps"][op] for op in ("D","T","A","B")},
                         {"D":1,"T":4,"A":10,"B":1})
        if actual:
            self.assertEqual(receipt["steps"]["W"],176)
        self.assertEqual([row[4] for row in rows if row[0]=="A"],[401,404,402,404,405,403,405,404,401,401])
        g=q.r04.loads(maps[f"Map{ids['PARFUM_JARDIM']:03d}.rxdata"]).attrs
        self.assertEqual((g["@width"],g["@height"]),(31,29))
        self.assertEqual(set(g["@events"]),{1,401,402,403,404,405})
        self.assertEqual(rows[-1],("B",ids["R07_LESTE"],5,9,4))

    def test_authoritative_furfrou_starts_and_return(self):
        self.verify_authoring(orig.structural_sheets())

    @unittest.skipUnless(os.getenv("KALOS_AUTHOR_QA"),"canonical private donor unavailable")
    def test_canonical_donor_real_routes(self):
        path=Path(os.environ["KALOS_AUTHOR_QA"]).resolve(strict=True)
        stock=q.r04.loads(q.r04.read(path,"Data/Tilesets.rxdata"))
        self.verify_authoring({k:q.r04.native_role(path,k,int(k),stock)[0] for k in ("5","7")},True)
