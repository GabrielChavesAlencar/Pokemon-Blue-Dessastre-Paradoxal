import hashlib
import json
import os
from pathlib import Path
import tempfile
from unittest import TestCase, mock
import zlib

from scripts.android import world_source_fast as fast, source_update as journal, kanto_surge_potion_preview as fix
from server import ruby_marshal as marshal

SYM = lambda b: b":" + marshal.integer(len(b)) + b
STR = lambda b: b'"' + marshal.integer(len(b)) + b
INT = lambda n: b"i" + marshal.integer(n)
LIST = lambda *v: b"[" + marshal.integer(len(v)) + b"".join(v)
HASH = lambda *v: b"{" + marshal.integer(len(v)//2) + b"".join(v)
OBJ = lambda name, *v: b"o" + SYM(name) + marshal.integer(len(v)//2) + b"".join(v)
PNG = b"\x89PNG\r\n\x1a\n"
ORIGINAL = b"# untouched source\n"
HEADER = b"\x04\x08"
OLD, NEW = PNG + b"engineer", PNG + b"leader"


def native_type(name):
    # Also include an unrelated ENGINEER to prove its identical name survives.
    k = fix.KEY.encode()
    def row(key, display):
        return OBJ(b"GameData::TrainerType", SYM(b"@id"), SYM(key), SYM(b"@real_name"), STR(display),
                   SYM(b"@gender"), INT(0), SYM(b"@base_money"), INT(48), SYM(b"@pbs_file_suffix"), STR(b"kanto"))
    return HEADER + HASH(SYM(k), row(k, name), SYM(b"ENGINEER"), row(b"ENGINEER", b"Engineer"))


def cache(economy):
    return HEADER + LIST(
        LIST(STR(b"Blue Battle Presentation and Story"), HASH(), LIST(
            LIST(STR(b"Economy.rb"), STR(zlib.compress(economy))),
            LIST(STR(b"Next.rb"), STR(zlib.compress(b"unchanged extra script")))
        ))
    )


class PreviewTests(TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve() / "Game"
        self.revision = fix.BASES[106]
        self.files = {
            fix.PORTRAIT: OLD, fix.NEW_PORTRAIT: NEW, fix.OLD_PORTRAIT: OLD,
            fix.PBS: b"[A]\r\nName = Other\r\n[" + fix.KEY.encode() +
                     b"]\r\nName = Engineer\r\nGender = Male\r\nBaseMoney = 48\r\n",
            fix.TRAINER_TYPES: native_type(b"Engineer"), fix.ECONOMY: ORIGINAL, fast.CACHE: cache(ORIGINAL),
            fast.KANTO: json.dumps({"schema": 1, "source": "Essentials FRLG 21.1",
                                   "content_stage": "K06_CELADON_SERVICES",
                                   "maps": {str(i): i for i in range(182)},
                                   "installed_sha256": {fix.PORTRAIT: fast.digest(OLD)}}).encode(),
            "Data/File G.rxdata": b"save untracked", "Game.exe": b"engine untouched",
            "Data/Map700.rxdata": b"map untouched",
            "Plugins/Auto Multi Save/Auto Multi Save.rb": b"stock immutable",
        }
        proof = json.loads(self.files[fast.KANTO])
        proof["installed_sha256"][fix.PBS] = fast.digest(self.files[fix.PBS])
        self.files[fast.KANTO] = json.dumps(proof).encode()
        order = sorted([fix.ECONOMY, "Plugins/Auto Multi Save/Auto Multi Save.rb"], key=Path)
        pf = hashlib.sha256(b"".join(name.encode() + self.files[name] for name in order)).hexdigest()
        self.files[fast.BUILD] = f"Compatibility: 2\nRevision: {self.revision}\nPlugins-SHA256: {pf}\n".encode()
        for f, raw in self.files.items():
            target = self.root / f
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
        self.marker = self.root / fix.MARKER
        self.info = {
            "schema": 1, "channel": "multiregion", "revision": self.revision,
            "source_update": {"mode": fix.MODE, "release": 106, "recipe_revision": self.revision},
            "files": {f: fast.row(raw) for f, raw in self.files.items()
                      if f not in ("Game.exe", "Data/File G.rxdata", order[0])},
            "immutable": {f: fast.row(self.files[f]) for f in ("Game.exe", order[0])},
        }
        self.marker.write_text(json.dumps(self.info))
        patch = mock.patch.multiple(fix, OLD_ECONOMY_SHA=fast.digest(ORIGINAL),
                                    NEW_ECONOMY_SHA=fast.digest(ORIGINAL + fix.POTION),
                                    OLD_PORTRAIT_SHA=fast.digest(OLD), NEW_PORTRAIT_SHA=fast.digest(NEW))
        patch.start()
        self.addCleanup(patch.stop)

    def run_fix(self, **flags):
        return fix.preview(self.root, fast, journal, marshal, **flags)

    def test_apply_and_undo_exact_delta(self):
        prior_receipt = self.marker.read_bytes()
        self.assertIn("Nada gravado", self.run_fix())
        self.assertEqual(self.marker.read_bytes(), prior_receipt)
        self.assertFalse((self.root / journal.UPDATE_LOCK).exists())
        for path, data in self.files.items():
            self.assertEqual((self.root / path).read_bytes(), data)
        self.assertIn("Prévia aplicada", self.run_fix(apply=True))
        self.assertEqual((self.root/fix.PORTRAIT).read_bytes(), NEW)
        self.assertIn(b"Name = Gym Leader\r\n", (self.root/fix.PBS).read_bytes())
        types = marshal.loads((self.root/fix.TRAINER_TYPES).read_bytes())
        self.assertEqual(types[fix.KEY].attrs["@real_name"], b"Gym Leader")
        self.assertEqual(types["ENGINEER"].attrs["@real_name"], b"Engineer")
        self.assertEqual(types[fix.KEY].attrs["@base_money"], 48)
        self.assertEqual((self.root/fix.ECONOMY).read_bytes(), ORIGINAL + fix.POTION)
        self.assertEqual(fast.inflate(fast.unique_script(fast.cache_table((self.root/fast.CACHE).read_bytes())[1],
                                                         b"Economy.rb")), ORIGINAL + fix.POTION)
        self.assertEqual((self.root/"Game.exe").read_bytes(), self.files["Game.exe"])
        self.assertEqual((self.root/"Data/Map700.rxdata").read_bytes(), self.files["Data/Map700.rxdata"])
        self.assertEqual((self.root/"Data/File G.rxdata").read_bytes(), self.files["Data/File G.rxdata"])
        self.assertEqual(json.loads(self.marker.read_bytes())["revision"], self.revision)
        self.assertIn("já aplicada", self.run_fix(apply=True))
        self.assertIn("removida", self.run_fix(undo=True))
        now = json.loads(self.marker.read_bytes())
        self.assertEqual(now["source_update"], self.info["source_update"])
        self.assertNotIn("kanto_test_preview", now)
        for path in self.files:
            self.assertEqual((self.root/path).read_bytes(), self.files[path])

    def test_refuses_unexpected_portrait_or_class_before_write(self):
        before = self.marker.read_bytes()
        (self.root/fix.PORTRAIT).write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "alterado"):
            self.run_fix(apply=True)
        self.assertEqual(self.marker.read_bytes(), before)
        self.assertFalse((self.root/journal.RECOVERY_FILE).exists())

    def test_rolls_back_failure(self):
        original = journal.atomic_file
        def fail_on_native(path, raw):
            if path == self.root/fix.TRAINER_TYPES:
                raise OSError("injected fault")
            return original(path, raw)
        before = self.marker.read_bytes()
        with mock.patch.object(journal, "atomic_file", side_effect=fail_on_native):
            with self.assertRaisesRegex(OSError, "injected"):
                self.run_fix(apply=True)
        self.assertEqual(self.marker.read_bytes(), before)
        for name, raw in self.files.items():
            self.assertEqual((self.root/name).read_bytes(), raw)

    def test_read_only_never_recovers_or_creates_lock(self):
        original = journal.atomic_file
        def stop(path, raw):
            if path == self.root/fix.TRAINER_TYPES:
                raise KeyboardInterrupt()
            return original(path, raw)
        with mock.patch.object(journal, "atomic_file", side_effect=stop):
            with self.assertRaises(KeyboardInterrupt):
                self.run_fix(apply=True)
        receipt = self.root/journal.RECOVERY_FILE
        pending = receipt.read_bytes()
        marker = self.marker.read_bytes()
        with self.assertRaisesRegex(ValueError, "interrompida"):
            self.run_fix()
        self.assertEqual(receipt.read_bytes(), pending)
        self.assertEqual(self.marker.read_bytes(), marker)
        self.assertIn("Prévia aplicada", self.run_fix(apply=True))
        self.assertFalse(receipt.exists())

class NativeStockTests(TestCase):
    def test_pinned_official_stock_inputs_using_actual_marshal(self):
        raw = os.environ.get("BLUE_SURGE_NATIVE_FIXTURE")
        if not raw:
            self.skipTest("Pinned official stock fixture not requested")
        root = Path(raw)
        def pinned(name, git_sha):
            payload = (root/name).read_bytes()
            got = hashlib.sha1(f"blob {len(payload)}\0".encode() + payload).hexdigest()
            self.assertEqual(got, git_sha)
            return payload

        import sys
        project = Path(fast.__file__).resolve().parents[2]
        sys.path[:0] = [str(project), str(project / "scripts/regions")]
        import install_kanto
        from pbs import read_blocks
        self.assertIn(Path(fix.PBS).name, install_kanto.PBS_NAMES)
        self.assertIn(Path(fix.PORTRAIT).name, install_kanto.PORTRAITS)
        self.assertEqual(install_kanto.TYPES["LEADER_SURGE"], "ENGINEER")
        self.assertEqual(fast.digest((root / "ENGINEER.png").read_bytes()), fix.OLD_PORTRAIT_SHA)
        self.assertEqual(fast.digest((root / "LEADER_Surge.png").read_bytes()), fix.NEW_PORTRAIT_SHA)
        blocks = read_blocks(root/"trainer_types.txt", {"ENGINEER", "LEADER_Surge"})
        actual = b"[" + fix.KEY.encode() + b"]\n" + "\n".join(blocks["ENGINEER"]).encode() + b"\n"
        written = fix.pbs_change(actual, b"Engineer", b"Gym Leader")
        self.assertEqual(written, actual.replace(b"Name = Engineer", b"Name = Gym Leader"))
        self.assertIn("Name = Gym Leader", blocks["LEADER_Surge"])

        types = pinned("trainer_types.dat", "f21d3c70fb87eb589048d04bb3acb0510166b28d")
        old_symbol = SYM(b"ENGINEER")
        self.assertEqual(types.count(old_symbol), 1)
        types = types.replace(old_symbol, SYM(fix.KEY.encode()))
        expected = marshal.loads(types)
        self.assertEqual(len(expected), 791)
        expected[fix.KEY].attrs["@real_name"] = b"Gym Leader"
        self.assertEqual(marshal.loads(fix.trainer_types_change(
            fast, marshal, types, b"Engineer", b"Gym Leader")), expected)
        stock = pinned("PluginScripts.rxdata", "b3d777e59e766b6008cc1944873b39ca82fc5c27")
        old = (project / "scripts/battle_polish/Economy.rb").read_bytes()
        new = (root/"Economy-fixed.rb").read_bytes()
        self.assertEqual(fast.digest(old), fix.OLD_ECONOMY_SHA)
        self.assertEqual(fast.digest(new), fix.NEW_ECONOMY_SHA)
        self.assertEqual(old + fix.POTION, new)
        r = fast.CacheReader(stock)
        self.assertEqual(r.take(1), b"[")
        n = r.count()
        addon = LIST(STR(b"Blue Battle Presentation and Story"), HASH(),
                     LIST(LIST(STR(b"Economy.rb"), STR(zlib.compress(old)))))
        packed = HEADER + b"[" + marshal.integer(n + 1) + stock[r.i:] + addon
        patched = fix.replace_economy(fast, marshal, packed, old, new)
        self.assertEqual(fast.cache_table(patched)[1][:-1], fast.cache_table(stock)[1])
        self.assertEqual(len(fast.cache_table(stock)[1]), 358)
