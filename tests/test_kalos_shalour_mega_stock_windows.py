"""Native Windows Shalour Terrace stock Mega mismatch: source contracts and full scratch composition."""
from collections import Counter
import os
import re
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch
import unittest
import zlib

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"qa"/p) for p in ("kalos_shalour_mega_stock_windows","kalos_r10_windows","kalos_fossil_windows")]
import shalour_mega_stock_case as c

def catalog(game):
    pbs=game/"PBS"
    pbs.mkdir()
    by_file={"pokemon":["LUCARIO"],"moves":c.mega.MOVES,"items":["MEGARING","LUCARIONITE"],
             "abilities":["STEADFAST"]}
    for key,values in by_file.items():
        (pbs/f"{key}.txt").write_text(chr(10).join(f"[{x}]" for x in values),encoding="ascii")




class WindowsShalourMegaStock(unittest.TestCase):
    def test_exact_source_and_windows_scope(self):
        layout=c.w.opening_layouts(tower_mega_mode=True)
        self.assertEqual(set(layout[c.TERRACE]["links"]),{c.UPPER})
        self.assertEqual(c.mega.EVENTS[c.TERRACE],((1801,(12,5),"KALOS_MEGA_KORRINA","korrina"),))
        raw=c.read(c.ROOT,f"scripts/regions/{c.mega.RUNTIME}")
        self.assertEqual(c.w.git_blob(raw),"da146c52eacea8c9333359ba173747981c3e806b")
        for key in (b"mon.item = :LUCARIONITE",b"return nil unless mon.hasMegaForm?",
                    b"return false unless temporary && give_ring(local)"):
            self.assertIn(key,raw)
        witness=c.read(ROOT,"qa/kalos_shalour_mega_stock_windows/check_shalour_mega_stock.rb")
        self.assertIn(c.PROOF.encode(),witness)
        self.assertNotIn(b".makeMega",witness)
        self.assertNotIn(b"pbRegisterMegaEvolution",witness)
        workflow=c.read(ROOT,".github/workflows/kalos-shalour-mega-stock-windows-standalone.yml")
        self.assertNotRegex(workflow,rb"(?i)android|codex|upload-artifact|runs-on: self-hosted")
        self.assertIn(b"branches: [qa/kalos-fossil-windows-isolated]",workflow)
        self.assertIn(b"ff6091b23603b3298ad72a7584b02a51e1d01c0e",workflow)

    @unittest.skipUnless(all(os.getenv(x) for x in ("KALOS_EXACT_WINDOWS_AUTHOR","KALOS_EXACT_WINDOWS_STOCK",
        "KALOS_EXACT_WINDOWS_SPECIES_DB","KALOS_EXACT_WINDOWS_MOVE_DB")),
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
            shutil.copyfile(os.environ["KALOS_EXACT_WINDOWS_SPECIES_DB"],game/"Data/species.dat")
            shutil.copyfile(os.environ["KALOS_EXACT_WINDOWS_MOVE_DB"],game/"Data/moves.dat")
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
            self.assertEqual(len(after)-len(before),1)
            self.assertEqual({idx:after[idx] for idx in before},before)
            old_palettes=c.loads(c.read(stock,"Data/Tilesets.rxdata"))
            new_palettes=c.loads(c.read(game,"Data/Tilesets.rxdata"))
            self.assertEqual(len(new_palettes)-len(old_palettes),1)
            self.assertEqual(new_palettes[:len(old_palettes)],old_palettes)
            self.assertEqual(new_palettes[-1].attrs["@id"],len(old_palettes))
            steps=(game/"Data/shalour-mega-stock-windows-steps.txt").read_text().splitlines()
            self.assertEqual(Counter(x.split(",")[0] for x in steps),{"W":18,"N":1,"F":1,"R":1})
            ids={k:int(v) for k,v in (s.split(",") for s in (game/"Data/shalour-mega-stock-windows-ids.txt").read_text().splitlines())}
            self.assertFalse(set(ids.values())&(set(before)|c.compiled_map_refs(stock)))
            evs=c.loads(c.read(game,f"Data/Map{ids[c.TERRACE]:03d}.rxdata")).attrs["@events"]
            self.assertEqual(set(evs),{1801})
            event=evs[1801].attrs
            self.assertEqual((event["@x"],event["@y"],event["@name"]),(12,5,b"KALOS_MEGA_KORRINA"))
            callback=event["@pages"][0].attrs["@list"][0].attrs
            self.assertEqual(callback["@parameters"],[b"BlueKalosTowerMega.korrina"])
            self.assertFalse((game/"Data/blue-kalos-tower-mega-ready.txt").exists())
            trainer=c.read(game,c.mega.PBS_NAMES[1])
            self.assertIn(b"[BLUE_KALOS_TOWER_SUCCESSOR,Korrina,0]",trainer)
            self.assertIn(b"Item = LUCARIONITE",trainer)
            self.assertNotIn(b"MEGAITE",trainer)
            self.assertTrue(result.is_dir())



    @unittest.skipUnless(all(os.getenv(key) for key in ("KALOS_EXACT_WINDOWS_STOCK",
        "KALOS_EXACT_WINDOWS_SPECIES_DB","KALOS_EXACT_WINDOWS_ITEM_DB","KALOS_RUBY_BIN")),
        "optional exact stock data plus actual Mega predicate with local Ruby")
    def test_stock_megastones_and_exact_native_loan_refusal(self):
        species_path=Path(os.environ["KALOS_EXACT_WINDOWS_SPECIES_DB"])
        item_path=Path(os.environ["KALOS_EXACT_WINDOWS_ITEM_DB"])
        self.assertEqual(c.w.git_blob(species_path.read_bytes()),"ee2e2fe4380a1d07ae63d44aa03e4d40ea1c5f2d")
        self.assertEqual(c.w.git_blob(item_path.read_bytes()),c.w.GIT_BLOBS["Data/items.dat"])
        species=c.loads(species_path.read_bytes())
        items=c.loads(item_path.read_bytes())
        pairing=[species[name].attrs["@mega_stone"] for name in ("LUCARIO","LUCARIO_1","LUCARIO_2")]
        self.assertEqual(pairing,[None,"MEGAITE","MEGAITEZ"])
        self.assertIn(b"MegaRing",items["MEGARING"].attrs["@flags"])
        for key in ("LUCARIONITE","MEGAITE","MEGAITEZ"):
            self.assertIn(b"MegaStone",items[key].attrs["@flags"])
        self.assertEqual(items["TM47"].attrs["@move"],"STEELWING") # Optional guide not used by this proof.
        scripts=c.loads(c.read(Path(os.environ["KALOS_EXACT_WINDOWS_STOCK"]),"Data/Scripts.rxdata"))
        native,=[zlib.decompress(raw).decode("utf-8").replace("\r\n","\n") for _,name,raw in scripts
                 if name==b"Pokemon_MegaEvolution"]
        method=re.search(r"(?ms)^  def getMegaForm\n.*?^  def makeMega",native).group().removesuffix("  def makeMega")
        self.assertIn("hasItem?(data.mega_stone)",method)
        harness=r"""
module GameData
  class Item
    def self.try_get(id); %i[MEGARING LUCARIONITE MEGAITE MEGAITEZ].include?(id); end
  end
  class Species
    Row=Struct.new(:species,:form,:unmega_form,:mega_stone,:mega_move)
    def self.try_get(id); id==:LUCARIO; end
    def self.each
      [nil,ARGV.fetch(1).to_sym,ARGV.fetch(2).to_sym].each_with_index do |key,i|
        yield Row.new(:LUCARIO,i,0,key,nil)
      end
    end
  end
  class Move
    def self.try_get(*); true; end
  end
end
class Pokemon
  attr_accessor :item,:shiny
  def initialize(id,*); @species=id; end
  def form_simple; 0; end
  def hasItem?(id); item==id; end
  def learn_move(*); end
end
"""
        exercise=r"""
load ARGV.fetch(0)
route=BlueKalosTowerMega
def route.flags; @flags ||= {}; end
def route.stairs_open?; true; end
def route.ready?; true; end
def route.tutorial_complete?; false; end
def route.give_ring(*); raise "stock attempted ring with invalid loan"; end
def route.trial(*); raise "stock attempted battle with invalid loan"; end
$player=Object.new
raise "original loan or NPC bypassed mismatch" unless route.loan($player).nil? && !route.korrina && route.flags.empty?
unowned=Pokemon.new(:LUCARIO,32,nil,false)
unowned.item=:MEGAITE
raise "stock positive comparison wrong" unless unowned.hasMegaForm? && unowned.getMegaForm==1 && unowned.form_simple==0
"""
        rendered=chr(10).join((harness,"class Pokemon",method,"end",exercise))
        result=subprocess.run([os.environ["KALOS_RUBY_BIN"],"--disable-gems","-",str(c.ROOT/"scripts/regions/KalosTowerMega.rb"),
                               *pairing[1:]],input=rendered,text=True,capture_output=True,check=False)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
