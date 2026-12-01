"""Bounded Reflection source, native maps, and complete staging."""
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

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"qa"/p) for p in ("kalos_reflection_entrance_windows","kalos_r10_windows",
                                       "kalos_fossil_windows","kalos_grant_windows")]
import reflection_entrance_case as c


def catalog(game):
    pbs=game/"PBS"
    pbs.mkdir()
    species={p for _,_,party in c.ref.TRAINERS for p,_,_ in party}
    species.update(x[1] for x in c.ref.CAVE_TABLE)
    (pbs/"pokemon.txt").write_text("\n".join(f"[{name}]" for name in sorted(species)),encoding="utf8")
    return pbs


class WindowsReflectionEntrance(unittest.TestCase):
    def test_actual_authored_geometry_and_runtime_policy(self):
        layout=c.w.opening_layouts(reflection_mode=True)
        for area,dest,point,standing in [(c.ROAD,c.CAVE,[30,9],[29,9]),(c.CAVE,c.ROAD,[3,22],[3,21])]:
            link=layout[area]["links"][dest]
            self.assertEqual((link["trigger"],link["standing"]),(point,standing))
        self.assertEqual(layout[c.CAVE]["landmarks"]["arco_do_eco"],c.ECHO_ARCH)
        raw=c.read(c.ROOT,f"scripts/regions/{c.ref.RUNTIME}")
        self.assertEqual(c.w.git_blob(raw),"bd8fe97c3f1d81bc6ed038aa08895576ec7f8982")
        for fragment in (b'player.able_pokemon_count >= 2',b'"double", "nopartner", "canlose", "cannotrun"',
                         b'outcome == 1 && r11_double_contact?',b'local[R11_DUO_WON] = true'):
            self.assertIn(fragment,raw)
        witness=c.read(ROOT,"qa/kalos_reflection_entrance_windows/check_reflection_entrance.rb")
        self.assertIn(c.PROOF.encode(),witness)
        self.assertNotRegex(witness,rb'flags\[won\]\s*=(?!=)')
        workflow=c.read(ROOT,".github/workflows/kalos-reflection-entrance-windows-standalone.yml")
        self.assertNotRegex(workflow,rb"(?i)android|codex|upload-artifact|runs-on: self-hosted")
        self.assertIn(b"branches: [qa/kalos-fossil-windows-isolated]",workflow)
        self.assertIn(b"ff6091b23603b3298ad72a7584b02a51e1d01c0e",workflow)

    def test_exact_duo_trainer_subset_and_fail_closed(self):
        with TemporaryDirectory() as temp:
            game=Path(temp)
            pbs=catalog(game)
            only=c.duo_fragments(game)
            all_authored=c.ref.fragments(game,{area:n for n,area in enumerate(c.ref.CAVE_AREAS,1)})
            for name,raw in only.items():
                exact=b"".join(b for b in re.split(rb"(?m)(?=^\[)",all_authored[name])
                                if b.startswith(b"[BLUE_KALOS_R11_BRAINS_BRAWN"))
                self.assertEqual(raw,exact)
            self.assertEqual(tuple(only),c.ref.PBS_NAMES[:2])
            self.assertIn(b"Pokemon = MACHOKE,28",only[c.ref.PBS_NAMES[1]])
            (pbs/"trainer_types.txt").write_text("[BLUE_KALOS_R11_BRAINS_BRAWN]\n",encoding="utf8")
            with self.assertRaisesRegex(ValueError,"already registered"):
                c.duo_fragments(game)
            (pbs/"trainer_types.txt").unlink()
            (pbs/"pokemon.txt").unlink()
            with self.assertRaisesRegex(ValueError,"species"):
                c.duo_fragments(game)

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
            steps=(game/"Data/reflection-entrance-windows-steps.txt").read_text().splitlines()
            self.assertEqual(Counter(x.split(",")[0] for x in steps),{"W":120,"T":2,"D":1,"N":1,"C":1,"F":1,"R":1,"A":1})
            ids={k:int(v) for k,v in (s.split(",") for s in (game/"Data/reflection-entrance-windows-ids.txt").read_text().splitlines())}
            self.assertFalse(set(ids.values())&(set(before)|c.compiled_map_refs(stock)))
            road,cave=(ids[symbol] for symbol in c.SCOPE)
            for idx,portal,expected,expected_events in [(road,2,[[0,cave,3,21,8,0]],{2,1301,1302,1303}),
                    (cave,1,[[0,road,29,9,4,0]],{1,1401,1402,1403,1404,1405})]:
                evs=c.loads(c.read(game,f"Data/Map{idx:03d}.rxdata")).attrs["@events"]
                self.assertEqual(set(evs),expected_events)
                cmds=evs[portal].attrs["@pages"][0].attrs["@list"]
                encoded=[(e.attrs["@code"],e.attrs["@parameters"]) for e in cmds]
                self.assertEqual([p for code,p in encoded if code==201],expected)
                if idx==road:
                    self.assertIn((111,[12,b"BlueKalosReflection.cave_open?"]),encoded)
                    self.assertIn((355,[b"BlueKalosReflection.cave_blocked"]),encoded)
                    sign=evs[1303].attrs["@pages"][0].attrs["@list"]
                    self.assertIn(b"BlueKalosReflection.route_sign",sign[0].attrs["@parameters"])
            self.assertTrue((game/"PBS/trainers_kalos_reflection.txt").is_file())
            self.assertFalse((game/"Data/blue-kalos-reflection-ready.txt").exists())
            self.assertTrue(result.is_dir())
