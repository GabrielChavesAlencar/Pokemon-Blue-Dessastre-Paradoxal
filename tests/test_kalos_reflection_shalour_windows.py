"""Native Windows B1/East/Shalour: source contracts and full scratch composition."""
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
sys.path[:0]=[str(ROOT/"qa"/p) for p in ("kalos_reflection_shalour_windows","kalos_r10_windows","kalos_fossil_windows","kalos_grant_windows")]
import reflection_shalour_case as c


class WindowsReflectionShalour(unittest.TestCase):
    def test_exact_source_and_windows_scope(self):
        layout=c.w.opening_layouts(reflection_mode=True)
        for area,dest,point,standing in [(c.B1,c.EAST,[28,3],[28,4]),
                (c.EAST,c.B1,[3,16],[3,15]),(c.EAST,c.TOWN,[24,6],[23,6]),
                (c.TOWN,c.EAST,[0,18],[1,18])]:
            link=layout[area]["links"][dest]
            self.assertEqual((link["trigger"],link["standing"]),(point,standing))
        self.assertEqual(layout[c.B1]["landmarks"]["bifurcacao"],c.START)
        raw=c.read(c.ROOT,f"scripts/regions/{c.ref.RUNTIME}")
        self.assertEqual(c.w.git_blob(raw),"bd8fe97c3f1d81bc6ed038aa08895576ec7f8982")
        for piece in (b'def self.east_sign',b'def self.town_sign',b'return false unless flags'):
            self.assertIn(piece,raw)
        witness=c.read(ROOT,"qa/kalos_reflection_shalour_windows/check_reflection_shalour.rb")
        self.assertIn(c.PROOF.encode(),witness)
        self.assertNotRegex(witness,rb'flags\["reflection_(?:tierno_flash|gyro_ball)"\]\s*=(?!=)')
        workflow=c.read(ROOT,".github/workflows/kalos-reflection-shalour-windows-standalone.yml")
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
            steps=(game/"Data/reflection-shalour-windows-steps.txt").read_text().splitlines()
            self.assertEqual(Counter(x.split(",")[0] for x in steps),{"W":142,"T":4,"E":1,"S":1})
            ids={k:int(v) for k,v in (s.split(",") for s in (game/"Data/reflection-shalour-windows-ids.txt").read_text().splitlines())}
            self.assertFalse(set(ids.values())&(set(before)|c.compiled_map_refs(stock)))
            b1,east,town=(ids[symbol] for symbol in c.SCOPE)
            expected={
                b1:({3:[0,east,3,15,8,0]},{3,1401,1402,1403,1404},None),
                east:({1:[0,b1,28,4,2,0],2:[0,town,1,18,6,0]},{1,2,1401},b"east_sign"),
                town:({2:[0,east,23,6,4,0]},{2,1401},b"town_sign"),
            }
            for idx,(portals,expected_events,sign) in expected.items():
                evs=c.loads(c.read(game,f"Data/Map{idx:03d}.rxdata")).attrs["@events"]
                self.assertEqual(set(evs),expected_events)
                for portal,params in portals.items():
                    cmds=evs[portal].attrs["@pages"][0].attrs["@list"]
                    encoded=[(e.attrs["@code"],e.attrs["@parameters"]) for e in cmds]
                    self.assertEqual(encoded,[(201,params),(0,[])])
                if sign:
                    script=evs[1401].attrs["@pages"][0].attrs["@list"][0].attrs
                    self.assertEqual(script["@parameters"],[b"BlueKalosReflection."+sign])
            self.assertFalse((game/"Data/blue-kalos-reflection-ready.txt").exists())
            self.assertFalse((game/"PBS").exists())
            self.assertTrue(result.is_dir())
