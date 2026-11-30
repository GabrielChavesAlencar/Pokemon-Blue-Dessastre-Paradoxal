import contextlib
import errno
import os
import re
import unittest
import hashlib
import io
import json
from pathlib import Path
import subprocess
import tempfile
from unittest import TestCase, mock
import zlib

from server.ruby_marshal import integer
from scripts.android import world_source_fast as fast
from scripts.android import world_source_update as world
from scripts.android.source_update import RECOVERY_FILE
from scripts.android.update_client import MARKER

OLD = (b"# Original\nmodule BlueKantoPilot\nend\n")
NEW = (b"# Corrected S.S. Ticket\nmodule BlueKantoPilot\nend\n")
MOBILE = b"# Mobile fixture only\n"
IMMUTABLE_PLUGIN = "Plugins/Auto Multi Save/Auto Multi Save.rb"
BASE = fast.BASES[89]
TARGET = "1" * 40


def encoded(value):
    if isinstance(value, bytes):
        return b'"' + integer(len(value)) + value
    if isinstance(value, list):
        return b"[" + integer(len(value)) + b"".join(map(encoded, value))
    if isinstance(value, dict):
        return b"{" + integer(len(value)) + b"".join(encoded(k) + encoded(v) for k, v in value.items())
    if value is None:
        return b"0"
    raise TypeError(value)


def cache(kanto, *, duplicate=False, bad_name=False):
    kanto_group = b"Other" if bad_name else b"Blue Kanto Pilot"
    entries = [[b"KantoPilot.rb", zlib.compress(kanto)]]
    if duplicate:
        entries *= 2
    return b"\x04\x08" + encoded([
        [kanto_group, {b"untouched": b"description"}, entries],
        [b"Blue Battle Lab", {b"description": b"what"}, [[b"Mobile.rb", zlib.compress(MOBILE)]]],
        [b"Unrelated", {b"option": b"value"}, [[b"Other.rb", zlib.compress(b"not touched")]]],
    ])


def write(root, relative, data):
    file = root / relative
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_bytes(data)


def files_at(root, paths):
    return {path: fast.row((root / path).read_bytes()) for path in paths}


