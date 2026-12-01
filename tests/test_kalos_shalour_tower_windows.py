"""Native Windows Shalour/Tower Council: source contracts and full scratch composition."""
from collections import Counter
import os
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"qa"/p) for p in ("kalos_shalour_tower_windows","kalos_r10_windows","kalos_fossil_windows")]
import shalour_tower_case as c

def catalog(game):
    pbs=game/"PBS"
    pbs.mkdir()
    catalogues={"pokemon":{"MEOWSTIC","ABSOL"},"abilities":{"KEENEYE","SUPERLUCK"},
                "moves":set("FAKEOUT LIGHTSCREEN PSYBEAM DISARMINGVOICE BITE SLASH QUICKATTACK".split())}
    for species,ability,moves in c.tower.STARTER_PARTIES:
        catalogues["pokemon"].add(species)
        catalogues["abilities"].add(ability)
        catalogues["moves"].update(moves.split(","))
    for kind,entries in catalogues.items():
        (pbs/f"{kind}.txt").write_text("\n".join(f"[{value}]" for value in sorted(entries)),encoding="ascii")
    return pbs




class WindowsShalourTower(unittest.TestCase):
    def test_exact_source_and_windows_scope(self):
        layout=c.w.opening_layouts(shalour_tower_mode=True)
        for area,dest,point,standing in [(c.TOWN,c.PLAZA,[22,0],[22,1]),
                (c.PLAZA,c.TOWN,[12,20],[12,19]),(c.PLAZA,c.HALL,[12,6],[12,7]),
                (c.HALL,c.PLAZA,[14,23],[14,22])]:
            link=layout[area]["links"][dest]
            self.assertEqual((link["trigger"],link["standing"]),(point,standing))
        self.assertEqual(c.gym.GATES[(c.TOWN,"GINASIO_SHALOUR")],("gym","actual Tower rival victory"))
        raw=c.read(c.ROOT,f"scripts/regions/{c.tower.RUNTIME}")
        self.assertEqual(c.w.git_blob(raw),"5430be59a9cec4beac3333098dcd2aebb9971319")
        for piece in (b'RIVAL_PARTY = {"CHESPIN" => 0',b"decision = TrainerBattle.start_core(kind, name, version)",
                      b"decision == 1 && flags.equal?(progress)"):
            self.assertIn(piece,raw)
        witness=c.read(ROOT,"qa/kalos_shalour_tower_windows/check_shalour_tower.rb")
        self.assertIn(c.PROOF.encode(),witness)
        self.assertNotRegex(witness,rb'flags\[win\]\s*=(?!=)')
        workflow=c.read(ROOT,".github/workflows/kalos-shalour-tower-windows-standalone.yml")
        self.assertNotRegex(workflow,rb"(?i)android|codex|upload-artifact|runs-on: self-hosted")
        self.assertIn(b"branches: [qa/kalos-fossil-windows-isolated]",workflow)
        self.assertIn(b"ff6091b23603b3298ad72a7584b02a51e1d01c0e",workflow)

    @unittest.skipUnless(os.getenv("KALOS_EXACT_WINDOWS_AUTHOR") and os.getenv("KALOS_EXACT_WINDOWS_STOCK"),
        "optional local exact original assets and stock MapInfos")
    def test_whole_stage_with_original_geometry_and_stock_preserved(self):
        donor=Path(os.environ["KALOS_EXACT_WINDOWS_AUTHOR"])
        stock=Path(os.environ["KALOS_EXACT_WINDOWS_STOCK"])
        with TemporaryDirectory() as scratch:
            temp=Path(scratch)
            game=temp/"Kalos-Windows-Stock"
            archive=temp/"Kalos-Windows-FRLG.rar"
            seven=temp/"7z.exe"
            unpack=temp/"Kalos-Windows-FRLG-inert"
            result=temp/"Kalos-Windows-QA-result"
            archive.touch()
            seven.touch()
            shutil.copytree(stock/"Data",game/"Data")
            (game/"Graphics/Tilesets").mkdir(parents=True)
            (game/"Graphics/Autotiles").mkdir()
            catalog(game)
            (game/"mkxp.json").write_text('{\n}\n',encoding="ascii")
            env={"GITHUB_ACTIONS":"true","RUNNER_ENVIRONMENT":"github-hosted","RUNNER_TEMP":scratch}
            with patch.object(c,"os",SimpleNamespace(name="nt",environ=env)), \
                 patch.object(c,"canonical_configs"),patch.object(c,"checked_stock"), \
                 patch.object(c,"extract",return_value=donor):
                c.stage(*map(Path,map(str,(game,archive,seven,unpack,result))))
            before=c.loads(c.read(stock,"Data/MapInfos.rxdata"))
            after=c.loads(c.read(game,"Data/MapInfos.rxdata"))
            self.assertEqual(len(after)-len(before),3)
            self.assertEqual({idx:after[idx] for idx in before},before)
            old_palettes=c.loads(c.read(stock,"Data/Tilesets.rxdata"))
            new_palettes=c.loads(c.read(game,"Data/Tilesets.rxdata"))
            self.assertEqual(len(new_palettes)-len(old_palettes),2)
            self.assertEqual(new_palettes[:len(old_palettes)],old_palettes)
            self.assertEqual([t.attrs["@id"] for t in new_palettes[-2:]],list(range(len(old_palettes),len(old_palettes)+2)))
            steps=(game/"Data/shalour-tower-windows-steps.txt").read_text().splitlines()
            self.assertEqual(Counter(x.split(",")[0] for x in steps),
                             {"W":150,"T":4,"P":1,"G":1,"N":1,"F":1,"R":1,"K":1})
            ids={k:int(v) for k,v in (s.split(",") for s in (game/"Data/shalour-tower-windows-ids.txt").read_text().splitlines())}
            self.assertFalse(set(ids.values())&(set(before)|c.compiled_map_refs(stock)))
            town,plaza,hall=(ids[symbol] for symbol in c.SCOPE)
            expected={
                town:({4:[0,plaza,12,19,8,0]},{4,1401,1501}),
                plaza:({1:[0,town,22,1,2,0],2:[0,hall,14,22,8,0]},{1,2,1601}),
                hall:({1:[0,plaza,12,7,2,0]},{1,1601,1602,1603,1604}),
            }
            for idx,(portals,expected_events) in expected.items():
                evs=c.loads(c.read(game,f"Data/Map{idx:03d}.rxdata")).attrs["@events"]
                self.assertEqual(set(evs),expected_events)
                for portal,params in portals.items():
                    cmds=evs[portal].attrs["@pages"][0].attrs["@list"]
                    encoded=[(e.attrs["@code"],e.attrs["@parameters"]) for e in cmds]
                    self.assertEqual(encoded,[(201,params),(0,[])])
                if idx==hall:
                    script=evs[1602].attrs["@pages"][0].attrs["@list"][0].attrs
                    self.assertEqual(script["@parameters"],[b"BlueKalosShalourTower.rival"])
            self.assertFalse((game/"Data/blue-kalos-shalour-tower-ready.txt").exists())
            self.assertFalse((game/"Data/blue-kalos-shalour-gym-ready.txt").exists())
            self.assertIn(b"[BLUE_KALOS_TOWER_RIVAL_F,Serena,0]",c.read(game,"PBS/trainers_kalos_tower.txt"))
            self.assertTrue(result.is_dir())

    def test_original_rosters_for_three_starters_are_distinct_and_missing_source_fails(self):
        with TemporaryDirectory() as temp:
            game=Path(temp)
            pbs=catalog(game)
            exact=c.tower.fragments(game)
            parties=exact["PBS/trainers_kalos_tower.txt"].splitlines()
            for identity in ("BLUE_KALOS_TOWER_RIVAL_M,Calem","BLUE_KALOS_TOWER_RIVAL_F,Serena"):
                for i,(starter,_,_) in enumerate(c.tower.STARTER_PARTIES):
                    row=parties.index(f"[{identity},{i}]".encode())
                    self.assertIn(f"Pokemon = {starter},30".encode(),parties[row+1:row+15])
            (pbs/"moves.txt").unlink()
            with self.assertRaisesRegex(ValueError,"Catálogo Torre Mestra incompleto"):
                c.tower.fragments(game)
