"""Native Windows Shalour Korrina stock baseline: source contracts and full scratch composition."""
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

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"qa"/p) for p in ("kalos_shalour_korrina_windows","kalos_r10_windows","kalos_fossil_windows","kalos_shalour_tower_windows")]
import shalour_korrina_case as c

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




class WindowsShalourKorrina(unittest.TestCase):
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
        witness=c.read(ROOT,"qa/kalos_shalour_korrina_windows/check_shalour_korrina.rb")
        self.assertIn(c.PROOF.encode(),witness)
        self.assertIn(b"flags[BlueKalosReflection::R11_DUO_WON]=true",witness)
        self.assertNotIn(b'BlueRegions.award(state,"KALOS","RUMBLE")',witness)
        self.assertIn(b'stock_move==:ROCKSMASH',witness)
        workflow=c.read(ROOT,".github/workflows/kalos-shalour-korrina-windows-standalone.yml")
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
            self.assertEqual(len(after)-len(before),2)
            self.assertEqual({idx:after[idx] for idx in before},before)
            old_palettes=c.loads(c.read(stock,"Data/Tilesets.rxdata"))
            new_palettes=c.loads(c.read(game,"Data/Tilesets.rxdata"))
            self.assertEqual(len(new_palettes)-len(old_palettes),2)
            self.assertEqual(new_palettes[:len(old_palettes)],old_palettes)
            self.assertEqual([t.attrs["@id"] for t in new_palettes[-2:]],list(range(len(old_palettes),len(old_palettes)+2)))
            steps=(game/"Data/shalour-korrina-windows-steps.txt").read_text().splitlines()
            self.assertEqual(Counter(x.split(",")[0] for x in steps),{"W":78,"F":1,"T":2,"N":1,"D":1,"R":1})
            ids={k:int(v) for k,v in (s.split(",") for s in (game/"Data/shalour-korrina-windows-ids.txt").read_text().splitlines())}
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
local={"shalour_korrina_won"=>true}
2.times do
  raise "wrong item accepted" if source.claim_tm(local)
  raise "wrong rejection message" unless source.message=="A MT de Power-Up Punch ainda não está disponível nesta edição."
  raise "stock refusal recorded a false reward" unless local=={"shalour_korrina_won"=>true}
end
"""
        result=subprocess.run([os.environ["KALOS_RUBY_BIN"],"--disable-gems","-",str(source)],
                              input=probe,text=True,capture_output=True,check=False)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
