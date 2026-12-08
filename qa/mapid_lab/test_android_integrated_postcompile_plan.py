"""Synthetic fixture exercises the read-only plan and observed receipt boundary."""
import json
import os
from pathlib import Path
import unittest
import zlib

from qa.mapid_lab import android_integrated_compile_receipt as cr
from qa.mapid_lab import android_integrated_postcompile_plan as pp
from qa.mapid_lab import test_android_integrated_compile_receipt as fixture
from qa.mapid_lab.android_integrated_compile_boundary import render
from scripts.android.early_input import EARLY_BOOTSTRAP
from scripts.regions.stage import serialize


class PostcompilePlan(unittest.TestCase):
    def setUp(self, *, runtime=False):
        base = fixture.CompileReceipt()
        self.addCleanup(base.doCleanups)
        base.setUp()
        self.base = base
        self.target = base.space / pp.STABLE
        self.target.mkdir()
        self.stable_save = self.target / "Game.rxdata"
        self.stable_save.write_bytes(b"disposable stable save")
        self.temp_save = self.base.root / self.base.save
        self.excluded_link = self.base.root / "Data/Saves"
        self.excluded_link.symlink_to(self.target, target_is_directory=True)
        cfg = cr.canonical_json({"dataPathOrg": "Blue MapID", "dataPathApp": "Android Integrado"})
        base.source["files"]["mkxp.json"] = cr.record(cfg)
        base.put("mkxp.json", cfg)
        if runtime:
            self.add_synthetic_kanto_runtime()
        scope = cr.record(cr.canonical_json(base.source))["sha256"]
        self.startup = b"    PluginManager.runPlugins\n    Compiler.main\n    Game.set_up_system\n"
        self.original = self.make_archive(False)
        self.ordinary = self.make_archive(True)
        compiler, request, _ = render(self.ordinary, fixture.ALL_IDS, scope, fixture.NONCE)
        base.owner.update(scope_digest=scope, compiler=cr.record(compiler))
        base.put(cr.SOURCE, cr.canonical_json(base.source))
        base.put(cr.OWNER, cr.canonical_json(base.owner))
        base.put(cr.REQUEST, request)
        base.put(cr.ARCHIVE, compiler)
        base.put(cr.RECEIPT, request + b",42,2,2,1,20")
        base.make_output()
        stock = {"Audio/BGM/Fixture.ogg": b"synthetic audio", "Data/types.dat": b"stock types",
                 "PBS/trainers.txt": b"stock trainers", "Graphics/Tilesets/Fixture.png": b"fixture graphic"}
        for rel, raw in stock.items():
            base.put(rel, raw)
        self.transport = {**base.source["files"], **base.owner["before_outputs"],
                         cr.SOURCE: cr.record(cr.canonical_json(base.source)),
                         cr.OWNER: cr.record(cr.canonical_json(base.owner)),
                         cr.ARCHIVE: cr.record(compiler), cr.REQUEST: cr.record(request),
                         cr.ENGINE_REQUEST: cr.record(b"compile"),
                         **{rel: cr.record(raw) for rel, raw in stock.items()}}
        base.put(pp.HANDOFF, cr.canonical_json({"schema":1,"nonce":fixture.NONCE,"scope_digest":scope,
                 "transport_sha256":cr.record(cr.canonical_json(self.transport))["sha256"],
                 "file_count":len(self.transport)}))

    def add_synthetic_kanto_runtime(self):
        # Tests transport/custody; no authored graphics, locale or native game.
        base = self.base
        base.source["schema"] = cr.RUNTIME_SOURCE_SCHEMA
        maps = {str(mid): mid for mid in fixture.ALL_IDS if 1 <= mid <= 999}
        registry = ", ".join(f'"{k}"=>{v}' for k, v in maps.items())
        region = ('    return nil unless raw.match?(/"mapid_runtime": "BlueMapIDLabWindows-v1"/)\n'
                  '    return nil unless pairs.to_h.transform_values(&:to_i) == {' + registry + '}\n').encode()
        rows = {rel: ("synthetic runtime artifact " + rel).encode() for rel in cr.KANTO_RUNTIME}
        rows.update({cr.KANTO_INSTALL: cr.canonical_json(
            dict(schema=1, source="Essentials FRLG 21.1", lab_only=True,
                 content_stage="K06_CELADON_SERVICES_CI", mapid_runtime="BlueMapIDLabWindows-v1", maps=maps)),
            cr.KANTO_START: b"BLUE_KANTO_START_V1,KANTO,7,25,7\n",
            cr.KANTO_READY: b"BLUE_KANTO_READY_V1,182,7\n",
            base.source["plugin_bindings"]["region_start"]["source"]: region})
        for rel, raw in rows.items():
            base.put(rel, raw)
            base.source["files"][rel] = cr.record(raw)
        for _, _, scripts in base.cache:
            for pair in scripts:
                if pair[0] == b"RegionStart.rb":
                    pair[1] = zlib.compress(region)
        base.artifacts[cr.CACHE] = serialize(base.cache)

    def make_archive(self, patch, main=None):
        body = ("# exact private Input source\n").encode()
        if patch:
            body = EARLY_BOOTSTRAP.encode() + body
        return serialize([[1, b"Input", zlib.compress(body)],
                          [2, b"Main", zlib.compress(self.startup if main is None else main)]])

    def plan(self, **changes):
        target = changes.pop("target", self.target)
        opts = dict(expected_source=self.base.source, expected_owner=self.base.owner,
                    expected_transport=self.transport, expected_output=self.base.output,
                    hoenn_preimages={}, original_archive=self.original, ordinary_archive=self.ordinary)
        opts.update(changes)
        return pp.plan_postcompile(self.base.root, target, **opts)

    def snapshot(self):
        def fingerprint(p):
            return (p.stat().st_ino,p.stat().st_mtime_ns,p.read_bytes())
        return {p: fingerprint(p) for p in (self.stable_save, self.temp_save,
                                              self.base.root / cr.ARCHIVE,
                                              self.base.root / cr.REQUEST,
                                              self.base.root / pp.HANDOFF)}

    def test_plan_never_mutates_either_tree_or_uses_compile_archive(self):
        before = self.snapshot()
        result = self.plan()
        selected = result["files"]
        self.assertEqual(result["maps_indexed"], 991)
        self.assertTrue(result["plan_only"])
        for k in ("publishable","hoenn_start_authorized","native_gameplay_verified"):
            self.assertFalse(result[k])
        self.assertEqual(result["blockers"][0]["block"], "ANDROID_HOENN_PROVIDER_NATIVE_PROOF_REQUIRED")
        self.assertEqual(result["target"], str(self.target))
        self.assertEqual(selected[cr.ARCHIVE], {"origin":"private-ordinary-archive", **cr.record(self.ordinary)})
        self.assertNotEqual(selected[cr.ARCHIVE]["sha256"], self.base.owner["compiler"]["sha256"])
        self.assertEqual(selected[cr.CACHE]["sha256"], self.base.output["files"][cr.CACHE]["sha256"])
        self.assertEqual(selected["Data/Map5000.rxdata"]["sha256"], self.base.source["files"][cr.OVERLAY+"Map5000.rxdata"]["sha256"])
        for rel in (cr.SOURCE, cr.OWNER, cr.OUTPUT, cr.REQUEST, cr.STAGE, cr.RECEIPT, pp.HANDOFF,
                    "Data/blue-mapid-setup-compile.rb", cr.OVERLAY+"Map5000.rxdata"):
            self.assertNotIn(rel, selected)
            self.assertIn(rel, result["excluded_compiler_files"])
            self.assertTrue((self.base.root / rel).exists())
        self.assertNotIn(self.base.save, selected)
        self.assertNotIn("Data/Saves/Game.rxdata", selected)
        self.assertEqual(before, self.snapshot())

    def test_unknown_added_or_changed_compiler_paths_are_not_copied(self):
        path = "Data/new_unowned_compiler_output.dat"
        self.base.put(path, b"not attested")
        with self.assertRaisesRegex(ValueError, "unknown files from compiler"):
            self.plan()
        (self.base.root / path).unlink()
        self.base.put("Data/types.dat", b"unreviewed compiled rewrite")
        with self.assertRaisesRegex(ValueError, "attested file"):
            self.plan()

    def rebind_transport(self, path, raw):
        self.base.put(path, raw)
        self.transport[path] = cr.record(raw)
        self.base.put(pp.HANDOFF, cr.canonical_json({
            "schema": 1, "nonce": fixture.NONCE, "scope_digest": self.base.owner["scope_digest"],
            "transport_sha256": cr.record(cr.canonical_json(self.transport))["sha256"],
            "file_count": len(self.transport),
        }))

    def test_exact_character_png_remains_attested_not_save_data(self):
        sprite = "Graphics/Characters/BW1_boy_save.png"
        png = pp.PNG_HEADER + b"\x00\x00\x00\x0dIHDR" + b"fixture dimensions"
        self.rebind_transport(sprite, png)
        self.assertEqual(self.plan()["files"][sprite]["sha256"], cr.record(png)["sha256"])
        self.rebind_transport(sprite, b"x"*len(png))
        with self.assertRaisesRegex(ValueError, "character graphic is not PNG"):
            self.plan()
        self.assertTrue(pp.skip_save_name("BW1_boy_save.png"))
        for p in ("Graphics/Characters/Other_save.png", "Data/Game.rxdata",
                  "Graphics/Saves/BW1_boy_save.png", "Graphics/Characters/bw1_boy_save.png"):
            with self.subTest(file=p), self.assertRaisesRegex(ValueError, "protected"):
                pp.safe_plan_path(p)

    def test_joi_play_sidecars_stay_out_of_the_candidate_and_saves_unchanged(self):
        original = self.snapshot()
        names = (".nomedia", ".nosearch", "gamepad.json", "keymap.json",
                 "logs.txt", "Data/blue-android-runtime.txt")
        expected = self.plan()["files"]
        for p in names:
            self.base.put(p, b"workshop-local")
        self.assertEqual(self.plan()["files"], expected)
        for p in names:
            self.assertEqual((self.base.root / p).read_bytes(), b"workshop-local")
        self.assertEqual(self.snapshot(), original)

    def test_misplaced_linked_or_transported_sidecars_fail_closed(self):
        self.base.put("Data/logs.txt", b"not a recognized path")
        with self.assertRaisesRegex(ValueError, "unknown files"):
            self.plan()
        (self.base.root / "Data/logs.txt").unlink()
        p = self.base.root / "logs.txt"
        p.symlink_to(self.stable_save)
        with self.assertRaisesRegex(ValueError, "not a small direct file"):
            self.plan()
        p.unlink()
        self.rebind_transport("logs.txt", b"not a deliverable")
        with self.assertRaisesRegex(ValueError, "protected asset path"):
            self.plan()
        self.transport.pop("logs.txt")
        p.unlink()
        self.rebind_transport("Data/blue-android-runtime.txt", b"not a deliverable")
        with self.assertRaisesRegex(ValueError, "cannot enter the export"):
            self.plan()

    def test_untrusted_or_unfinished_marker_does_not_give_plan(self):
        marker = self.base.root / pp.HANDOFF
        saved = marker.read_bytes()
        marker.unlink()
        with self.assertRaisesRegex(ValueError, "lost expected"):
            self.plan()
        marker.write_bytes(saved[:-1]+b" ")
        with self.assertRaisesRegex(ValueError, "attested file"):
            self.plan()
        marker.write_bytes(saved)
        self.base.put(cr.ENGINE_REQUEST, b"compile")
        with self.assertRaisesRegex(ValueError, "unfinished compile marker"):
            self.plan()

    def test_refuses_extra_ordinary_archive_edits_and_windows_boot(self):
        graft = self.startup + b"# changed ordinary Main\n"
        with self.assertRaisesRegex(ValueError, "beyond the exact approved"):
            self.plan(ordinary_archive=self.make_archive(True,graft))
        graft = self.startup + b"# MAPID_PHYSICAL_RELEASE_PROVIDERS_BOUND\n"
        with self.assertRaisesRegex(ValueError, "Windows release boot hook"):
            self.plan(original_archive=self.make_archive(False,graft),
                      ordinary_archive=self.make_archive(True,graft))
        self.assertEqual(pp.approved_normal(self.ordinary,self.ordinary), cr.record(self.ordinary))

    def test_never_trusts_links_in_compiled_outputs_or_transported_inputs(self):
        for rel in (cr.METADATA, "Graphics/Tilesets/Fixture.png", pp.HANDOFF):
            target = self.base.root / rel
            same = self.base.space / "outside"
            same.write_bytes(target.read_bytes())
            target.unlink()
            target.symlink_to(same)
            with self.assertRaises(OSError):
                self.plan()
            target.unlink()
            target.write_bytes(same.read_bytes())
        compiled = self.base.root / cr.CACHE
        sibling = self.base.space / "link-sibling"
        os.link(compiled, sibling)
        with self.assertRaisesRegex(ValueError, "linked"):
            self.plan()
        sibling.unlink()

    def test_cannot_create_stable_plan_for_unowned_or_nested_path(self):
        for bad in (self.base.space/"Blue-Story",self.base.root/pp.STABLE,Path(pp.STABLE)):
            with self.assertRaisesRegex(ValueError, "stable Android path"):
                self.plan(target=bad)


if __name__ == "__main__":
    unittest.main()
