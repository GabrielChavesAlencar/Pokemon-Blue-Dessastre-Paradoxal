"""Bounded structure, authentic local donor, and non-production scope checks."""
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
sys.path[:0]=[str(ROOT/"qa"/p) for p in ("kalos_geosenge_windows","kalos_r10_windows","kalos_fossil_windows")]
import geosenge_case as c


class WindowsGeosenge(unittest.TestCase):
    def test_exact_source_dependencies_and_gate_policy(self):
        layout=c.w.opening_layouts(geosenge=True)
        for area,dest,point,standing in [(c.ROAD,c.TOWN,[17,0],[17,1]),(c.TOWN,c.ROAD,[15,22],[15,21])]:
            link=layout[area]["links"][dest]
            self.assertEqual((link["trigger"],link["standing"]),(point,standing))
        self.assertEqual(c.geo.GATES[(c.ROAD,c.TOWN)],("geo","three Route 10 Flare wins"))
        runtime=c.read(c.ROOT,f"scripts/regions/{c.geo.RUNTIME}")
        self.assertEqual(c.w.git_blob(runtime),"6528a158b3c7c93ea28938c97da0d36f9d2b4eb4")
        for declaration in (b"local && FLARE_KEYS.all? { |key| local[key] == true }",
                            b"decision = TrainerBattle.start_core(kind, name, version)",
                            b'return false unless decision == 1 && flags.equal?(local)'):
            self.assertIn(declaration,runtime)
        marker=c.read(ROOT,"qa/kalos_geosenge_windows/check_geosenge.rb")
        self.assertIn(c.PROOF.encode(),marker)
        self.assertNotRegex(marker,rb'flags\[.*r10_flare.*\]\s*=')
        workflow=c.read(ROOT,".github/workflows/kalos-geosenge-windows-standalone.yml")
        self.assertNotRegex(workflow,rb"(?i)android|codex|upload-artifact|runs-on: self-hosted")
        self.assertIn(b"branches: [qa/kalos-fossil-windows-isolated]",workflow)
        self.assertIn(b"ff6091b23603b3298ad72a7584b02a51e1d01c0e",workflow)

    def test_selected_exact_author_trainers_and_fail_closed_stock(self):
        with TemporaryDirectory() as temp:
            stock=Path(temp)
            pbs=stock/"PBS"
            pbs.mkdir()
            species={p for _,_,_,party in c.geo.TRAINERS for p,_,_ in party}|{"LUCARIO"}
            species.update(p for table in c.geo.GRASS.values() for _,p,_,_ in table)
            (pbs/"pokemon.txt").write_text("\n".join(f"[{name}]" for name in sorted(species)),encoding="utf8")
            (pbs/"moves.txt").write_text("\n".join(f"[{name}]" for name in c.geo.LUCARIO_MOVES.split(",")),encoding="utf8")
            fragments=c.flare_fragments(stock)
            all_authored=c.geo.fragments(stock,{c.ROAD:1,"R11":2}) # compare bytes only; no plate/map creation.
            for name,raw in fragments.items():
                expected=b"".join(b for b in re.split(rb"(?m)(?=^\[)",all_authored[name])
                                  if b.startswith(b"[BLUE_KALOS_R10_FLARE"))
                self.assertEqual(raw,expected)
            self.assertEqual(tuple(fragments),c.geo.PBS_NAMES[:2])
            (pbs/"trainer_types.txt").write_text("[BLUE_KALOS_R10_FLARE_M]\n",encoding="utf8")
            with self.assertRaisesRegex(ValueError,"already registered"):
                c.flare_fragments(stock)
            (pbs/"trainer_types.txt").unlink()
            (pbs/"pokemon.txt").write_text("[GOLBAT]\n",encoding="utf8")
            with self.assertRaisesRegex(ValueError,"species"):
                c.flare_fragments(stock)

    @unittest.skipUnless(os.getenv("KALOS_EXACT_WINDOWS_AUTHOR") and os.getenv("KALOS_EXACT_WINDOWS_STOCK"),
        "optional exact original local donor data, no live game")
    def test_native_map_bytes_gate_and_checked_return(self):
        donor=Path(os.environ["KALOS_EXACT_WINDOWS_AUTHOR"])
        stock=Path(os.environ["KALOS_EXACT_WINDOWS_STOCK"])
        data=stock/"Data"
        index=c.loads(c.read(stock,"Data/MapInfos.rxdata"))
        occupied=c.compiled_map_refs(stock)
        ids=c.aliases(index,[p.name for p in data.iterdir()],occupied)
        self.assertFalse(set(ids.values())&(set(index)|occupied))
        sheets,_,_=c.r.outside_palette(donor,c.loads(c.read(stock,"Data/Tilesets.rxdata")))
        maps,steps=c.geometry(sheets,ids)
        self.assertEqual(len(maps),2)
        self.assertEqual(Counter(x[0] for x in steps),{"W":108,"T":2,"D":1,"N":1,"F":3,"R":1,"S":1})
        road,town=(ids[symbol] for symbol in c.SCOPE)
        expected={road:{2,1001,1002,1003,1301,1302,1303},town:{2,1301,1302}}
        for id in (road,town):
            obj=c.loads(maps[f"Map{id:03d}.rxdata"])
            events=obj.attrs["@events"]
            self.assertEqual(set(events),expected[id])
            native_event=events[2].attrs
            commands=native_event["@pages"][0].attrs["@list"]
            encoded=[(e.attrs["@code"],e.attrs["@parameters"]) for e in commands]
            transfers=[p for code,p in encoded if code==201]
            self.assertEqual(transfers,[[0,town,15,21,8,0]] if id==road else [[0,road,17,1,2,0]])
            if id==road:
                self.assertIn((111,[12,b"BlueKalosGeosenge.geo_open?"]),encoded)
                self.assertIn((355,[b"BlueKalosGeosenge.geo_blocked"]),encoded)
        original=c.loads(c.read(stock,"Data/Scripts.rxdata"))
        changed=c.loads(c.patch_scripts(c.read(stock,"Data/Scripts.rxdata")))
        differences=[(before,after) for before,after in zip(original,changed,strict=True) if before!=after]
        self.assertEqual(len(differences),1)
        self.assertEqual(differences[0][0][1],b"Main")
        self.assertIn(b'load "Data/geosenge-windows-qa.rb"',zlib.decompress(differences[0][1][2]))

    @unittest.skipUnless(all(os.getenv(name) for name in ("KALOS_EXACT_WINDOWS_AUTHOR",
        "KALOS_EXACT_WINDOWS_STOCK","KALOS_EXACT_WINDOWS_BOULDER")),
        "optional original donor inputs for end-to-end composition")
    def test_real_stage_entrypoint_on_disposable_stock_copy(self):
        donor=Path(os.environ["KALOS_EXACT_WINDOWS_AUTHOR"])
        stock=Path(os.environ["KALOS_EXACT_WINDOWS_STOCK"])
        boulder=Path(os.environ["KALOS_EXACT_WINDOWS_BOULDER"])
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
            (game/"Graphics/Characters").mkdir(parents=True)
            (game/"Graphics/Tilesets").mkdir()
            (game/"Graphics/Autotiles").mkdir()
            (game/"PBS").mkdir()
            shutil.copyfile(boulder,game/f"Graphics/Characters/{c.r.BOULDER}.png")
            needed={species for typ,_,_,party in c.geo.TRAINERS
                    if typ.startswith("BLUE_KALOS_R10_FLARE_") for species,_,_ in party}
            (game/"PBS/pokemon.txt").write_text("\n".join(f"[{p}]" for p in sorted(needed)),encoding="ascii")
            (game/"mkxp.json").write_text('{\n}\n',encoding="ascii")
            env={"GITHUB_ACTIONS":"true","RUNNER_ENVIRONMENT":"github-hosted","RUNNER_TEMP":scratch}
            # Linux cannot run Windows source checkout/archive preflight. Bypass
            # just that boundary here, not alias selection, composition, writers,
            # or Git verification of exact author source and native boulder.
            with patch.object(c,"os",SimpleNamespace(name="nt",environ=env)), \
                 patch.object(c,"canonical_configs"),patch.object(c,"checked_stock"), \
                 patch.object(c,"extract",return_value=donor):
                args=map(str,(game,archive,seven,unpack,result))
                c.stage(*map(Path,args))
            before=c.loads(c.read(stock,"Data/MapInfos.rxdata"))
            after=c.loads(c.read(game,"Data/MapInfos.rxdata"))
            self.assertEqual(len(after)-len(before),2)
            self.assertEqual({idx:after[idx] for idx in before},before)
            self.assertEqual(len((game/"Data/geosenge-windows-steps.txt").read_text().splitlines()),117)
            self.assertTrue((game/"PBS/trainers_kalos_geosenge.txt").is_file())
            self.assertFalse((game/"Data/blue-kalos-geosenge-ready.txt").exists())
            self.assertTrue(result.is_dir())
