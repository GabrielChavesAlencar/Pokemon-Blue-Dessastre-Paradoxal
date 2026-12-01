"""Actual author map/portal logic, with optional exact local legal art inputs."""
import importlib.util
import os
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("cave_witness",ROOT/"qa/kalos_connecting_native/overlay.py")
q=importlib.util.module_from_spec(spec)
spec.loader.exec_module(q)
sp=importlib.util.spec_from_file_location("r04_model",Path(__file__).with_name("test_kalos_r04_native_overlay.py"))
m=importlib.util.module_from_spec(sp)
sp.loader.exec_module(m)


class CaveProof(unittest.TestCase):
    def verify(self,sheets,layout,actual=False):
        ids=q.aliases({1,2},{"Map001.rxdata","Map002.rxdata","Map003.rxdata"})
        self.assertNotIn(3,ids.values())
        data,steps,proof=q.geometry(sheets,ids,"Object ball",layout)
        self.assertEqual(len(data),24)
        self.assertEqual(proof["transfers"],("CAVERNA_CONEXAO","R08_ALTA","CAVERNA_CONEXAO","R07_OESTE"))
        self.assertEqual({k:proof["walk"][k] for k in ("A","B","T")},{"A":4,"B":1,"T":4})
        if actual:
            self.assertEqual(proof["walk"]["W"],156)
        cave=q.r04.loads(data[f"Map{ids['CAVERNA_CONEXAO']:03d}.rxdata"]).attrs
        self.assertEqual((cave["@width"],cave["@height"],set(cave["@events"])),(29,19,{1,2,601}))
        cliff=q.r04.loads(data[f"Map{ids['R08_ALTA']:03d}.rxdata"]).attrs
        self.assertEqual(set(cliff["@events"]),{1,601})
        self.assertEqual([v for v in steps if v[0]=="B"],[("B",ids["R08_ALTA"],11,17,2)])
        for n,dest in ((1,"R07_OESTE"),(2,"R08_ALTA")):
            page=cave["@events"][n].attrs["@pages"][0].attrs
            native=page["@list"][0].attrs
            self.assertEqual(native["@code"],201)
            self.assertEqual(native["@parameters"][1],ids[dest])

    def test_geometry_with_structural_tiles(self):
        shape=q.r04.opening_layouts(route_seven=True,connecting=True)["CAVERNA_CONEXAO"]
        shape["local_tile_slots"]=[[(610,0) if tuple(t)==(760,0) else (513,0) for t in row]
                                   for row in shape["local_tile_slots"]]
        cap=850
        cave=(6,m.table([15 if i==513 else 0 for i in range(cap)]).data,
              cap,{0,513,610},"structural-only",m.table([0]*cap))
        self.verify(m.structural_sheets()|{"36":cave},shape)

    @unittest.skipUnless(os.getenv("KALOS_AUTHOR_QA") and os.getenv("KALOS_CAVE_AUTHOR_QA"),"authentic optional local assets")
    def test_full_pinned_donor_paths(self):
        orig=Path(os.environ["KALOS_AUTHOR_QA"]).resolve(strict=True)
        cave=Path(os.environ["KALOS_CAVE_AUTHOR_QA"]).resolve(strict=True)
        stock=q.r04.loads(q.r04.read(orig,"Data/Tilesets.rxdata"))
        c,shape=q.cave_source(cave,{"36":36},stock)
        tiles={r:q.r04.native_role(orig,r,int(r),stock)[0] for r in ("5","7")}
        self.verify(tiles|{"36":c},shape,True)
