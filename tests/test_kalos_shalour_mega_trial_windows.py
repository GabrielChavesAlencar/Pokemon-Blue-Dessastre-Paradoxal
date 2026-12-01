"""Native Windows Shalour isolated canonical Mega trial: source contracts and full scratch composition."""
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
sys.path[:0]=[str(ROOT/"qa"/p) for p in ("kalos_shalour_mega_trial_windows","kalos_r10_windows","kalos_fossil_windows")]
import shalour_mega_trial_case as c

def catalog(game):
    pbs=game/"PBS"
    pbs.mkdir()
    by_file={"pokemon":["LUCARIO"],"moves":c.mega.MOVES,"items":["MEGARING","LUCARIONITE"],
             "abilities":["STEADFAST"]}
    for key,values in by_file.items():
        (pbs/f"{key}.txt").write_text(chr(10).join(f"[{x}]" for x in values),encoding="ascii")




class WindowsShalourMegaTrial(unittest.TestCase):
    def test_exact_source_and_windows_scope(self):
        layout=c.w.opening_layouts(tower_mega_mode=True)
        self.assertEqual(set(layout[c.TERRACE]["links"]),{c.UPPER})
        self.assertEqual(c.mega.EVENTS[c.TERRACE],((1801,(12,5),"KALOS_MEGA_KORRINA","korrina"),))
        raw=c.read(c.ROOT,f"scripts/regions/{c.mega.RUNTIME}")
        self.assertEqual(c.w.git_blob(raw),"da146c52eacea8c9333359ba173747981c3e806b")
        for key in (b"mon.item = :LUCARIONITE",b"return nil unless mon.hasMegaForm?",
                    b"return false unless temporary && give_ring(local)"):
            self.assertIn(key,raw)
        witness=c.read(ROOT,"qa/kalos_shalour_mega_trial_windows/check_shalour_mega_trial.rb")
        self.assertIn(c.PROOF.encode(),witness)
        self.assertNotIn(b".makeMega",witness)
        self.assertNotIn(b"pbRegisterMegaEvolution",witness)
        workflow=c.read(ROOT,".github/workflows/kalos-shalour-mega-trial-windows-standalone.yml")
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
            steps=(game/"Data/shalour-mega-trial-windows-steps.txt").read_text().splitlines()
            self.assertEqual(Counter(x.split(",")[0] for x in steps),{"W":18,"N":1,"X":1,"F":1,"R":1})
            ids={k:int(v) for k,v in (s.split(",") for s in (game/"Data/shalour-mega-trial-windows-ids.txt").read_text().splitlines())}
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
            candidate_body=c.read(game,"Data/shalour-mega-trial-candidate.rb")
            origin=c.read(c.ROOT,f"scripts/regions/{c.mega.RUNTIME}")
            self.assertEqual(c.read(game,"Data/KalosTowerMega.rb"),origin)
            self.assertEqual(candidate_body,c.detached_trial_candidate(origin))
            self.assertIn(b"temporary = shalour_detached_trial_loan(trainer)",candidate_body)
            self.assertNotIn(b"def self.loan",candidate_body)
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


    def test_trial_loan_candidate_keeps_award_and_opponent_sources_unmodified(self):
        raw=c.read(c.ROOT,f"scripts/regions/{c.mega.RUNTIME}")
        patch=c.detached_trial_candidate(raw)
        self.assertEqual(patch.count(b":MEGAITE"),2)
        self.assertNotIn(b"def self.give_ring",patch)
        self.assertNotIn(b"def self.trial(",patch)
        self.assertNotIn(b"def self.offer_lucario",patch)
        self.assertIn(b"private_class_method :shalour_detached_trial_loan",patch)
        with self.assertRaisesRegex(ValueError,"source changed"):
            c.detached_trial_candidate(raw+b"# unsigned change")

    @unittest.skipUnless(os.getenv("KALOS_EXACT_WINDOWS_STOCK") and os.getenv("KALOS_RUBY_BIN"),
        "optional exact native DBK choice handler and Ruby")
    def test_actual_native_mega_command_registration_and_original_trial_ensure(self):
        stock=Path(os.environ["KALOS_EXACT_WINDOWS_STOCK"])
        plugins=c.loads(c.read(stock,"Data/PluginScripts.rxdata"))
        dbk,=[rows for name,_,rows in plugins if name==b"Deluxe Battle Kit"]
        command,=[zlib.decompress(body).decode("utf8").replace("\r\n","\n")
                   for name,body in dbk if name.endswith(b"Command Menu Refactor.rb")]
        fight=re.search(r"(?ms)^  def pbFightMenu\(idxBattler\)\n.*?^  end$",command).group()
        self.assertIn("pbToggleSpecialActions(idxBattler, cmd)",fight)
        raw=c.read(c.ROOT,f"scripts/regions/{c.mega.RUNTIME}")
        qa=ROOT/"qa/kalos_shalour_mega_trial_windows/check_shalour_mega_trial.rb"
        native=chr(10).join(("class BattleHarness",fight,"end"))
        demo=r"""
ARGV.first(2).each { |p| load p }
module GameData
  class Move
    def self.get(key)
      raise "not the authored move" unless key==:BONERUSH
      Struct.new(:type).new(:GROUND)
    end
  end
end
module Effectiveness
  def self.calculate(move,*target)
    raise "unexpected type check" unless move==:GROUND && target==[:STEEL,:FIGHTING]
    2
  end
end
Move=Struct.new(:id,:pp)
Enemy=Struct.new(:hp,:pokemon) do
  def pbTypes(*); [:STEEL,:FIGHTING]; end
end
Battler=Struct.new(:moves)
class BattleHarness
  attr_reader :commands,:battlers
  def initialize(scene,foe)
    @scene=scene
    @battlers=[Battler.new([Move.new(:BONERUSH,25)])]
    @foe=foe
    @commands=[]
    @mega=false
  end
  def pbCanShowFightMenu?(*); true; end
  def pbAutoFightMenu(*); false; end
  def pbGetEligibleBattleMechanic(*); :mega; end
  def pbOwnedByPlayer?(idx); idx==0; end
  def allOtherSideBattlers(_idx); [Enemy.new(30,@foe)]; end
  def pbCanMegaEvolve?(*); true; end
  def pbRegisteredMegaEvolution?(*); @mega; end
  def pbToggleSpecialActions(idx,cmd); @commands<<[idx,cmd]; @mega=true; end
  def pbRegisterMove(idx,slot); @commands<<[idx,slot]; true; end
  def singleBattle?; true; end
end
probe=KalosShalourMegaTrialWindowsProof
def probe.trace(*); end
foe=Struct.new(:hp).new(30)
scene=Object.new.extend(probe::NativeInputs)
battle=BattleHarness.new(scene,foe)
scene.instance_variable_set(:@battle,battle)
scene.instance_variable_set(:@foe,foe)
scene.instance_variable_set(:@actions,0)
scene.instance_variable_set(:@selected_mega,false)
raise "native DBK callback did not accept both authored commands" unless battle.pbFightMenu(0) &&
  battle.commands==[[0,:mega],[0,0]]
# Check cleanup from the exact author's trial method in failing exits.
module TrainerBattle
  def self.start_core(*id)
    raise "not authored original successor" unless id==[:BLUE_KALOS_TOWER_SUCCESSOR,"Korrina",0]
    raise "temporary team incorrect" unless $fixture_trainer.party==[$fixture_loan]
    raise "intentional fixture exception" if $fail_trial
    2
  end
end
module BattleCreationHelperMethods
  def self.skip_battle?; false; end
end
def setBattleRule(*args); $game_temp.battle_rules[:native]=args; end
$stats=Struct.new(:mega_evolution_count).new(0)
class FixtureTemp
  attr_reader :battle_rules
  def initialize; @battle_rules={}; end
  def clear_battle_rules; @battle_rules.clear; end
end
$game_temp=FixtureTemp.new
original_party=[Object.new]
$fixture_trainer=Struct.new(:party).new(original_party)
$fixture_loan=Object.new
raise "a genuine loss completed the trial" if BlueKalosTowerMega.trial($fixture_trainer,$fixture_loan)
raise "actual losing branch did not restore" unless $fixture_trainer.party.equal?(original_party) && $game_temp.battle_rules.empty?
$fail_trial=true
begin
  BlueKalosTowerMega.trial($fixture_trainer,$fixture_loan)
  raise "actual source swallowed exception"
rescue RuntimeError=>error
  raise unless error.message=="intentional fixture exception"
end
raise "exception branch did not restore" unless $fixture_trainer.party.equal?(original_party) && $game_temp.battle_rules.empty?
"""
        with TemporaryDirectory() as tmp:
            patch=Path(tmp)/"scope.rb"
            patch.write_bytes(c.detached_trial_candidate(raw))
            result=subprocess.run([os.environ["KALOS_RUBY_BIN"],"--disable-gems","-",
                str(ROOT/"qa/kalos_shalour_mega_trial_windows/check_shalour_mega_trial.rb"),
                str(c.ROOT/f"scripts/regions/{c.mega.RUNTIME}"),str(patch)],
                input=chr(10).join((native,demo)),text=True,capture_output=True,check=False)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)

    @unittest.skipUnless(os.getenv("KALOS_EXACT_WINDOWS_STOCK") and os.getenv("KALOS_RUBY_BIN"),
        "optional exact stock native Pokemon setters and query")
    def test_story_loan_shiny_witness_uses_actual_native_boolean_api(self):
        stock=Path(os.environ["KALOS_EXACT_WINDOWS_STOCK"])
        scripts=c.loads(c.read(stock,"Data/Scripts.rxdata"))
        native,=[zlib.decompress(raw).decode("utf-8").replace("\r\n","\n") for _,name,raw in scripts
                 if name==b"Pokemon"]
        writer=re.search(r"(?m)^  attr_writer[ \t]+:shiny$",native).group()
        getter=re.search(r"(?ms)^  def shiny\?\n.*?^  end$",native).group()
        self.assertNotRegex(native,r"(?m)^  def shiny(?: |\(|$)")
        raw=c.read(c.ROOT,f"scripts/regions/{c.mega.RUNTIME}")
        self.assertIn(b"mon.shiny = false",c.detached_trial_candidate(raw))
        witness=c.read(ROOT,"qa/kalos_shalour_mega_trial_windows/check_shalour_mega_trial.rb").decode("utf8")
        exact_check=re.search(r"&& (!loan\.shiny\??),",witness).group(1)
        demo=r"""
loan=Pokemon.new
loan.shiny=false
begin
  loan.shiny
  raise "former witness unexpectedly accepted native Pokemon"
rescue NoMethodError=>error
  raise unless error.name==:shiny
end
raise "native non-shiny loan was rejected" unless eval(ARGV.fetch(0))
loan.shiny=true
raise "native shiny loan was incorrectly accepted" if eval(ARGV.fetch(0))
"""
        source=chr(10).join(("class Pokemon",writer,getter,"end",demo))
        result=subprocess.run([os.environ["KALOS_RUBY_BIN"],"--disable-gems","-",exact_check],
                              input=source,text=True,capture_output=True,check=False)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
