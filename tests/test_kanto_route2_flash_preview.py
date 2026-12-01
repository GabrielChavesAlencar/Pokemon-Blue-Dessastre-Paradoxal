import hashlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
from contextlib import redirect_stdout
from unittest import TestCase, mock
import zlib

from scripts.android import kanto_route2_flash_preview as flash, source_update as journal, world_source_fast as f
from server import ruby_marshal as m


def blob(data):
    return hashlib.sha1(("blob " + str(len(data))).encode() + b"\0" + data).hexdigest()


def sv(val):
    if isinstance(val, bytes):
        return b'"' + m.integer(len(val)) + val
    if isinstance(val, list):
        return b"[" + m.integer(len(val)) + b"".join(map(sv, val))
    if val == {}:
        return b"{\0"
    raise TypeError(val)


def write(root, name, data):
    file = root / name
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_bytes(data)


class RealNativeDeltaFixture(TestCase):
    def setUp(self):
        ref = os.environ.get("BLUE_ROUTE2_FIXTURE")
        if not ref:
            self.skipTest("Pinned native fixture not requested")
        self.ref = Path(ref)
        self.old_items = (self.ref/"decades-items.dat").read_bytes()
        self.assertEqual(blob(self.old_items), "a95f40c9ae7e7b6616d2b2de181946a4f46fa42c")
        self.stock = (self.ref/"native-Decades-PluginScripts.rxdata").read_bytes()
        self.assertEqual(blob(self.stock), "b3d777e59e766b6008cc1944873b39ca82fc5c27")

    def fixture(self, parent, official, previous_preview):
        game, recipe = parent/"Game-FlashQA", parent/"Recipe"
        regions = recipe/"scripts/regions"
        components = ("KantoPilot.rb", "KantoK04Field.rb", "KantoK05City.rb", "KantoK05Tower.rb",
                      "KantoK06CeladonServices.rb")
        for n in components:
            write(regions, n, (self.ref/("old-" + n)).read_bytes())
        data = [(regions/name).read_bytes() for name in components]
        installed_runtime = data[0] + b"".join(b"\n" + x.strip() + b"\n" for x in data[1:-1]) + b"\n" + data[-1]
        orig_policy = (self.ref/"old-RegionalPolicy.rb").read_bytes()
        economy = b"# prior Surge/Potion compiled code sentinel" if previous_preview else b"# ordinary Economy"
        gfx = b"portrait already updated" if previous_preview else b"stock image"
        compiled_stock = f.CacheReader(self.stock)
        self.assertEqual(compiled_stock.take(1), b"[")
        n = compiled_stock.count()
        addon = sv([
            [b"Blue Kanto Pilot", {}, [[b"KantoPilot.rb", zlib.compress(installed_runtime)]]],
            [b"Blue Battle Presentation and Story", {}, [
                [b"RegionalPolicy.rb", zlib.compress(orig_policy)], [b"Economy.rb", zlib.compress(economy)]
            ]]
        ])
        # Remove the standalone wrapper array so the real 358 stock scripts
        # and their original links are still part of the same root.
        cache = b"\x04\x08[" + m.integer(n + 2) + self.stock[compiled_stock.i:] + addon[2:]
        kept = {
            "Data/File G.rxdata": b"save sentinel",
            "Graphics/Trainers/BLUE_KANTO_LEADER_SURGE.png": gfx,
            "Data/Map201.rxdata": b"real maps out of scope",
            "Game.exe": b"binary untouched",
            "Plugins/Auto Multi Save/Auto Multi Save.rb": b"immutable",
            "Plugins/ZZZZ Blue Story and Presentation/Economy.rb": economy,
        }
        items_text = b"[HM05]\nFieldUse = HM\nMove = WATERFALL\n[TM70]\nMove = FLASH\n"
        pbs_text = b"[BIKEVOUCHER]\nName = Bike Voucher\n"
        files = {**kept, flash.ITEMS:self.old_items, flash.PBS:pbs_text, "PBS/items.txt":items_text,
                 f.RUNTIME:installed_runtime, flash.REGIONAL:orig_policy, f.CACHE:cache}
        revision = flash.BASES[official]
        build_hash = hashlib.sha256()
        for name, raw in sorted(files.items(), key=lambda kv: Path(kv[0])):
            if name.startswith("Plugins/"):
                build_hash.update(name.encode() + f.normalize(raw))
        files[f.BUILD] = ("Compatibility: 2\nRevision: " + revision + "\nPlugins-SHA256: "
                          + build_hash.hexdigest() + "\n").encode()
        pbr = {i:f.digest(files[i]) for i in (f.RUNTIME, flash.PBS)}
        files[f.KANTO] = json.dumps({"schema":1,"source":"Essentials FRLG 21.1","content_stage":"K06_CELADON_SERVICES",
                 "maps":{str(i):i+200 for i in range(182)}, "installed_sha256":pbr}).encode()
        for path, raw in files.items():
            write(game,path,raw)
        records = {"schema":1,"channel":"multiregion","revision":revision,
                   "source_update":{"mode":"pinned-world-sources","release":official,"recipe_revision":revision},
                   "files":{k:f.row(v) for k,v in files.items() if not k.startswith("Plugins/Auto ") and
                            k not in ("Game.exe", "Data/File G.rxdata")},
                   "immutable":{k:f.row(v) for k,v in files.items() if k.startswith("Plugins/Auto ") or k=="Game.exe"}}
        if previous_preview:
            records["kanto_test_preview"] = {"id":"kanto-surge-potion-v1","surge":"kept","potion":"kept"}
        write(game,flash.MARKER,json.dumps(records).encode())
        return game, recipe, files, records, kept

    def run_cli(self, game, recipe, *flags):
        argv = ["flash-preview", str(game), str(self.ref/"exact-KantoK04Field.rb"),
                str(self.ref/"exact-RegionalPolicy.rb"), *flags]
        with mock.patch.object(sys,"argv",argv), mock.patch.object(flash,"open_recipe",return_value=(recipe,f,journal,m)):
            with redirect_stdout(io.StringIO()) as buf:
                flash.main()
        return buf.getvalue()

    def test_real_native_no_writes_and_full_transaction_with_and_without_preview(self):
        for official, prior in ((106,False),(106,True),(113,False),(113,True)):
            with self.subTest(official=official, prior=prior), tempfile.TemporaryDirectory() as name:
                game,recipe,original,records,kept = self.fixture(Path(name).resolve(), official, prior)
                marker = (game/flash.MARKER).read_bytes()
                self.assertIn("Nenhum arquivo", self.run_cli(game, recipe))
                self.assertEqual(marker,(game/flash.MARKER).read_bytes())
                self.assertFalse((game/journal.UPDATE_LOCK).exists())
                self.assertTrue(all((game/name).read_bytes()==raw for name,raw in original.items()))
                self.assertIn("perfil isolado",self.run_cli(game,recipe,"--apply-isolated"))
                now=json.loads((game/flash.MARKER).read_bytes())
                self.assertEqual(now["source_update"],records["source_update"])
                self.assertEqual(now.get("kanto_test_preview"),records.get("kanto_test_preview"))
                self.assertEqual(now["kanto_flash_test_preview"]["source"],flash.SOURCE_FIX)
                self.assertTrue(all((game/name).read_bytes()==raw for name,raw in kept.items()))
                native=m.loads((game/flash.ITEMS).read_bytes())
                awarded=native.pop(flash.KEY)
                self.assertEqual(awarded.attrs["@move"],"FLASH")
                self.assertEqual(awarded.attrs["@field_use"],4)
                self.assertIs(awarded.attrs["@consumable"],False)
                self.assertEqual(native,m.loads(self.old_items))
                old=f.cache_table(original[f.CACHE])[1]
                new=f.cache_table((game/f.CACHE).read_bytes())[1]
                untouched=lambda xs:[entry for entry in xs if entry[1] not in (b"KantoPilot.rb",b"RegionalPolicy.rb")]
                self.assertEqual(untouched(new),untouched(old))
                self.assertIn("já instalada",self.run_cli(game,recipe,"--apply-isolated"))

    def test_refuses_collision_and_rolls_back_fault(self):
        for collision in (True, False):
            with tempfile.TemporaryDirectory() as name:
                game,recipe,original,_,_=self.fixture(Path(name).resolve(),113,True)
                before=(game/flash.MARKER).read_bytes()
                if collision:
                    write(game,"PBS/items_conflict.txt",flash.ITEM_SOURCE)
                    with self.assertRaisesRegex(ValueError,"definição"):
                        self.run_cli(game,recipe,"--apply-isolated")
                else:
                    real=journal.atomic_file
                    def bad(path, raw):
                        if path==game/f.CACHE:
                            raise OSError("fault test")
                        return real(path,raw)
                    with mock.patch.object(journal,"atomic_file",side_effect=bad),self.assertRaisesRegex(OSError,"fault"):
                        self.run_cli(game,recipe,"--apply-isolated")
                self.assertEqual((game/flash.MARKER).read_bytes(),before)
                self.assertTrue(all((game/name).read_bytes()==raw for name,raw in original.items()))
                self.assertFalse((game/journal.RECOVERY_FILE).exists())
