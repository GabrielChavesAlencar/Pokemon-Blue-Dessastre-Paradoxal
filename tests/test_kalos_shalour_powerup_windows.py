"""Native Windows Shalour namespaced Power-Up Punch: source contracts and full scratch composition."""
from collections import Counter
import json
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
sys.path[:0]=[str(ROOT/"qa"/p) for p in ("kalos_shalour_powerup_windows","kalos_r10_windows","kalos_fossil_windows","kalos_shalour_tower_windows")]
import shalour_powerup_case as c

def catalog(game):
    pbs=game/"PBS"
    pbs.mkdir()
    catalogues={
        "pokemon":{p for _,_,team in c.gym.TRAINERS for p,_,_ in team}|{p for p,*_ in c.gym.LEADER_PARTY},
        "moves":{move for *_,row in c.gym.LEADER_PARTY for move in row.split(",")},
        "abilities":{mon[-2] for mon in c.gym.LEADER_PARTY},
    }
    for kind,entries in catalogues.items():
        (pbs/f"{kind}.txt").write_text(chr(10).join(f"[{value}]" for value in sorted(entries)),encoding="ascii")
    return pbs




class WindowsShalourPowerUp(unittest.TestCase):
    def test_exact_source_and_windows_scope(self):
        layout=c.w.opening_layouts(shalour_gym_mode=True)
        for area,dest,point,standing in [(c.RINK,c.ARENA,[14,2],[14,3]),
                (c.ARENA,c.RINK,[9,14],[9,13])]:
            link=layout[area]["links"][dest]
            self.assertEqual((link["trigger"],link["standing"]),(point,standing))
        self.assertEqual(c.gym.GATES[(c.RINK,c.ARENA)],("arena","four native Shalour Gym trainer victories"))
        raw=c.read(c.ROOT,f"scripts/regions/{c.gym.RUNTIME}")
        self.assertEqual(c.w.git_blob(raw),"04f532e3384387650b7a729b2da66aed8824d847")
        self.assertIn(b"wins(local) == TRAINERS.length",raw)
        witness=c.read(ROOT,"qa/kalos_shalour_powerup_windows/check_shalour_powerup.rb")
        self.assertIn(c.PROOF.encode(),witness)
        self.assertIn(b"flags[BlueKalosReflection::R11_DUO_WON]=true",witness)
        self.assertNotIn(b'BlueRegions.award(state,"KALOS","RUMBLE")',witness)
        self.assertIn(b'stock_move==:ROCKSMASH',witness)
        workflow=c.read(ROOT,".github/workflows/kalos-shalour-powerup-windows-standalone.yml")
        self.assertNotRegex(workflow,rb"(?i)android|codex|upload-artifact|runs-on: self-hosted")
        self.assertIn(b"branches: [qa/kalos-fossil-windows-isolated]",workflow)
        self.assertIn(b"ff6091b23603b3298ad72a7584b02a51e1d01c0e",workflow)

    @unittest.skipUnless(all(os.getenv(x) for x in ("KALOS_EXACT_WINDOWS_AUTHOR","KALOS_EXACT_WINDOWS_STOCK",
        "KALOS_EXACT_WINDOWS_ITEM_DB")),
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
            shutil.copyfile(os.environ["KALOS_EXACT_WINDOWS_ITEM_DB"],game/"Data/items.dat")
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
            self.assertEqual(len(after)-len(before),2)
            self.assertEqual({idx:after[idx] for idx in before},before)
            old_palettes=c.loads(c.read(stock,"Data/Tilesets.rxdata"))
            new_palettes=c.loads(c.read(game,"Data/Tilesets.rxdata"))
            self.assertEqual(len(new_palettes)-len(old_palettes),2)
            self.assertEqual(new_palettes[:len(old_palettes)],old_palettes)
            self.assertEqual([t.attrs["@id"] for t in new_palettes[-2:]],list(range(len(old_palettes),len(old_palettes)+2)))
            steps=(game/"Data/shalour-powerup-windows-steps.txt").read_text().splitlines()
            self.assertEqual(Counter(x.split(",")[0] for x in steps),{"W":78,"F":1,"T":2,"N":1,"D":1,"R":1})
            ids={k:int(v) for k,v in (s.split(",") for s in (game/"Data/shalour-powerup-windows-ids.txt").read_text().splitlines())}
            self.assertFalse(set(ids.values())&(set(before)|c.compiled_map_refs(stock)))
            rink,arena=(ids[symbol] for symbol in c.SCOPE)
            expected={
                rink:({2:[0,arena,9,13,8,0]},{2,1501,1502,1503,1504,1505},{2:b"arena"}),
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
            tags=c.read(game,"PBS/trainers_kalos_shalour.txt")
            self.assertEqual(tags.count(b"Pokemon = "),3)
            self.assertIn(b"[BLUE_KALOS_SHALOUR_LEADER,Korrina,0]",tags)
            self.assertNotIn(b"SHALOUR_SKATER",tags)
            self.assertFalse((game/"PBS/items_kalos_shalour.txt").exists())
            b=c.read(game,"Data/items.dat")
            self.assertEqual(c.w.git_blob(b),c.w.GIT_BLOBS["Data/items.dat"])
            manifest=json.loads((result/"protected.json").read_text("ascii"))
            self.assertEqual(len(manifest),208)
            self.assertEqual((result/"stock-tm98.sha256").read_text("ascii"),c.stock_tm98_digest(game))
            c.verify_protected(game,manifest)
            victim=next(path for path in manifest if path.endswith(".rxdata"))
            original=(game/victim).read_bytes()
            try:
                (game/victim).write_bytes(original+b"!")
                with self.assertRaisesRegex(ValueError,"Outside-QA protected file changed"):
                    c.verify_protected(game,manifest)
            finally:
                (game/victim).write_bytes(original)
            c.verify_protected(game,manifest)
            self.assertEqual(c.read(game,"Data/KalosShalourGym.rb"),
                             c.read(c.ROOT,f"scripts/regions/{c.gym.RUNTIME}"))
            self.assertIn(b"GameData::Item.try_get(:BLUE_KALOS_TM98_POWERUPPUNCH)",
                          c.read(game,"Data/shalour-powerup-claim-candidate.rb"))
            self.assertTrue(result.is_dir())

    def test_authored_leader_fragments_only_exact_bytes(self):
        with TemporaryDirectory() as temp:
            game=Path(temp)
            pbs=catalog(game)
            exact=c.gym.fragments(game)
            only=c.leader_fragments(game)
            for name,raw in only.items():
                original=b"".join(block for block in re.split(rb"(?m)(?=^\[)",exact[name])
                                  if block.startswith(b"[BLUE_KALOS_SHALOUR_LEADER"))
                self.assertEqual(raw,original)
            self.assertEqual(list(only),list(c.gym.PBS_NAMES[:2]))
            (pbs/"pokemon.txt").unlink()
            with self.assertRaisesRegex(ValueError,"espécies"):
                c.leader_fragments(game)

    @unittest.skipUnless(all(os.getenv(key) for key in ("KALOS_EXACT_WINDOWS_SPECIES_DB",
        "KALOS_EXACT_WINDOWS_MOVE_DB","KALOS_EXACT_WINDOWS_TYPE_DB")), "exact stock compiled data")
    def test_all_three_original_foes_have_legal_effective_move(self):
        pins={
            "KALOS_EXACT_WINDOWS_SPECIES_DB":"ee2e2fe4380a1d07ae63d44aa03e4d40ea1c5f2d",
            "KALOS_EXACT_WINDOWS_MOVE_DB":"698261511dcc72b5403c39da2e9bea0d57d58ebc",
            "KALOS_EXACT_WINDOWS_TYPE_DB":"257465d84b9aecb0302b1d03c47e2a71a3b9036f",
        }
        rows=[]
        for env,pin in pins.items():
            raw=Path(os.environ[env]).read_bytes()
            self.assertEqual(c.w.git_blob(raw),pin)
            rows.append(c.loads(raw))
        species,moves,types=rows
        for foe,_,_,_,_ in c.gym.LEADER_PARTY:
            atk="PSYSTRIKE"
            self.assertIn(atk,species["MEWTWO"].attrs["@egg_moves"])
            move_type=moves[atk].attrs["@type"]
            type_rows=[types[t].attrs for t in species[foe].attrs["@types"]]
            self.assertFalse(any(move_type in r["@immunities"] for r in type_rows))
            net=sum((move_type in r["@weaknesses"])-(move_type in r["@resistances"]) for r in type_rows)
            self.assertEqual(net,1,(foe,atk,net))
            self.assertEqual(moves[atk].attrs["@accuracy"],100)

    @unittest.skipUnless(os.getenv("KALOS_EXACT_WINDOWS_ITEM_DB"),"optional exact stock items.dat")
    def test_stock_wrong_tm98_and_no_power_up_punch_item(self):
        raw=Path(os.environ["KALOS_EXACT_WINDOWS_ITEM_DB"]).read_bytes()
        self.assertEqual(c.w.git_blob(raw),c.w.GIT_BLOBS["Data/items.dat"])
        items=c.loads(raw)
        self.assertEqual(items["TM98"].attrs["@move"],"ROCKSMASH")
        self.assertEqual(items["TM98"].attrs["@field_use"],5)
        self.assertFalse(any(item.attrs["@move"]=="POWERUPPUNCH" for item in items.values()))

    @unittest.skipUnless(os.getenv("KALOS_RUBY_BIN"),"optional original local Ruby claim-path regression")
    def test_exact_authored_claim_refuses_stock_wrong_item_without_mutation(self):
        source=c.ROOT/"scripts/regions/KalosShalourGym.rb"
        probe=r"""
def _INTL(text,*args); text; end
module GameData
  class Item
    class << self
      def try_get(id)
        raise "unexpected item key" unless id==:TM98
        Struct.new(:move).new(:ROCKSMASH)
      end
    end
  end
end
load ARGV.fetch(0)
source=BlueKalosShalourGym
def source.pbReceiveItem(*); raise "native wrong item handler called"; end
def source.pbMessage(message,*); @post=message; end
def source.message; @post; end
local={"shalour_powerup_won"=>true}
2.times do
  raise "wrong item accepted" if source.claim_tm(local)
  raise "wrong rejection message" unless source.message=="A MT de Power-Up Punch ainda não está disponível nesta edição."
  raise "stock refusal recorded a false reward" unless local=={"shalour_powerup_won"=>true}
end
"""
        result=subprocess.run([os.environ["KALOS_RUBY_BIN"],"--disable-gems","-",str(source)],
                              input=probe,text=True,capture_output=True,check=False)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)


    def test_candidate_two_occurrences_only_and_rejects_changed_source(self):
        original=c.read(c.ROOT,f"scripts/regions/{c.gym.RUNTIME}")
        method,=re.findall(rb"(?ms)^  def self\.claim_tm\(local\).*?^  end(?:\r?\n)",original)
        candidate=c.reward_retarget(original)
        self.assertIn(method.replace(b":TM98",b":"+c.ITEM_KEY.encode()),candidate)
        self.assertEqual(candidate.count(c.ITEM_KEY.encode()),2)
        self.assertNotIn(b"def self.korrina",candidate)
        with self.assertRaisesRegex(ValueError,"source|changed"):
            c.reward_retarget(original+b"# mismatch")

    @unittest.skipUnless(os.getenv("KALOS_EXACT_WINDOWS_STOCK") and os.getenv("KALOS_RUBY_BIN"),
        "optional exact original stock Item registry and receive routines in Ruby")
    def test_native_item_register_claim_scope_and_rollback(self):
        scripts=c.loads(c.read(Path(os.environ["KALOS_EXACT_WINDOWS_STOCK"]),"Data/Scripts.rxdata"))
        selected={name:zlib.decompress(body).decode("utf-8").replace("\r\n","\n")
                  for _,name,body in scripts if name in (b"GameData",b"Item",b"Overworld")}
        native=re.search(r"(?ms)^def pbReceiveItem\(item, quantity = 1\)\n.*?^end$",selected[b"Overworld"])
        self.assertIsNotNone(native)
        original=c.ROOT/"scripts/regions/KalosShalourGym.rb"
        helper=ROOT/"qa/kalos_shalour_powerup_windows/powerup_item_qa.rb"
        pre=r"""
def validate(*); end
def _INTL(text,*values); text.gsub(/\{(\d+)\}/) { values.fetch($1.to_i-1).to_s }; end
def pbGetMessageFromHash(_type,key); key; end
module MessageTypes
  ITEM_NAMES=:names
end
"""
        run=r"""
ARGV.first(2).each { |path| load path }
module GameData
  class Move
    def self.exists?(id); id==:POWERUPPUNCH; end
    def self.get(id)
      raise "wrong native move" unless exists?(id)
      Struct.new(:name).new("Power-Up Punch")
    end
  end
end
module PokemonBag
  def self.pocket_names; Array.new(9,"Machines"); end
end
class FixtureBag
  def initialize; @items={}; end
  def add(item,amount); @items[item.id]=amount+quantity(item.id); true; end
  def quantity(id); @items.fetch(id,0); end
  def remove(id,amount); @items.delete(id)==amount; end
end
source=BlueKalosShalourGym
source.singleton_class.attr_accessor :messages
source.messages=[]
def source.pbMessage(text,*); messages<<text; end
def source.flags; @flags ||= {}; end
def source.arena_open?; true; end
def source.ready?; false; end
GameData::Item.register(id: :TM98, real_name: "TM98", pocket: 9, field_use: 5, move: :ROCKSMASH)
stock=Marshal.dump(GameData::Item::DATA)
$bag=FixtureBag.new
bag=Marshal.dump($bag)
item_module=KalosShalourPowerUpItemQA
item=item_module.install
key=item_module::ID
raise "new registry key not native" unless GameData::Item.get(key).equal?(item) && item.is_TR?
raise "shared stock registry changed" unless Marshal.dump(GameData::Item::DATA.reject { |k,_| k==key })==stock
begin
  item_module.install
  raise "collision was accepted"
rescue RuntimeError=>error
  raise unless error.message.include?("key collision")
end
original=source.method(:claim_tm)
load ARGV.fetch(2)
raise "candidate unexpectedly grants before challenge" if source.korrina || $bag.quantity(key)>0 || !source.flags.empty?
after={"shalour_korrina_won"=>true}
raise "method did not give one real native item" unless source.claim_tm(after) &&
  $bag.quantity(key)==1 && $bag.quantity(:TM98)==0 && after["shalour_tm98_received"]==true
raise "stock received dialogs missing" unless source.messages.size==2 && source.messages.first.include?("Power-Up Punch")
raise "repeat awarded another" if source.claim_tm(after) || $bag.quantity(key)!=1
raise "rollback bag failed" unless $bag.remove(key,1) && Marshal.dump($bag)==bag
item_module.rollback(item)
source.define_singleton_method(:claim_tm,original)
raise "rollback registry or callable changed" unless Marshal.dump(GameData::Item::DATA)==stock &&
  original.source_location==source.method(:claim_tm).source_location &&
  GameData::Item.get(:TM98).move==:ROCKSMASH && !GameData::Item.exists?(key)
fresh={"shalour_korrina_won"=>true}
raise "restored stock unexpectedly rewards" if source.claim_tm(fresh) || fresh.key?("shalour_tm98_received")
"""
        with TemporaryDirectory() as temp:
            candidate=Path(temp)/"candidate.rb"
            candidate.write_bytes(c.reward_retarget(original.read_bytes()))
            body=chr(10).join((pre,selected[b"GameData"],selected[b"Item"],native[0],run))
            result=subprocess.run([os.environ["KALOS_RUBY_BIN"],"--disable-gems","-",str(original),str(helper),
                                   str(candidate)],input=body,text=True,capture_output=True,check=False)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
