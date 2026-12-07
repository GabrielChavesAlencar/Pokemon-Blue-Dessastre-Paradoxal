"""Disposable Linux fixture only: no capture from an engine or real profile."""
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
import zlib

from qa.mapid_lab.android_integrated_compile_boundary import render
from qa.mapid_lab import android_integrated_compile_receipt as cr
from scripts.android.early_input import EARLY_BOOTSTRAP
from scripts.mapid_windows.physical_prologue_package import PHYSICAL_SEAMS
from scripts.regions.stage import serialize
from server.ruby_marshal import RubyObject

BASE = sorted(set(range(1, 183)) | set(range(1000, 1074)) | set(range(2000, 2211)) |
              set(range(3000, 3144)) | set(range(4000, 4007)) | set(range(5000, 5165)) |
              set(range(9001, 9208)))
ALL_IDS = sorted(set(BASE) | {1074})
NONCE = "0123456789abcdef" * 2


class CompileReceipt(unittest.TestCase):
    def setUp(self):
        workspace = tempfile.TemporaryDirectory(prefix="receipt-shape-only-")
        self.addCleanup(workspace.cleanup)
        self.space = Path(workspace.name).resolve()
        self.root = self.space / (cr.PREFIX + NONCE)
        self.root.mkdir()
        self.files = {path: ("fixture:" + path).encode() for path in cr.PRIMARY}
        self.plugin_bindings = {}
        self.scripts = []
        for key, script in cr.BINDINGS.items():
            name = "Fixture Android" if key == "mobile" else "Fixture Regional"
            rel = "Plugins/Fixture QA/" + script
            text = ("# synthetic " + script + "\r\nnil\r\n").encode()
            self.files[rel] = text
            self.scripts.append((name, script, text))
            self.plugin_bindings[key] = {"plugin": name, "source": rel}

        info = {mid: RubyObject("RPG::MapInfo", {"@name": f"fixture {mid}".encode(), "@parent_id": 0})
                for mid in ALL_IDS}
        info[1074] = RubyObject("RPG::MapInfo", {"@name": b"BlueLab_johto_Elm Laboratory", "@parent_id": 1002})
        self.files[cr.INDEX] = serialize(info)
        for mid in ALL_IDS:
            self.files["Data/" + cr.map_file(mid)] = self.map_bytes(mid)
        for mid in cr.KALOS_OPENING:
            self.files[cr.OVERLAY + cr.map_file(mid)] = self.map_bytes(mid, 4)

        self.source = {"schema": 1, "channel": cr.CHANNEL, "revision": "a"*40,
                       "baseline_ids": BASE, "files": {p: cr.record(b) for p, b in self.files.items()},
                       "plugin_bindings": self.plugin_bindings}
        for name, raw in self.files.items():
            self.put(name, raw)
        self.put(cr.SOURCE, cr.canonical_json(self.source))
        scope = cr.record(cr.canonical_json(self.source))["sha256"]
        startup = b"    PluginManager.runPlugins\n    Compiler.main\n    Game.set_up_system\n"
        plain = serialize([[1, b"Input", zlib.compress((EARLY_BOOTSTRAP + "# fixture\n").encode())],
                           [2, b"Main", zlib.compress(startup)]])
        compiler, request, dirname = render(plain, ALL_IDS, scope, NONCE)
        self.assertEqual(dirname, self.root.name)
        self.owner = {"schema": 1, "channel": cr.CHANNEL, "nonce": NONCE, "scope_digest": scope,
                      "compiler": cr.record(compiler),
                      "before_outputs": {p: cr.record(b"old fixture " + p.encode()) for p in cr.COMPILED_OUTPUTS}}
        self.put(cr.OWNER, cr.canonical_json(self.owner))
        self.put(cr.ARCHIVE, compiler)
        self.put(cr.REQUEST, request)
        self.put(cr.STAGE, b"geography")
        self.put(cr.RECEIPT, request + b",42,2,2,1,20")
        for mid in cr.KALOS_OPENING:
            self.put("Data/" + cr.map_file(mid), self.files[cr.OVERLAY + cr.map_file(mid)])

        watched = sorted((set(range(9001, 9185)) | set(range(1, 183)) |
                          {1002, 1074, 2000, 2004, 3000, 4002}))
        self.assertEqual(len(watched), 372)
        self.metadata = {mid: RubyObject("GameData::MapMetadata", {"@id": mid}) for mid in watched}
        self.metadata[1074].attrs.update({"@real_name": b"Elm Laboratory", "@outdoor_map": False})
        self.edges = [[a, b.encode(), c, d, e.encode(), f] for a,b,c,d,e,f in PHYSICAL_SEAMS]
        self.edges += [[9001+i, b"E", 0, 9002+i, b"W", 0] for i in range(107)]
        groups = {}
        for name, script, text in self.scripts:
            groups.setdefault(name, []).append([script.encode(), zlib.compress(text.replace(b"\r\n", b"\n"))])
        self.cache = [[name.encode(), b"1", rows] for name, rows in groups.items()]
        self.artifacts = {cr.CACHE: serialize(self.cache),
                          cr.METADATA: serialize(self.metadata, {"GameData::MapMetadata"}),
                          cr.CONNECTIONS: serialize(self.edges)}
        self.make_output()
        self.save = "MapID-Android-Saves/Game.rxdata"
        self.put(self.save, b"disposable save sentinel only")

    @staticmethod
    def map_bytes(mid, tileset=3):
        return serialize(RubyObject("RPG::Map", {"@width": 2, "@height": 2,
                         "@tileset_id": tileset, "@events": {}, "@data": mid}))

    def put(self, name, raw):
        p = self.root / name
        p.parent.mkdir(exist_ok=True, parents=True)
        p.write_bytes(raw)

    def make_output(self):
        self.output = {"schema": 1, "nonce": NONCE, "scope_digest": self.owner["scope_digest"],
                       "counts": list(cr.COUNTS), "files": {p: cr.record(b) for p, b in self.artifacts.items()}}
        for p, b in self.artifacts.items():
            self.put(p, b)
        self.put(cr.OUTPUT, cr.canonical_json(self.output))

    def check(self, **expected):
        return cr.verify_compile_receipt(self.root, expected.get("source", self.source),
                                         expected.get("owner", self.owner), expected.get("output", self.output))

    def inventory(self):
        return {p.relative_to(self.root).as_posix(): (p.stat().st_ino, p.stat().st_mtime_ns, p.read_bytes())
                for p in self.root.rglob("*") if p.is_file()}

    def test_valid_fixture_is_not_a_native_or_installation_pass(self):
        before = self.inventory()
        checked = self.check()
        self.assertEqual((checked["map_count"], checked["compiled_connections"]), (991, 110))
        self.assertTrue(checked["compiler_receipt_structure_valid"])
        self.assertFalse(checked["verifies_native_play"] or checked["verifies_engine_provenance"]
                         or checked["installable"] or checked["title_enabled"])
        self.assertEqual(self.inventory(), before)
        self.assertEqual((self.root / self.save).read_bytes(), b"disposable save sentinel only")

    def test_exact_current_request_and_absent_engine_request(self):
        for path in (cr.ENGINE_REQUEST, cr.ERROR):
            self.put(path, b"")
            with self.assertRaisesRegex(ValueError, "unfinished compile marker"):
                self.check()
            (self.root/path).unlink()
        self.put(cr.REQUEST, b"previous request from another owned nonce")
        with self.assertRaisesRegex(ValueError, "attested file"):
            self.check()

    def test_postcompile_output_is_not_its_preflight_copy(self):
        owner = deepcopy(self.owner)
        owner["before_outputs"][cr.CACHE] = deepcopy(self.output["files"][cr.CACHE])
        with self.assertRaisesRegex(ValueError, "source preimage"):
            self.check(owner=owner)

    def test_attested_output_and_plain_receipt_not_interchangeable(self):
        output = deepcopy(self.output)
        output["counts"][-1] = 19
        with self.assertRaisesRegex(ValueError, "compiler counts"):
            self.check(output=output)
        self.put(cr.RECEIPT, (self.root/cr.RECEIPT).read_bytes() + b"\n")
        with self.assertRaisesRegex(ValueError, "attested file"):
            self.check()

    def test_output_bytes_must_match_independent_manifest(self):
        self.put(cr.CACHE, self.artifacts[cr.CACHE] + b"after receipt")
        with self.assertRaisesRegex(ValueError, "attested file"):
            self.check()
        self.put(cr.CACHE, self.artifacts[cr.CACHE])
        self.put(cr.OUTPUT, cr.canonical_json(dict(self.output, nonce="b"*32)))
        with self.assertRaisesRegex(ValueError, "attested file"):
            self.check()

    def test_valid_hash_cannot_replace_structural_geography(self):
        self.edges[0][2] += 1
        self.artifacts[cr.CONNECTIONS] = serialize(self.edges)
        self.make_output()
        with self.assertRaisesRegex(ValueError, "prologue seam"):
            self.check()

    def test_metadata_shape_even_if_digest_valid(self):
        self.metadata[9001].attrs["@id"] = 9002
        self.artifacts[cr.METADATA] = serialize(self.metadata, {"GameData::MapMetadata"})
        self.make_output()
        with self.assertRaisesRegex(ValueError, "unowned or incompatible"):
            self.check()

    def test_owner_source_plugin_match_not_name_only(self):
        self.cache[0][2][0][1] = zlib.compress(b"# wrong Mobile.rb contents")
        self.artifacts[cr.CACHE] = serialize(self.cache)
        self.make_output()
        with self.assertRaisesRegex(ValueError, "attested source: mobile"):
            self.check()

    def test_compiled_cache_rejects_malformed_zlib_and_short_entries(self):
        original = self.cache[0][2][0][1]
        for payload in (b"not compressed", original + b"tail"):
            self.cache[0][2][0][1] = payload
            self.artifacts[cr.CACHE] = serialize(self.cache)
            self.make_output()
            with self.assertRaisesRegex(ValueError, "zlib"):
                self.check()
        self.artifacts[cr.CACHE] = serialize([[b"name", b"v"]])
        self.make_output()
        with self.assertRaisesRegex(ValueError, "compiled plugin row"):
            self.check()

    def test_map_inventory_and_post_mount_map_hashes(self):
        alien = self.root / "Data/Map05000.rxdata"
        alien.write_bytes(b"alias map")
        with self.assertRaisesRegex(ValueError, "actual map archives"):
            self.check()
        alien.unlink()
        self.put("Data/Map5000.rxdata", self.files["Data/Map5000.rxdata"])
        with self.assertRaisesRegex(ValueError, "attested file"):
            self.check()

    def test_symlink_or_hardlink_to_an_outside_byte_equal_file(self):
        outside = self.space / "cache-copy"
        outside.write_bytes(self.artifacts[cr.CACHE])
        cache = self.root / cr.CACHE
        cache.unlink()
        cache.symlink_to(outside)
        with self.assertRaises(OSError):
            self.check()
        cache.unlink()
        __import__("os").link(outside, cache)
        with self.assertRaisesRegex(ValueError, "linked"):
            self.check()
        self.assertEqual(outside.read_bytes(), self.artifacts[cr.CACHE])

    def test_reject_preclaimed_save_or_future_slot_in_scope(self):
        alien = deepcopy(self.source)
        alien["files"][self.save] = cr.record(b"disposable sentinel")
        with self.assertRaisesRegex(ValueError, "protected asset"):
            self.check(source=alien)
        alien = deepcopy(self.source)
        alien["baseline_ids"][-1] = 8001
        alien["baseline_ids"].sort()
        with self.assertRaisesRegex(ValueError, "regional map ID ownership"):
            self.check(source=alien)
