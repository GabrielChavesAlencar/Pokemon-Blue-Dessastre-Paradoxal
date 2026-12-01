"""Original Windows Korrina/Route 11 proof: structure and complete staging."""
from collections import Counter
import os
from pathlib import Path
import re
import shutil
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch
import unittest
import zlib

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"qa"/p) for p in ("kalos_korrina_windows","kalos_r10_windows","kalos_fossil_windows")]
import korrina_case as c


def catalog(game,full=False):
    pbs=game/"PBS"
    pbs.mkdir()
    species={"LUCARIO"}
    if full:
        species.update(p for _,_,_,party in c.geo.TRAINERS for p,_,_ in party)
        species.update(p for table in c.geo.GRASS.values() for _,p,_,_ in table)
    (pbs/"pokemon.txt").write_text("\n".join(f"[{name}]" for name in sorted(species)),encoding="utf8")
    (pbs/"moves.txt").write_text("\n".join(f"[{name}]" for name in c.geo.LUCARIO_MOVES.split(",")),encoding="utf8")
    return pbs


class WindowsKorrina(unittest.TestCase):
    def test_source_dependencies_policy_and_windows_workflow(self):
        layout=c.w.opening_layouts(geosenge=True)
        for area,dest,point,standing in [(c.TOWN,c.ROAD,[32,12],[31,12]),(c.ROAD,c.TOWN,[0,14],[1,14])]:
            link=layout[area]["links"][dest]
            self.assertEqual((link["trigger"],link["standing"]),(point,standing))
        self.assertEqual(c.geo.GATES[(c.TOWN,c.ROAD)],("r11","geosenge_korrina_won"))
        self.assertEqual(set(layout[c.ROAD]["links"]),{c.TOWN})
        runtime=c.read(c.ROOT,f"scripts/regions/{c.geo.RUNTIME}")
        self.assertEqual(c.w.git_blob(runtime),"6528a158b3c7c93ea28938c97da0d36f9d2b4eb4")
        self.assertIn(b'geo_open? && local["geosenge_korrina_won"] == true',runtime)
        self.assertIn(b"decision = TrainerBattle.start_core(kind, name, version)",runtime)
        self.assertIn(b"return false unless decision == 1 && flags.equal?(local)",runtime)
        witness=c.read(ROOT,"qa/kalos_korrina_windows/check_korrina.rb")
        self.assertIn(c.PROOF.encode(),witness)
        self.assertNotRegex(witness,rb'flags\["geosenge_korrina_won"\]\s*=(?!=)')
        workflow=c.read(ROOT,".github/workflows/kalos-korrina-windows-standalone.yml")
        self.assertNotRegex(workflow,rb"(?i)android|codex|upload-artifact|runs-on: self-hosted")
        self.assertIn(b"branches: [qa/kalos-fossil-windows-isolated]",workflow)
        self.assertIn(b"ff6091b23603b3298ad72a7584b02a51e1d01c0e",workflow)

    def test_exact_korrina_fragment_only_and_fails_closed(self):
        with TemporaryDirectory() as temp:
            stock=Path(temp)
            pbs=catalog(stock,full=True)
            partial=c.korrina_fragments(stock)
            all_authored=c.geo.fragments(stock,{"R10":1,"R11":2}) # byte comparison only.
            for name,raw in partial.items():
                expected=b"".join(b for b in re.split(rb"(?m)(?=^\[)",all_authored[name])
                                  if b.startswith(b"[BLUE_KALOS_KORRINA_ROUTE"))
                self.assertEqual(raw.rstrip(),expected.rstrip())
            self.assertEqual(tuple(partial),c.geo.PBS_NAMES[:2])
            self.assertEqual(partial[c.geo.PBS_NAMES[1]].count(b"Pokemon = LUCARIO,25"),2)
            (pbs/"trainer_types.txt").write_text("[BLUE_KALOS_KORRINA_ROUTE]\n",encoding="utf8")
            with self.assertRaisesRegex(ValueError,"already registered"):
                c.korrina_fragments(stock)
            (pbs/"trainer_types.txt").unlink()
            (pbs/"moves.txt").unlink()
            with self.assertRaisesRegex(ValueError,"moves"):
                c.korrina_fragments(stock)

    @unittest.skipUnless(os.getenv("KALOS_EXACT_WINDOWS_AUTHOR") and os.getenv("KALOS_EXACT_WINDOWS_STOCK"),
        "optional exact original local assets and stock MapInfos")
    def test_whole_stage_with_real_original_sources_and_original_maps_preserved(self):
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
            # Mock only unavailable host/acquisition/config preflight on Linux.
            # Process real stock data plus byte-verified FRLG donor as production QA would.
            with patch.object(c,"os",SimpleNamespace(name="nt",environ=env)), \
                 patch.object(c,"canonical_configs"),patch.object(c,"checked_stock"), \
                 patch.object(c,"extract",return_value=donor):
                c.stage(*map(Path,map(str,(game,archive,seven,unpack,result))))
            before=c.loads(c.read(stock,"Data/MapInfos.rxdata"))
            after=c.loads(c.read(game,"Data/MapInfos.rxdata"))
            self.assertEqual(len(after)-len(before),2)
            self.assertEqual({idx:after[idx] for idx in before},before)
            steps=(game/"Data/korrina-windows-steps.txt").read_text().splitlines()
            self.assertEqual(Counter(x.split(",")[0] for x in steps),{"W":116,"T":2,"D":1,"N":1,"F":1,"R":1,"S":1})
            ids={k:int(v) for k,v in (s.split(",") for s in (game/"Data/korrina-windows-ids.txt").read_text().splitlines())}
            self.assertFalse(set(ids.values())&(set(before)|c.compiled_map_refs(stock)))
            town,road=(ids[symbol] for symbol in c.SCOPE)
            for idx,portal,expected,expected_events in [(town,3,[[0,road,1,14,6,0]],{3,1301,1302}),
                    (road,1,[[0,town,31,12,4,0]],{1,1301,1302,1303})]:
                evs=c.loads(c.read(game,f"Data/Map{idx:03d}.rxdata")).attrs["@events"]
                self.assertEqual(set(evs),expected_events)
                cmds=evs[portal].attrs["@pages"][0].attrs["@list"]
                encoded=[(e.attrs["@code"],e.attrs["@parameters"]) for e in cmds]
                self.assertEqual([p for code,p in encoded if code==201],expected)
                if idx==town:
                    self.assertIn((111,[12,b"BlueKalosGeosenge.r11_open?"]),encoded)
                    self.assertIn((355,[b"BlueKalosGeosenge.r11_blocked"]),encoded)
            self.assertTrue((game/"PBS/trainers_kalos_geosenge.txt").is_file())
            self.assertFalse((game/"Data/blue-kalos-geosenge-ready.txt").exists())
            self.assertTrue(result.is_dir())
            before=c.loads(c.read(stock,"Data/Scripts.rxdata"))
            after=c.loads(c.read(game,"Data/Scripts.rxdata"))
            diff=[b for a,b in zip(before,after,strict=True) if a!=b]
            self.assertEqual(len(diff),1)
            self.assertEqual(diff[0][1],b"Main")
            self.assertIn(b'load "Data/korrina-windows-qa.rb"',zlib.decompress(diff[0][2]))
