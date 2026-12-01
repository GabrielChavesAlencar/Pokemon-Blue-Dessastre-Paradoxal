"""Native Windows Shalour Gym entry/rink: source contracts and full scratch composition."""
from collections import Counter
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"qa"/p) for p in ("kalos_shalour_gym_entry_windows","kalos_r10_windows","kalos_fossil_windows","kalos_shalour_tower_windows")]
import shalour_gym_entry_case as c


class WindowsShalourGymEntry(unittest.TestCase):
    def test_exact_source_and_windows_scope(self):
        layout=c.w.opening_layouts(shalour_gym_mode=True)
        for area,dest,point,standing in [(c.TOWN,c.RINK,[13,8],[13,9]),
                (c.RINK,c.TOWN,[14,23],[14,22]),(c.RINK,c.ARENA,[14,2],[14,3]),
                (c.ARENA,c.RINK,[9,14],[9,13])]:
            link=layout[area]["links"][dest]
            self.assertEqual((link["trigger"],link["standing"]),(point,standing))
        self.assertEqual(c.gym.GATES,{(c.TOWN,c.RINK):("gym","actual Tower rival victory"),
                         (c.RINK,c.ARENA):("arena","four native Shalour Gym trainer victories")})
        raw=c.read(c.ROOT,f"scripts/regions/{c.gym.RUNTIME}")
        self.assertEqual(c.w.git_blob(raw),"04f532e3384387650b7a729b2da66aed8824d847")
        self.assertIn(b"BlueKalosShalourTower.gym_open? == true",raw)
        self.assertIn(b"wins(local) == TRAINERS.length",raw)
        witness=c.read(ROOT,"qa/kalos_shalour_gym_entry_windows/check_shalour_gym_entry.rb")
        self.assertIn(c.PROOF.encode(),witness)
        self.assertIn(b"flags[BlueKalosReflection::R11_DUO_WON]=true",witness)
        self.assertNotIn(b"source::R11_DUO_WON",witness)
        self.assertNotRegex(witness,rb'flags\["shalour_(?:shun|dash|rolanda|kate)_won"\]\s*=(?!=)')
        workflow=c.read(ROOT,".github/workflows/kalos-shalour-gym-entry-windows-standalone.yml")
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
            steps=(game/"Data/shalour-gym-entry-windows-steps.txt").read_text().splitlines()
            self.assertEqual(Counter(x.split(",")[0] for x in steps),
                             {"W":120,"T":2,"D":1,"G":1,"L":1,"R":1,"A":1})
            ids={k:int(v) for k,v in (s.split(",") for s in (game/"Data/shalour-gym-entry-windows-ids.txt").read_text().splitlines())}
            self.assertFalse(set(ids.values())&(set(before)|c.compiled_map_refs(stock)))
            town,rink,arena=(ids[symbol] for symbol in c.SCOPE)
            expected={
                town:({3:[0,rink,14,22,8,0]},{3,1401,1501}, {3:b"gym"}),
                rink:({1:[0,town,13,9,2,0],2:[0,arena,9,13,8,0]},{1,2,1501,1502,1503,1504,1505},{2:b"arena"}),
                arena:({1:[0,rink,14,3,2,0]},{1,1501},{}),
            }
            for idx,(portals,expected_events,gates) in expected.items():
                evs=c.loads(c.read(game,f"Data/Map{idx:03d}.rxdata")).attrs["@events"]
                self.assertEqual(set(evs),expected_events)
                for portal,params in portals.items():
                    cmds=evs[portal].attrs["@pages"][0].attrs["@list"]
                    encoded=[(e.attrs["@code"],e.attrs["@parameters"]) for e in cmds]
                    self.assertEqual([p for code,p in encoded if code==201],[params])
                    if name:=gates.get(portal):
                        self.assertIn((111,[12,b"BlueKalosShalourGym."+name+b"_open?"]),encoded)
                        self.assertIn((355,[b"BlueKalosShalourGym."+name+b"_blocked"]),encoded)
            self.assertFalse((game/"Data/blue-kalos-shalour-gym-ready.txt").exists())
            self.assertFalse((game/"PBS").exists())
            self.assertTrue(result.is_dir())


    @unittest.skipUnless(os.getenv("KALOS_RUBY_BIN"),"optional exact local Ruby runtime")
    def test_native_prior_checkpoint_uses_reflection_not_gym_constant(self):
        qa=c.read(ROOT,"qa/kalos_shalour_gym_entry_windows/check_shalour_gym_entry.rb").decode("utf8")
        reflection=c.ROOT/"scripts/regions/KalosReflection.rb"
        tower=c.ROOT/"scripts/regions/KalosShalourTower.rb"
        gym=c.ROOT/"scripts/regions/KalosShalourGym.rb"
        exact_seed,=[line.strip() for line in qa.splitlines() if "R11_DUO_WON" in line]
        probe=r"""
ARGV.each { |path| load path }
source=BlueKalosShalourGym
raise "wrong target module contract" if source.const_defined?(:R11_DUO_WON,false)
module BlueKalosGeosenge
  def self.r11_open?; true; end
  def self.flags; @flags ||= {}; end
end
flags=source.flags
"""
        probe+=exact_seed+chr(10)+r"""
raise "exact Reflection receipt missing" unless flags=={BlueKalosReflection::R11_DUO_WON=>true}
raise "Reflection receipt improperly opened gym" if source.gym_open? || source.arena_open?
flags[BlueKalosShalourTower::RIVAL_WIN]=true
raise "native Tower flag did not open only entry" unless source.gym_open? && !source.arena_open? && source.wins(flags)==0
"""
        result=subprocess.run([os.environ["KALOS_RUBY_BIN"],"--disable-gems","-",
            str(reflection),str(tower),str(gym)],input=probe,text=True,capture_output=True,check=False)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
