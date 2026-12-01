"""Windows-only source proof. Local tests do not run Game.exe."""
import importlib.util
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from hashlib import sha256
import zlib

ROOT=Path(__file__).resolve().parents[1]
S=ROOT/"qa/kalos_fossil_windows"
spec=importlib.util.spec_from_file_location("stock_win",S/"standalone.py")
w=importlib.util.module_from_spec(spec)
spec.loader.exec_module(w)


class StockWindowsFossil(unittest.TestCase):
    def test_sparse_checkout_contains_exact_runtime_inputs(self):
        # Always run this preflight, even when no stock executable/assets
        # have been acquired yet. Authored base shapes are read here.
        data=w.opening_layouts(route_seven=True,connecting=True,ambrette=True,glittering=True)
        self.assertTrue(set(w.SCOPE)<=set(data))
        for filename in w.RUNTIME:
            source=w.read(ROOT,f"scripts/regions/{filename}")
            self.assertIn(b"module BlueKalos",source)
        self.assertIn(b"module BlueRegions",w.read(ROOT,w.REGIONS_RUBY))
        regional=w.region_data(ROOT)
        self.assertIn(b"module BlueRegionData",regional)
        self.assertIn(b"DECADES_VERIFIED = false",regional)
        self.assertIn(b'"KALOS"=>',regional)
        for ref in ("windows_sources.json","check_fossil.rb","launch.py"):
            self.assertTrue(w.read(S,ref))
        for a,b in w.EDGES:
            self.assertIn(b,data[a]["links"])

    def test_quarantined_aliases_and_exact_itinerary_edges(self):
        index={1:None,2:None}
        names=("Map001.rxdata","Map002.rxdata","Map003.rxdata")
        a=w.aliases(index,names)
        self.assertEqual(set(a),set(w.SCOPE))
        self.assertEqual(len(set(a.values())),6)
        self.assertFalse(set(a.values())&{1,2,3})
        with self.assertRaisesRegex(ValueError,"indexed map missing"):
            w.aliases(index,names[1:])
        self.assertEqual(len(w.EDGES),8)
        self.assertTrue(all((y,x) in w.EDGES for x,y in w.EDGES))

    def test_patches_only_exact_native_entry_point(self):
        prior=[[2,b"unrelated",zlib.compress(b"not a script we edit")],
               [100,b"Main",zlib.compress(b"Game.initialize\r\n    Game.set_up_system\r\nputs 'other code'\r\n")]]
        patched=w.loads(w.patch_scripts(w.serialize(prior)))
        self.assertEqual(prior[0],patched[0])
        self.assertEqual(patched[1][0:2],[100,b"Main"])
        body=zlib.decompress(patched[1][2])
        self.assertIn(b'Game.set_up_system\r\n    begin',body)
        self.assertIn(b'fossil-windows-qa.rb',body)
        self.assertIn(b"puts 'other code'\r\n",body)
        prior[1][2]=zlib.compress(b"wrong prior source")
        with self.assertRaisesRegex(ValueError,"entry point changed"):
            w.patch_scripts(w.serialize(prior))

    def test_only_canonical_stock_configuration_blobs_can_replace_exact_worktree_crlf(self):
        with TemporaryDirectory() as box:
            p=Path(box)
            git=lambda *args: subprocess.check_output(["git","-C",box,*args],stderr=subprocess.STDOUT)
            git("init","-q")
            git("config","core.autocrlf","false")
            git("config","core.eol","lf")
            (p/".gitattributes").write_bytes(b"* text=auto\n")
            original={name:b"first exact line\nsecond exact line\n" for name in w.CANONICAL_TEXT}
            for name,raw in original.items():
                (p/name).write_bytes(raw)
            git("add","--all")
            git("-c","user.email=fixture@example.invalid","-c","user.name=Fixture","commit","-qm","base")
            rev=git("rev-parse","HEAD").decode("ascii").strip()
            pins={name:w.git_blob(raw) for name,raw in original.items()}
            for name,raw in original.items():
                (p/name).write_bytes(raw.replace(b"\n",b"\r\n"))
            w.canonical_configs(p,rev,pins)
            self.assertEqual({name:(p/name).read_bytes() for name in original},original)
            with self.assertRaisesRegex(ValueError,"not the pinned commit"):
                w.canonical_configs(p,"0"*40,pins)
            with self.assertRaisesRegex(ValueError,"Pinned Git tree entry mismatch"):
                w.canonical_configs(p,rev,pins|{"Game.ini":"0"*40})
            (p/"Game.ini").write_bytes(original["Game.ini"].replace(b"\n",b"\r\n"))
            (p/"mkxp.json").write_bytes(b"unexpected contents")
            with self.assertRaisesRegex(ValueError,"neither canonical nor its exact CRLF"):
                w.canonical_configs(p,rev,pins)
            self.assertIn(b"\r\n",(p/"Game.ini").read_bytes())
            self.assertEqual((p/"mkxp.json").read_bytes(),b"unexpected contents")

    @unittest.skipUnless(os.getenv("KALOS_EXACT_WINDOWS_AUTHOR") and os.getenv("KALOS_EXACT_WINDOWS_STOCK"),"optional known original inputs")
    def test_with_exact_original_terrain_assets(self):
        source=Path(os.environ["KALOS_EXACT_WINDOWS_AUTHOR"])
        base=Path(os.environ["KALOS_EXACT_WINDOWS_STOCK"])
        for path,n in w.HEX.items():
            self.assertEqual(sha256(w.read(base,path)).hexdigest(),n)
        stock=w.loads(w.read(base,"Data/Tilesets.rxdata"))
        sheets,graphics,packed=w.palettes(source,stock)
        self.assertEqual(w.loads(packed)[:len(stock)],stock)
        self.assertEqual(len(w.loads(packed)),len(stock)+3)
        self.assertTrue(all(Path(n).name.startswith("QA_Kalos_Win_") for n in graphics))
        index=w.loads(w.read(base,"Data/MapInfos.rxdata"))
        reserved=w.compiled_map_refs(base)
        ids=w.aliases(index,[p.name for p in (base/"Data").iterdir()],reserved)
        self.assertFalse(set(ids.values()) & reserved)
        self.assertIn(2,reserved) # stock encounter-only alias, not in MapInfos
        maps,rows=w.geometry(source,sheets,ids)
        self.assertEqual(len(maps),6)
        self.assertEqual(w.Counter(r[0] for r in rows),{"W":153,"T":5,"R":1,"X":1,"D":1,"L":1,"S":1})
        self.assertEqual([t[6] for t in rows if t[0]=="T"],[ids[k] for k in w.TRANSFERS])
        self.assertEqual([r[4] for r in rows if r[0] in "RXDLS"],[803,803,701,701,701])
        check_lab=w.loads(maps[f"Map{ids[w.LAB]:03}.rxdata"])
        e=check_lab.attrs["@events"][1]
        self.assertEqual((e.attrs["@x"],e.attrs["@y"]),(8,12))
        self.assertEqual(zlib.decompress(w.loads(w.patch_scripts(w.read(base,"Data/Scripts.rxdata")))[-1][-1]).count(b"fossil-windows-qa.rb"),1)
