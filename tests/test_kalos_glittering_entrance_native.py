"""Authored graph, guarded lower entrance, and source-fragment boundaries."""
import importlib.util
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("glittering_qa",ROOT/"qa/kalos_glittering_entrance_native/overlay.py")
q=importlib.util.module_from_spec(spec)
spec.loader.exec_module(q)
sp=importlib.util.spec_from_file_location("r04_model",Path(__file__).with_name("test_kalos_r04_native_overlay.py"))
m=importlib.util.module_from_spec(sp)
sp.loader.exec_module(m)


class GlitteringProof(unittest.TestCase):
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
        self.assertEqual(len(maps),31)
        self.assertEqual(proof["transfers"],q.TRANSFERS)
        self.assertEqual(proof["start"],(self.ids["AMBRETTE"],26,1))
        self.assertEqual({k:proof["walk"][k] for k in ("A","D","N","F","T")},{"A":3,"D":1,"N":1,"F":1,"T":6})
        if authentic:
            self.assertEqual(proof["walk"]["W"],244)
        self.assertEqual([r for r in steps if r[0]=="D"],[
            ("D",self.ids["CINTILANTE_GALERIA"],25,1,1,8,self.ids["CINTILANTE_ESCAVACAO"],10,19,8)])
        gallery=q.r04.loads(maps[f"Map{self.ids['CINTILANTE_GALERIA']:03d}.rxdata"])
        gate=gallery.attrs["@events"][1]
        steps=gate.attrs["@pages"][0].attrs["@list"]
        self.assertEqual([r.attrs["@code"] for r in steps],[111,201,0,411,355,0,412,0])
        self.assertEqual(steps[0].attrs["@parameters"],[12,b"BlueKalosGlittering.deep_open?"])
        self.assertEqual(steps[1].attrs["@parameters"],[0,self.ids["CINTILANTE_ESCAVACAO"],10,19,8,0])
        self.assertEqual(steps[4].attrs["@parameters"],[b"BlueKalosGlittering.deep_blocked"])
        self.assertNotIn("CYLLAGE",self.ids)

    def test_full_structural_paths(self):
        self.verify(*self.structural())

    def test_source_fragment_rejects_missing_and_conflicting_references(self):
        with TemporaryDirectory() as tmp:
            candidate=Path(tmp)
            (candidate/"PBS").mkdir()
            with self.assertRaisesRegex(ValueError,"PBS Cintilante ausente"):
                q.author.source_fragments(candidate,self.ids)
            (candidate/"PBS/trainer_types.txt").write_text(f"[{q.author.TYPE}]\n",encoding="utf-8")
            with self.assertRaisesRegex(ValueError,"Treinadores.+já instalados"):
                q.author.source_fragments(candidate,self.ids)

    @unittest.skipUnless(os.getenv("KALOS_AUTHOR_QA") and os.getenv("KALOS_CAVE_AUTHOR_QA"), "authentic optional local assets")
    def test_exact_local_role5_7_36(self):
        orig=Path(os.environ["KALOS_AUTHOR_QA"]).resolve(strict=True)
        cave=Path(os.environ["KALOS_CAVE_AUTHOR_QA"]).resolve(strict=True)
        stock=q.r04.loads(q.r04.read(orig,"Data/Tilesets.rxdata"))
        c,shape=q.cave.cave_source(cave,{"36":36},stock)
        roles={r:q.r04.native_role(orig,r,int(r),stock)[0] for r in ("5","7")}
        self.verify(roles|{"36":c},shape,True)
