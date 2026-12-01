"""Native Windows Shalour/Tower Council: source contracts and full scratch composition."""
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


    @unittest.skipUnless(os.getenv("KALOS_EXACT_WINDOWS_STOCK") and os.getenv("KALOS_RUBY_BIN"),
        "optional actual stock battle-loop exception handler and local Ruby")
    def test_adapter_selects_active_foe_and_surfaces_stock_modal_failures(self):
        stock=Path(os.environ["KALOS_EXACT_WINDOWS_STOCK"])
        scripts=c.loads(c.read(stock,"Data/Scripts.rxdata"))
        debug,=[zlib.decompress(row[2]).decode("utf-8").replace("\r\n","\n")
                for row in scripts if row[1]==b"PBDebug"]
        actual=re.search(r"(?ms)^  def self.logonerr\n.+?(?=^  def self.flush)",debug)
        self.assertIsNotNone(actual)
        qa=ROOT/"qa/kalos_shalour_tower_windows/check_shalour_tower.rb"
        source=r"""
class << self
  attr_reader :notices
  def pbPrintException(error); (@notices||=[])<<error; end
end
module PBDebug
  def self.log(*); end
  def self.flush; end
  def self.pbPrintException(error); (@notices||=[])<<error; end
  def self.notices; @notices||=[]; end
end
"""
        demo=r"""
load ARGV.fetch(0)
probe=KalosShalourTowerWindowsProof
def probe.trace(x); (@lines ||= [])<<x; end
def probe.lines; @lines; end
Mon=Struct.new(:species,:hp) do
  def pbTypes(*); [:DARK]; end
end
Att=Struct.new(:id)
Combatant=Struct.new(:moves)
module GameData
  class Move
    def self.get(id)
      raise "wrong QA move id" unless id==:AURASPHERE
      Struct.new(:type).new(:FIGHTING)
    end
  end
end
module Effectiveness
  def self.calculate(attack,*defense)
    raise "wrong type target" unless attack==:FIGHTING && defense==[:DARK]
    @immune ? 0 : 2
  end
  def self.immune=(value); @immune=value; end
end
class NativeField
  attr_reader :battlers
  def initialize
    @battlers=[Combatant.new([Att.new(:CRUNCH),Att.new(:AURASPHERE),Att.new(:EARTHPOWER)])]
  end
  def allOtherSideBattlers(i); raise "wrong input scope" unless i==0; [Mon.new(:ABSOL,95)]; end
  def pbOwnedByPlayer?(i); i==0; end
end
scene=Object.new
scene.extend(probe::NativeInputs)
scene.instance_variable_set(:@battle,NativeField.new)
# Meowstic is first in living party but ABSOL is the actual active opponent.
scene.instance_variable_set(:@foes,[Mon.new(:MEOWSTIC,100),Mon.new(:ABSOL,95)])
scene.instance_variable_set(:@actions,0)
chosen=[]
raise "native present target not accepted" unless scene.pbFightMenu(0) { |slot| chosen<<slot; true }
raise "selected based on party position, or no native callback" unless chosen==[1]
raise "missing command registration trace" unless probe.lines.last=="TOWER_NATIVE_MOVE_REGISTERED"
Effectiveness.immune=true
begin
  scene.pbFightMenu(0) { raise "immune move registered" }
  raise "accepted an immune QA input"
rescue RuntimeError=>error
  raise unless error.message.include?("type-immune against active ABSOL")
end
PBDebug.singleton_class.prepend(probe::FaultWitness)
probe.instance_variable_set(:@mode,"W")
PBDebug.logonerr { raise "normal stock handling" }
raise "unrelated error policy changed" unless PBDebug.notices.map(&:message)==["normal stock handling"]
probe.instance_variable_set(:@mode,"F")
raise "success flow changed" unless PBDebug.logonerr { 7 }==7
begin
  PBDebug.logonerr { raise ArgumentError,"native test failure" }
  raise "native failure swallowed"
rescue probe::NativeBattleFault => error
  raise "native cause lost" unless error.cause.is_a?(ArgumentError) && error.cause.message=="native test failure"
end
raise "native modal fired during scoped QA" unless PBDebug.notices.length==1
"""
        result=subprocess.run([os.environ["KALOS_RUBY_BIN"],"--disable-gems","-",str(qa)],
            input=source+"\nmodule PBDebug\n"+actual[0]+"\nend\n"+demo,text=True,capture_output=True,check=False)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)


    @unittest.skipUnless(all(os.getenv(key) for key in ("KALOS_EXACT_WINDOWS_SPECIES_DB",
        "KALOS_EXACT_WINDOWS_MOVE_DB","KALOS_EXACT_WINDOWS_TYPE_DB")),
        "optional exact pinned Decades species/moves/types data")
    def test_original_meowstic_type_immunity_and_legal_physical_crunch(self):
        pins={
            "KALOS_EXACT_WINDOWS_SPECIES_DB":"ee2e2fe4380a1d07ae63d44aa03e4d40ea1c5f2d",
            "KALOS_EXACT_WINDOWS_MOVE_DB":"698261511dcc72b5403c39da2e9bea0d57d58ebc",
            "KALOS_EXACT_WINDOWS_TYPE_DB":"257465d84b9aecb0302b1d03c47e2a71a3b9036f",
        }
        records=[]
        for env,pin in pins.items():
            original=Path(os.environ[env]).read_bytes()
            self.assertEqual(c.w.git_blob(original),pin)
            records.append(c.loads(original))
        species,moves,types=records
        def multiplier(move,foe):
            attack=moves[move].attrs["@type"]
            result=1.0
            for form_type in species[foe].attrs["@types"]:
                target=types[form_type].attrs
                if attack in target["@immunities"]:
                    return 0.0
                if attack in target["@weaknesses"]:
                    result*=2
                elif attack in target["@resistances"]:
                    result/=2
            return result
        for foe in ("MEOWSTIC","MEOWSTIC_1"):
            self.assertEqual(species[foe].attrs["@types"],["NORMAL","PSYCHIC"])
            self.assertEqual(multiplier("SHADOWBALL",foe),0.0)
            self.assertEqual(multiplier("CRUNCH",foe),2.0)
        self.assertEqual(multiplier("AURASPHERE","ABSOL"),2.0)
        self.assertEqual(multiplier("EARTHPOWER","BRAIXEN"),2.0)
        self.assertEqual((moves["CRUNCH"].attrs["@type"],moves["CRUNCH"].attrs["@category"]),("DARK",0))
        self.assertTrue({"CRUNCH","AURASPHERE","EARTHPOWER"}<=set(species["MEWTWO"].attrs["@egg_moves"]))
