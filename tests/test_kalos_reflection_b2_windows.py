"""Native Windows B1/deep chamber: source contracts and full scratch composition."""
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
sys.path[:0]=[str(ROOT/"qa"/p) for p in ("kalos_reflection_b2_windows","kalos_r10_windows","kalos_fossil_windows")]
import reflection_b2_case as c


class WindowsReflectionB2(unittest.TestCase):
    def test_exact_source_and_windows_scope(self):
        layout=c.w.opening_layouts(reflection_mode=True)
        for area,dest,point,standing in [(c.B1,c.B2,[27,20],[27,19]),(c.B2,c.B1,[20,18],[20,17])]:
            link=layout[area]["links"][dest]
            self.assertEqual((link["trigger"],link["standing"]),(point,standing))
        self.assertEqual(layout[c.B2]["landmarks"]["camara_giro"],c.DEEP)
        self.assertEqual(set(layout[c.B2]["links"]),{c.B1})
        raw=c.read(c.ROOT,f"scripts/regions/{c.ref.RUNTIME}")
        self.assertEqual(c.w.git_blob(raw),"bd8fe97c3f1d81bc6ed038aa08895576ec7f8982")
        for piece in (b'gyro_ball: [:TM74, :GYROBALL, "reflection_gyro_ball"]',
                      b'return false if local[claimed] == true',
                      b'return false unless pbReceiveItem(item_id)'):
            self.assertIn(piece,raw)
        witness=c.read(ROOT,"qa/kalos_reflection_b2_windows/check_reflection_b2.rb")
        self.assertIn(c.PROOF.encode(),witness)
        self.assertNotRegex(witness,rb'flags\[AWARD\]\s*=(?!=)')
        workflow=c.read(ROOT,".github/workflows/kalos-reflection-b2-windows-standalone.yml")
        self.assertNotRegex(workflow,rb"(?i)android|codex|upload-artifact|runs-on: self-hosted")
        self.assertIn(b"branches: [qa/kalos-fossil-windows-isolated]",workflow)
        self.assertIn(b"ff6091b23603b3298ad72a7584b02a51e1d01c0e",workflow)

    @unittest.skipUnless(os.getenv("KALOS_EXACT_WINDOWS_ITEM_DB"),"optional exact local stock items.dat")
    def test_exact_stock_tm74_gyro_ball_type(self):
        raw=Path(os.environ["KALOS_EXACT_WINDOWS_ITEM_DB"]).read_bytes()
        self.assertEqual(c.w.git_blob(raw),c.w.GIT_BLOBS["Data/items.dat"])
        tm=c.loads(raw)["TM74"].attrs
        self.assertEqual({key:tm[key] for key in ("@id","@move","@field_use","@consumable")},
                         {"@id":"TM74","@move":"GYROBALL","@field_use":5,"@consumable":True})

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
            self.assertEqual(len(after)-len(before),2)
            self.assertEqual({idx:after[idx] for idx in before},before)
            old_palettes=c.loads(c.read(stock,"Data/Tilesets.rxdata"))
            new_palettes=c.loads(c.read(game,"Data/Tilesets.rxdata"))
            self.assertEqual(len(new_palettes)-len(old_palettes),1)
            self.assertEqual(new_palettes[:len(old_palettes)],old_palettes)
            self.assertEqual(new_palettes[-1].attrs["@id"],len(old_palettes))
            steps=(game/"Data/reflection-b2-windows-steps.txt").read_text().splitlines()
            self.assertEqual(Counter(x.split(",")[0] for x in steps),{"W":90,"T":2,"N":1,"F":1,"R":1})
            ids={k:int(v) for k,v in (s.split(",") for s in (game/"Data/reflection-b2-windows-ids.txt").read_text().splitlines())}
            self.assertFalse(set(ids.values())&(set(before)|c.compiled_map_refs(stock)))
            b1,b2=(ids[symbol] for symbol in c.SCOPE)
            for idx,portal,expected,expected_events in [(b1,1,[[0,b2,20,17,8,0]],{1,1401,1402,1403,1404}),
                    (b2,1,[[0,b1,27,19,8,0]],{1,1401})]:
                evs=c.loads(c.read(game,f"Data/Map{idx:03d}.rxdata")).attrs["@events"]
                self.assertEqual(set(evs),expected_events)
                cmds=evs[portal].attrs["@pages"][0].attrs["@list"]
                encoded=[(e.attrs["@code"],e.attrs["@parameters"]) for e in cmds]
                self.assertEqual(encoded,[(201,expected[0]),(0,[])])
                if idx==b2:
                    script=evs[1401].attrs["@pages"][0].attrs["@list"][0].attrs
                    self.assertEqual(script["@parameters"],[b"BlueKalosReflection.reward(:gyro_ball)"])
            self.assertFalse((game/"Data/blue-kalos-reflection-ready.txt").exists())
            self.assertFalse((game/"PBS").exists())
            self.assertTrue(result.is_dir())


    @unittest.skipUnless(os.getenv("KALOS_EXACT_WINDOWS_STOCK") and os.getenv("KALOS_RUBY_BIN"),
        "optional exact original stock Ruby receipt routine")
    def test_stock_receive_bound_to_deep_chamber_emits_exact_two_messages_and_adds_once(self):
        stock=Path(os.environ["KALOS_EXACT_WINDOWS_STOCK"])
        scripts=c.loads(c.read(stock,"Data/Scripts.rxdata"))
        overworld,=[zlib.decompress(row[2]).decode("utf-8").replace("\r\n","\n")
                    for row in scripts if row[1]==b"Overworld"]
        native=re.search(r"(?ms)^def pbReceiveItem\(item, quantity = 1\)\n.*?^end$",overworld)
        self.assertIsNotNone(native)
        qa=ROOT/"qa/kalos_reflection_b2_windows/check_reflection_b2.rb"
        author=ROOT/"scripts/regions/KalosReflection.rb"
        demo=r'''
def _INTL(text,*values)
  text.gsub(/\{(\d+)\}/) { values.fetch($1.to_i-1).to_s }
end
module GameData
  module Item
    Template=Struct.new(:id,:pocket,:move,:portion_name,:portion_name_plural) do
      def is_key_item?; false; end
      def is_machine?; true; end
    end
    TM74=Template.new(:TM74,9,:GYROBALL,"TM74","TM74s")
    def self.get(id); raise "wrong item" unless id==:TM74; TM74; end
    def self.try_get(id); get(id); end
  end
  module Move
    def self.get(id)
      raise "wrong move" unless id==:GYROBALL
      Struct.new(:name).new("Gyro Ball")
    end
  end
end
module PokemonBag
  def self.pocket_names; Array.new(9,"Machines"); end
end
class Bag
  def initialize; @slots={}; end
  def add(item,amount); @slots[item.id]=quantity(item.id)+amount; true; end
  def quantity(id); @slots.fetch(id,0); end
end
$bag=Bag.new
load ARGV.fetch(0)
load ARGV.fetch(1)
source=BlueKalosReflection
def source.flags; @local ||= {}; end
def source.ready?; true; end
def source.pbMessage(value,*); (@messages||=[])<<value; end
def source.messages; @messages; end
real=source.method(:pbReceiveItem)
raise "stock method or bound receiver drift" unless real.owner==Object && real.receiver.equal?(source)
deliveries=[]
source.define_singleton_method(:pbReceiveItem) do |item,amount=1|
  result=real.call(item,amount)
  deliveries<<[item,amount,$bag.quantity(item),result]
  result
end
raise "author rejected native delivery" unless source.reward(:gyro_ball)
raise "expected stock receipt and pocket message" unless source.messages.length==2
KalosReflectionB2WindowsProof.check_deep_chamber_receipt(source.messages,deliveries,$bag.quantity(:TM74),
  source.flags["reflection_gyro_ball"])
raise "repeat activity altered reward state" if source.reward(:gyro_ball) || deliveries.length!=1 || source.messages.length!=2 ||
  $bag.quantity(:TM74)!=1
'''
        result=subprocess.run([os.environ["KALOS_RUBY_BIN"],"--disable-gems","-",str(qa),str(author)],
            input=native[0]+"\n"+demo,text=True,capture_output=True,check=False)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
