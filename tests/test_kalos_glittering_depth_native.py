"""Require previous bytes unchanged and native excavation event order."""
import importlib.util
import os
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("glittering_depth_qa",ROOT/"qa/kalos_glittering_depth_native/overlay.py")
q=importlib.util.module_from_spec(spec)
spec.loader.exec_module(q)
sp=importlib.util.spec_from_file_location("r04_model",Path(__file__).with_name("test_kalos_r04_native_overlay.py"))
m=importlib.util.module_from_spec(sp)
sp.loader.exec_module(m)


class GlitteringDepthProof(unittest.TestCase):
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
        original,_,_=q.entrance.geometry(sheets,self.ids,"Object ball",layout)
        self.assertEqual(maps,original)
        self.assertEqual(len(maps),31)
        self.assertEqual(proof["transfers"],q.TRANSFERS)
        self.assertEqual(proof["start"],(self.ids[q.GALLERY],25,1))
        self.assertEqual(proof["walk"]["T"],4)
        lower=self.ids[q.LOWER]
        acts=[r for r in steps if r[0] not in ("W","T")]
        self.assertEqual([(r[0],r[1],r[4]) for r in acts],[
            (op,lower,evt) for op,evt in zip("PGLQHCFSJNRX",
                                            [802,803,801,801,803,802,802,802,803,803,803,803],strict=True)])
        if authentic:
            self.assertEqual(proof["walk"]["W"],158)
        self.assertEqual(q.author.ROSTERS[2],(("GULPIN",18,"female"),("ELECTRIKE",18,"female")))
        self.assertEqual(q.author.ROSTERS[3]+q.author.ROSTERS[4],(("SCRAGGY",20,"male"),("CROAGUNK",20,"female")))
        self.assertEqual(q.author.ALLY_STARTERS[0],"BRAIXEN")

    def test_structural_only(self):
        self.verify(*self.structural())

    @unittest.skipUnless(os.getenv("KALOS_AUTHOR_QA") and os.getenv("KALOS_CAVE_AUTHOR_QA"), "authentic optional local assets")
    def test_exact_local_role5_7_36(self):
        orig=Path(os.environ["KALOS_AUTHOR_QA"]).resolve(strict=True)
        cave=Path(os.environ["KALOS_CAVE_AUTHOR_QA"]).resolve(strict=True)
        stock=q.r04.loads(q.r04.read(orig,"Data/Tilesets.rxdata"))
        c,shape=q.cave.cave_source(cave,{"36":36},stock)
        roles={r:q.r04.native_role(orig,r,int(r),stock)[0] for r in ("5","7")}
        self.verify(roles|{"36":c},shape,True)
