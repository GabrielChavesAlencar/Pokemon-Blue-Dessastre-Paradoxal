"""Typed lab geometry and authoritative Sycamore PBS, not a gameplay receipt."""
import importlib.util
import os
from pathlib import Path
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
source=importlib.util.spec_from_file_location("sycamore_overlay",ROOT/"qa/kalos_sycamore_native/overlay.py")
q=importlib.util.module_from_spec(source)
source.loader.exec_module(q)
r04_test=importlib.util.spec_from_file_location("r04_test",Path(__file__).with_name("test_kalos_r04_native_overlay.py"))
known=importlib.util.module_from_spec(r04_test)
r04_test.loader.exec_module(known)


class ProfessorContract(unittest.TestCase):
    def verify_desk(self,sheets):
        ids=q.r04.temporary_ids({1,2},["Map001.rxdata","Map002.rxdata"])
        maps,manifest=q.native_desk(sheets,ids,"Object ball")
        self.assertEqual(len(maps),14)
        self.assertEqual((manifest["map"],manifest["event"],manifest["desk"]),
                         (ids["LAB_SYCAMORE"],302,(10,4)))
        self.assertEqual(manifest["steps"],[(10,y,8) for y in range(15,4,-1)])
        index=q.r04.loads(maps[f"Map{manifest['map']:03d}.rxdata"]).attrs
        self.assertEqual((index["@width"],index["@height"]),(21,17))
        triggers={item.attrs["@name"] for item in index["@events"].values()}
        self.assertIn(b"KALOS_LAB_RECEPTION",triggers)
        self.assertIn(b"KALOS_PROF_SYCAMORE",triggers)

    def test_sourced_desk_structure(self):
        self.verify_desk(known.structural_sheets())

    @unittest.skipUnless(os.getenv("KALOS_AUTHOR_QA"),"canonical donor private")
    def test_actual_donor(self):
        src=Path(os.environ["KALOS_AUTHOR_QA"]).resolve(strict=True)
        idx=q.r04.loads(q.r04.read(src,"Data/Tilesets.rxdata"))
        self.verify_desk({r:q.r04.native_role(src,r,int(r),idx)[0] for r in ("5","7")})

    def test_real_pbs_producer_retains_roster_and_guards_conflict(self):
        post=q.r04.post
        with tempfile.TemporaryDirectory() as t:
            game=Path(t)
            root=game/"PBS"
            root.mkdir()
            for file,items in (("pokemon",{r[0] for r in post.ROSTER}|{r[1] for r in post.ENCOUNTERS}),
                               ("moves",{x for r in post.ROSTER for x in r[1]}),
                               ("trainer_types",{"RIVAL1"})):
                (root/f"{file}.txt").write_text("".join(f"[{id}]\n" for id in sorted(items)))
            output=post.draft_pbs(game,{"R04":777})  # synthetic in-memory structure only
            rows=output["PBS/trainers_kalos_post_viola.txt"].decode().splitlines()
            self.assertEqual(rows[0],"[BLUE_KALOS_SYCAMORE,Sycamore,0]")
            self.assertEqual([r for r in rows if r.startswith("Pokemon")],
                             [f"Pokemon = {i},{n}" for i,n in q.ROSTER])
            self.assertEqual([r.strip() for r in rows if r.lstrip().startswith("Moves")],
                             ["Moves = "+",".join(r[1]) for r in post.ROSTER])
            self.assertNotIn("Data/blue-kalos-post-viola-ready.txt",output)
            (root/"trainer_types.txt").write_text("[BLUE_KALOS_SYCAMORE]\n")
            with self.assertRaisesRegex(ValueError,"Sycamore já pertence"):
                post.draft_pbs(game,{"R04":777})