class FastUpdateTest(TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.home = Path(self.tmp.name).resolve()
        self.root = self.home / "Pokemon-Blue-Android"
        self.project = self.home / "recipe"
        regions = self.project / "scripts/regions"
        write(regions, "KantoPilot.rb", NEW)
        companion_sources = [f"# {name}\nmodule Companion\nend\n".encode() for name in fast.COMPANIONS]
        for name, source in zip(fast.COMPANIONS, companion_sources):
            write(regions, name, source)
        self.suffix = b"".join(b"\n" + source.strip() + b"\n" for source in companion_sources[:-1])
        self.suffix += b"\n" + companion_sources[-1]
        write(self.project, "scripts/android/source_bootstrap.py", b"# new updater\n")
        self.prior = (OLD + self.suffix).replace(b"\n", b"\r\n")
        maps = {str(i): i + 100 for i in range(1, 183)}
        for name, data in {
            fast.RUNTIME: self.prior, fast.MOBILE: MOBILE, fast.CACHE: cache(normalize(self.prior)),
            fast.INSTALLER: b"# original updater\n",
            fast.KANTO: json.dumps({"schema": 1, "source": "Essentials FRLG 21.1", "maps": maps,
                                    "content_stage": fast.STAGE,
                                    "installed_sha256": {fast.RUNTIME: fast.digest(self.prior)}}).encode(),
            fast.K06: json.dumps({"stage": fast.STAGE}).encode(),
            "Game.exe": b"authored synthetic engine sentinel",
            IMMUTABLE_PLUGIN: b"# shipped plugin, read for fingerprints only\r\n",
            "Data/Map199.rxdata": b"must not change",
            "Data/Game.rxdata": b"must not read, hash or write this save",
            "Audio/BGM/Big.ogg": b"must not read, hash or copy this asset",
        }.items():
            write(self.root, name, data)
        old_fingerprint = hashlib.sha256()
        for name in sorted((fast.RUNTIME, fast.MOBILE, IMMUTABLE_PLUGIN), key=Path):
            old_fingerprint.update(name.encode())
            old_fingerprint.update(normalize((self.root / name).read_bytes()))
        write(self.root, fast.BUILD, (
            "Compatibility: 2\nRevision: " + BASE + "\nBuild-UTC: 2026-11-20T00:00:00Z\n" +
            "Mobile-SHA256: " + fast.digest(MOBILE) + "\nPlugins-SHA256: " + old_fingerprint.hexdigest() + "\n"
        ).encode())
        self.tracked = (fast.RUNTIME, fast.MOBILE, fast.CACHE, fast.INSTALLER, fast.KANTO, fast.K06,
                        fast.BUILD, "Data/Map199.rxdata", "Audio/BGM/Big.ogg")
        self.files = files_at(self.root, self.tracked)
        self.before = {"schema": 1, "channel": "multiregion", "revision": BASE, "files": self.files,
                       "immutable": files_at(self.root, ("Game.exe", IMMUTABLE_PLUGIN)),
                       "source_update": {"mode": fast.MODE, "release": 89, "recipe_revision": BASE}}
        write(self.root, MARKER, json.dumps(self.before).encode())
        for key, value in (("OLD_BASE", fast.digest(OLD)), ("NEW_BASE", fast.digest(NEW))):
            patch = mock.patch.object(fast, key, value)
            self.addCleanup(patch.stop)
            patch.start()
        patch = mock.patch.object(fast, "verify_target")
        self.addCleanup(patch.stop)
        patch.start()

    def update(self):
        return fast.no_copy_update(self.root, self.project, 100, TARGET, self.before)

    @unittest.skipIf(os.name == "nt", "POSIX Termux fallback")
    def test_termux_enosys_runs_real_private_lock_and_commits_fast_delta(self):
        from scripts.android import source_update as lock_module
        private_home = self.home / "termux-home"
        private_home.mkdir()
        real_flock = lock_module.flock_update
        names = []

        def emulate_shared_storage(stream):
            names.append(Path(stream.name))
            if Path(stream.name) == self.root / lock_module.UPDATE_LOCK:
                raise OSError(errno.ENOSYS, "Function not implemented")
            return real_flock(stream)

        saved = self.root / "Data/Game.rxdata"
        prior_save = saved.read_bytes()
        with mock.patch.object(Path, "home", return_value=private_home), \
                mock.patch.object(lock_module, "TERMUX_HOME_RE", re.compile(re.escape(str(private_home)))), \
                mock.patch.object(lock_module, "flock_update", side_effect=emulate_shared_storage):
            self.assertEqual(lock_module.termux_private_home(), private_home)
            count, _ = self.update()
        self.assertEqual(count, 5)
        self.assertEqual(names[0], self.root / lock_module.UPDATE_LOCK)
        self.assertEqual(names[1].parent, private_home / ".blue-android-update-locks")
        self.assertTrue(names[1].is_file())
        self.assertEqual(world.current_install(self.root)["revision"], TARGET)
        self.assertEqual(saved.read_bytes(), prior_save)
        self.assertFalse(self.root.with_name(self.root.name + "-Compilar-Fontes").exists())

    def test_writes_only_measured_delta_and_commits_manifest(self):
        before = files_at(self.root, (*self.tracked, "Data/Game.rxdata", "Game.exe", IMMUTABLE_PLUGIN))
        old_read = Path.read_bytes

        def guarded(path):
            if path.name in ("Game.rxdata", "Map199.rxdata", "Big.ogg", "Game.exe"):
                self.fail("bulk read: " + str(path))
            return old_read(path)

        with mock.patch.object(Path, "read_bytes", guarded):
            count, data = self.update()
        after = files_at(self.root, (*self.tracked, "Data/Game.rxdata", "Game.exe", IMMUTABLE_PLUGIN))
        self.assertEqual({k for k in before if before[k] != after[k]}, {
            fast.RUNTIME, fast.CACHE, fast.KANTO, fast.INSTALLER, fast.BUILD
        })
        self.assertEqual(count, 5)
        self.assertLess(data, 10_000)
        self.assertFalse((self.root / RECOVERY_FILE).exists())
        self.assertFalse(self.root.with_name(self.root.name + "-Compilar-Fontes").exists())
        manifest = world.current_install(self.root)
        self.assertEqual(manifest["revision"], TARGET)
        self.assertEqual(manifest["files"], files_at(self.root, self.tracked))
        self.assertEqual(manifest["immutable"], self.before["immutable"])
        self.assertEqual(normalize((self.root / fast.RUNTIME).read_bytes()), NEW + self.suffix)
        self.assertTrue((self.root / fast.RUNTIME).read_bytes().endswith(self.suffix.replace(b"\n", b"\r\n")))
        self.assertEqual(json.loads((self.root / fast.KANTO).read_bytes())["installed_sha256"][fast.RUNTIME],
                         manifest["files"][fast.RUNTIME]["sha256"])

    def test_shipped_immutable_plugin_matches_native_fingerprint_but_is_never_written(self):
        from scripts.android.build_manifest import installed_manifest
        game_rows = {name: self.root / name for name in (*self.tracked, IMMUTABLE_PLUGIN)}
        partition = json.loads(installed_manifest("multiregion", BASE, game_rows))
        self.assertIn(IMMUTABLE_PLUGIN, partition["immutable"])
        self.assertNotIn(IMMUTABLE_PLUGIN, partition["files"])
        before = (self.root / IMMUTABLE_PLUGIN).stat().st_mtime_ns
        self.update()
        info = world.current_install(self.root)
        self.assertEqual(info["immutable"], self.before["immutable"])
        self.assertNotIn(IMMUTABLE_PLUGIN, info["files"])
        self.assertEqual((self.root / IMMUTABLE_PLUGIN).stat().st_mtime_ns, before)
        self.assertIn("Plugins-SHA256: " + world.package.fingerprint(self.root),
                      (self.root / fast.BUILD).read_text("ascii"))

    def test_rejects_mutated_immutable_unknown_sources_and_partition_overlap(self):
        write(self.root, IMMUTABLE_PLUGIN, b"edited stock plugin")
        with self.assertRaisesRegex(ValueError, "alterado"):
            self.update()
        write(self.root, IMMUTABLE_PLUGIN, b"# shipped plugin, read for fingerprints only\r\n")
        unknown = "Plugins/Untracked/Extra.rb"
        write(self.root, unknown, b"not recorded")
        with self.assertRaisesRegex(ValueError, "conjunto"):
            self.update()
        (self.root / unknown).unlink()
        self.before["files"][IMMUTABLE_PLUGIN] = self.before["immutable"][IMMUTABLE_PLUGIN]
        write(self.root, MARKER, json.dumps(self.before).encode())
        marker = (self.root / MARKER).read_bytes()
        with self.assertRaisesRegex(ValueError, "nos dois"):
            self.update()
        self.assertEqual((self.root / MARKER).read_bytes(), marker)
        self.assertFalse((self.root / RECOVERY_FILE).exists())

    def test_fails_closed_on_stale_cache_even_when_outer_manifest_was_updated(self):
        write(self.root, fast.CACHE, cache(self.prior + b"# stale"))
        self.files[fast.CACHE] = fast.row((self.root / fast.CACHE).read_bytes())
        write(self.root, MARKER, json.dumps(self.before).encode())
        marker = (self.root / MARKER).read_bytes()
        with self.assertRaisesRegex(ValueError, "difere do cache"):
            self.update()
        self.assertEqual((self.root / MARKER).read_bytes(), marker)
        self.assertFalse((self.root / RECOVERY_FILE).exists())

    def test_rejects_compile_request_without_write(self):
        write(self.root, fast.ENGINE_REQUESTS[0], b"compile")
        with self.assertRaisesRegex(ValueError, "ativo"):
            self.update()
        self.assertFalse((self.root / RECOVERY_FILE).exists())

    def test_failure_rolls_back_touched_files_and_saves(self):
        from scripts.android import source_update
        original = source_update.atomic_file

        def fail_install(path, data):
            if path == self.root / fast.CACHE and data != cache(normalize(self.prior)):
                raise OSError("synthetic write interruption")
            return original(path, data)

        marker = (self.root / MARKER).read_bytes()
        with mock.patch.object(source_update, "atomic_file", side_effect=fail_install):
            with self.assertRaisesRegex(OSError, "interruption"):
                self.update()
        self.assertEqual((self.root / MARKER).read_bytes(), marker)
        self.assertEqual(files_at(self.root, self.tracked), self.files)
        self.assertEqual((self.root / "Data/Game.rxdata").read_bytes(), b"must not read, hash or write this save")
        self.assertFalse((self.root / RECOVERY_FILE).exists())

    def test_abrupt_interruption_recovers_then_retries_without_legacy_holder(self):
        from scripts.android import source_update
        original = source_update.atomic_file

        def interrupted(path, data):
            if path == self.root / fast.CACHE:
                raise KeyboardInterrupt()
            return original(path, data)

        with mock.patch.object(source_update, "atomic_file", side_effect=interrupted):
            with self.assertRaises(KeyboardInterrupt):
                self.update()
        self.assertTrue((self.root / RECOVERY_FILE).is_file())
        self.assertNotEqual((self.root / fast.RUNTIME).read_bytes(), self.prior)
        self.assertEqual(world.current_install(self.root)["revision"], BASE)
        with mock.patch.object(world, "ROOT", self.project), contextlib.redirect_stdout(io.StringIO()):
            world.workflow(self.root, 100, TARGET)
        self.assertEqual(world.current_install(self.root)["revision"], TARGET)
        self.assertFalse((self.root / RECOVERY_FILE).exists())

    def test_verified_fast_lineage_can_update_again_without_replacing_cache(self):
        self.update()
        installed = world.current_install(self.root)
        self.assertEqual(installed["source_update"]["fast_profile"], fast.FAST_PROFILE)
        compiled = (self.root / fast.CACHE).stat().st_mtime_ns
        runtime = (self.root / fast.RUNTIME).stat().st_mtime_ns
        receipt = (self.root / fast.KANTO).stat().st_mtime_ns
        changed, _ = fast.no_copy_update(self.root, self.project, 101, "2"*40, installed)
        self.assertEqual(changed, 1)
        self.assertEqual(world.current_install(self.root)["revision"], "2"*40)
        self.assertEqual((self.root / fast.CACHE).stat().st_mtime_ns, compiled)
        self.assertEqual((self.root / fast.RUNTIME).stat().st_mtime_ns, runtime)
        self.assertEqual((self.root / fast.KANTO).stat().st_mtime_ns, receipt)

    def test_unsupported_installed_recipe_and_modified_plugin_refuse(self):
        self.before["source_update"]["release"] = 1
        with self.assertRaisesRegex(ValueError, "sem cópia"):
            self.update()
        self.before["source_update"]["release"] = 89
        write(self.root, fast.RUNTIME, b"local edit")
        with self.assertRaisesRegex(ValueError, "alterado"):
            self.update()

    def test_world_entry_routes_existing_install_before_legacy_holder(self):
        holder = self.root.with_name(self.root.name + "-Compilar-Fontes")
        write(holder, "receita.json", b"legacy workspace must not be used or deleted")
        with mock.patch.object(world, "ROOT", self.project), mock.patch.object(world, "prepare") as prepare:
            with contextlib.redirect_stdout(io.StringIO()) as output:
                world.workflow(self.root, 100, TARGET)
            self.assertIn("sem copiar o jogo", output.getvalue())
            prepare.assert_not_called()
        self.assertEqual((holder / "receita.json").read_bytes(), b"legacy workspace must not be used or deleted")


def normalize(raw):
    return raw.replace(b"\r\n", b"\n")


class FastMarshalTest(TestCase):
    def test_accepts_exact_plugin_and_leaves_other_strings_untouched(self):
        initial = cache(OLD)
        _, before = fast.cache_table(initial)
        out = fast.replace_cache(initial, OLD, NEW, MOBILE)
        _, after = fast.cache_table(out)
        self.assertEqual(before[1:], after[1:])
        self.assertEqual(fast.inflate(after[0][2]), NEW)
        self.assertIs(out, fast.replace_cache(out, NEW, NEW, MOBILE))

    def test_rejects_duplicate_wrong_group_bomb_and_compression_tail(self):
        for initial in (cache(OLD, duplicate=True), cache(OLD, bad_name=True), cache(b"!" * 1_000_001)):
            with self.subTest(size=len(initial)), self.assertRaises(ValueError):
                fast.replace_cache(initial, OLD, NEW, MOBILE)
        with self.assertRaises(ValueError):
            fast.inflate(zlib.compress(OLD) + b"unexpected tail")

    def test_rejects_alias_of_replaced_compressed_string(self):
        code = zlib.compress(OLD)
        # Object slots: top=0, Kanto group=1, group name=2, scripts=3,
        # entry=4, filename=5, compressed payload=6; opaque metadata in
        # a later group links directly to slot 6.
        kanto = encoded([b"Blue Kanto Pilot", None, [[b"KantoPilot.rb", code]]])
        other = b"[" + integer(3) + encoded(b"Other") + b"@" + integer(6) + encoded(
            [[b"Mobile.rb", zlib.compress(MOBILE)]]
        )
        raw = b"\x04\x08[" + integer(2) + kanto + other
        with self.assertRaisesRegex(ValueError, "referenciado"):
            fast.replace_cache(raw, OLD, NEW, MOBILE)

class FastGitTargetTest(TestCase):
    def test_runtime_scope_allows_docs_and_adapters_only(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            def git(*args):
                return subprocess.check_output(["git", *args], cwd=root, stderr=subprocess.PIPE)

            git("init", "-q")
            git("config", "user.email", "test@example.invalid")
            git("config", "user.name", "Fixture")
            originals = ("assets/stub", "data/stub", "server/stub", "scripts/regions/stub",
                         "scripts/android/tool.py", "scripts/android/source_update.py")
            for name in originals:
                write(root, name, b"audited")
            git("add", ".")
            git("commit", "-qm", "baseline")
            roots = {name: git("rev-parse", "HEAD:" + name).decode().strip()
                     for name in ["assets", "data", "server"]}
            rows = []
            for scope in ("scripts", "scripts/android"):
                for line in git("ls-tree", "-z", "HEAD:" + scope).decode().split("\0"):
                    if line:
                        header, name = line.split("\t", 1)
                        if name != "android":
                            rows.append(scope + " " + name + " " + header)
            expected = fast.digest(("\n".join(sorted(rows)) + "\n").encode())
            def commit(name, data):
                write(root, name, data)
                git("add", ".")
                git("commit", "-qm", name)
                return git("rev-parse", "HEAD").decode().strip()
            old_lock = git("rev-parse", "HEAD:scripts/android/source_update.py").decode().strip()
            new_lock = subprocess.check_output(["git", "hash-object", "--stdin"], cwd=root,
                                               input=b"audited lock-only").decode().strip()
            with mock.patch.object(fast, "APPROVED_TERMUX_LOCK_BLOBS", {new_lock: old_lock}), \
                    mock.patch.object(fast, "APPROVED_ROOT_TREES", roots), \
                    mock.patch.object(fast, "APPROVED_SCRIPTS", expected):
                fast.verify_target(root, commit("docs/new.md", b"not runtime"))
                approved = commit("scripts/android/world_source_fast.py", b"adapter")
                fast.verify_target(root, approved)
                lock_update = commit("scripts/android/source_update.py", b"audited lock-only")
                fast.verify_target(root, lock_update)
                with self.assertRaisesRegex(ValueError, "sem um delta"):
                    fast.verify_target(root, commit("scripts/android/source_update.py", b"unreviewed"))
                approved = commit("scripts/android/source_update.py", b"audited lock-only")
                write(root, "scripts/regions/stub", b"uncommitted runtime")
                with self.assertRaisesRegex(ValueError, "sem um delta"):
                    fast.verify_target(root, approved)
                with self.assertRaisesRegex(ValueError, "sem um delta"):
                    fast.verify_target(root, commit("scripts/regions/stub", b"new runtime"))
