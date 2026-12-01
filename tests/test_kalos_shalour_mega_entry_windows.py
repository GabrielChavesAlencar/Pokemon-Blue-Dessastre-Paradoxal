"""Native Windows Shalour Tower Upper entry: source contracts and full scratch composition."""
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
sys.path[:0]=[str(ROOT/"qa"/p) for p in ("kalos_shalour_mega_entry_windows","kalos_r10_windows","kalos_fossil_windows","kalos_shalour_tower_windows")]
import shalour_mega_entry_case as c


class WindowsShalourMegaEntry(unittest.TestCase):
    def test_exact_source_and_windows_scope(self):
        layout=c.w.opening_layouts(tower_mega_mode=True)
        for area,dest,point,standing in [(c.GROUND,c.UPPER,[24,4],[24,5]),
                (c.UPPER,c.GROUND,[6,19],[6,18]),(c.UPPER,c.TERRACE,[8,1],[8,2]),
                (c.TERRACE,c.UPPER,[12,16],[12,15])]:
            link=layout[area]["links"][dest]
            self.assertEqual((link["trigger"],link["standing"]),(point,standing))
        self.assertEqual(c.mega.GATE,(c.GROUND,c.UPPER))
        raw=c.read(c.ROOT,f"scripts/regions/{c.mega.RUNTIME}")
        self.assertEqual(c.w.git_blob(raw),"da146c52eacea8c9333359ba173747981c3e806b")
        for key in (b'local["shalour_korrina_won"] == true',b"BlueKalosShalourTower.gym_open?",
                    b'BlueRegions.local_achievements(state, "KALOS").include?("RUMBLE")'):
            self.assertIn(key,raw)
        witness=c.read(ROOT,"qa/kalos_shalour_mega_entry_windows/check_shalour_mega_entry.rb")
        self.assertIn(c.PROOF.encode(),witness)
        self.assertNotIn(b"check_event_trigger_there",witness)
        self.assertNotIn(b"File.open(marker",witness)
        workflow=c.read(ROOT,".github/workflows/kalos-shalour-mega-entry-windows-standalone.yml")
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
            steps=(game/"Data/shalour-mega-entry-windows-steps.txt").read_text().splitlines()
            self.assertEqual(Counter(x.split(",")[0] for x in steps),
                             {"W":144,"T":4,"D":1,"B":1,"R":1,"A":1})
            ids={k:int(v) for k,v in (s.split(",") for s in (game/"Data/shalour-mega-entry-windows-ids.txt").read_text().splitlines())}
            self.assertFalse(set(ids.values())&(set(before)|c.compiled_map_refs(stock)))
            ground,upper,terrace=(ids[symbol] for symbol in c.SCOPE)
            expected={
                ground:({2:[0,upper,6,18,8,0]},{2,1601,1602,1603,1604}),
                upper:({1:[0,terrace,12,15,8,0],2:[0,ground,24,5,2,0]},{1,2,1801}),
                terrace:({1:[0,upper,8,2,2,0]},{1,1801}),
            }
            for idx,(portals,expected_events) in expected.items():
                evs=c.loads(c.read(game,f"Data/Map{idx:03d}.rxdata")).attrs["@events"]
                self.assertEqual(set(evs),expected_events)
                for portal,params in portals.items():
                    cmds=evs[portal].attrs["@pages"][0].attrs["@list"]
                    encoded=[(e.attrs["@code"],e.attrs["@parameters"]) for e in cmds]
                    self.assertEqual([p for code,p in encoded if code==201],[params])
                    if idx==ground:
                        self.assertIn((111,[12,b"BlueKalosTowerMega.stairs_open?"]),encoded)
                        self.assertIn((355,[b"BlueKalosTowerMega.stairs_blocked"]),encoded)
                if idx==terrace:
                    ev=evs[1801].attrs
                    self.assertEqual((ev["@x"],ev["@y"],ev["@name"]),(12,5,b"KALOS_MEGA_KORRINA"))
            self.assertFalse((game/"Data/blue-kalos-tower-mega-ready.txt").exists())
            self.assertFalse((game/"PBS").exists())
            self.assertTrue(result.is_dir())


    @unittest.skipUnless(os.getenv("KALOS_RUBY_BIN"),"optional actual original Ruby guard")
    def test_exact_native_predicate_rejects_each_independent_missing_receipt(self):
        sources=[c.ROOT/"scripts/regions"/name for name in ("KalosShalourTower.rb","KalosTowerMega.rb")]
        probe=r"""
ARGV.each { |path| load path }
module BlueKalosReflection
  def self.flags; @flags ||= {}; end
end
module BlueKalosOpening
  def self.regional_state; @state ||= {}; end
end
module BlueRegions
  def self.known?(which); which=="KALOS"; end
  def self.local_achievements(state,which); state.fetch(which,[]); end
end
local=BlueKalosReflection.flags
state=BlueKalosOpening.regional_state
gate=BlueKalosTowerMega
rival=BlueKalosShalourTower::RIVAL_WIN
leader="shalour_korrina_won"
local[rival]=true
local[leader]=true
raise "missing badge gate accepted" if gate.stairs_open?
state["KALOS"]=["RUMBLE"]
local.delete(leader)
raise "missing native gym leader gate accepted" if gate.stairs_open?
local[leader]=true
local.delete(rival)
raise "missing Council gate accepted" if gate.stairs_open?
local[rival]=true
raise "full requirements failed or triggered Mega" unless gate.stairs_open? && !gate.tutorial_complete? && !gate.ready?
"""
        result=subprocess.run([os.environ["KALOS_RUBY_BIN"],"--disable-gems","-",*map(str,sources)],
                              input=probe,text=True,capture_output=True,check=False)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
