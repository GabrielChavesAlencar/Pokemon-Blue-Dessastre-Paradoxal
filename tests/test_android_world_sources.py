import contextlib
import io
import stat
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from scripts.android import build_source_bootstrap, source_bootstrap, world_source_update as updater


class AndroidWorldSourceTests(unittest.TestCase):
    def test_zip_contains_only_launcher_and_guide(self):
        with TemporaryDirectory() as work:
            output = Path(work) / "install.zip"
            build_source_bootstrap.build(output)
            with ZipFile(output) as archive:
                self.assertEqual(archive.namelist(), ["ATUALIZAR-ANDROID.py", "LEIA-ME.md"])
                self.assertEqual(archive.read("ATUALIZAR-ANDROID.py"),
                                 Path(source_bootstrap.__file__).read_bytes())
            self.assertTrue(output.with_suffix(".zip.sha256").is_file())

    def test_source_only_route124_is_rejected_before_binary_zip_output(self):
        with TemporaryDirectory() as work:
            root = Path(work)
            data = root / "game" / "Data"
            data.mkdir(parents=True)
            proof = data / "blue-hoenn-install.json"
            output = root / "binary.zip"
            for marker in ({"route124_dive": 1}, {"maps": {"257": 910}}):
                proof.write_text(json.dumps(marker), encoding="utf8")
                with self.assertRaisesRegex(ValueError, "atualizador pelas fontes"):
                    updater.package.build(data.parent, output, "a"*40, "multiregion")
                self.assertFalse(output.exists())

    def test_discovers_only_matching_world_release_refs(self):
        refs = "\n".join([f"{'a'*40}\trefs/tags/android-source-world-10-aaaaaaa",
                          f"{'b'*40}\trefs/tags/android-source-world-11-aaaaaaa",
                          f"{'b'*40}\trefs/tags/android-k05-source-12-bbbbbbb",
                          f"{'b'*40}\trefs/tags/android-source-world-9-bbbbbbb"])
        self.assertEqual(source_bootstrap.release_revisions(refs), {9: "b"*40, 10: "a"*40})
        with self.assertRaisesRegex(ValueError, "mesma versão"):
            source_bootstrap.release_revisions(refs + f"\n{'b'*40}\trefs/tags/android-source-world-10-bbbbbbb")

    def test_python_launcher_updates_existing_folder_and_resumes_a_pending_release(self):
        with TemporaryDirectory() as work:
            folder = Path(work).resolve()
            root = folder / "Blue Android"
            root.mkdir()
            save = root / "File G.rxdata"
            save.write_bytes(b"original save")
            refs = (f"{'a'*40}\trefs/tags/android-source-world-10-aaaaaaa\n"
                    f"{'b'*40}\trefs/tags/android-source-world-11-bbbbbbb")
            recipe = folder / "official-recipe"
            with patch.object(source_bootstrap.shutil, "which", return_value="available"), \
                    patch.object(source_bootstrap, "git", return_value=refs) as git, \
                    patch.object(source_bootstrap, "recipe_checkout", return_value=recipe) as checkout, \
                    patch.object(source_bootstrap.subprocess, "run") as run:
                run.return_value.returncode = 0
                arguments = ["--game-dir", str(root)]
                self.assertEqual(source_bootstrap.main(arguments), 0)
                self.assertEqual(checkout.call_args.args[-1], "b"*40)
                self.assertEqual(run.call_args.args[0][-3:], [str(root), "11", "b"*40])

                pending = root.with_name(root.name + "-Compilar-Fontes") / "receita.json"
                pending.parent.mkdir()
                pending.write_text(json.dumps({"release": 10, "revision": "a"*40}), encoding="utf8")
                self.assertEqual(source_bootstrap.main(arguments), 0)
                self.assertEqual(git.call_args.args[-1], "refs/tags/android-source-world-10-aaaaaaa")
                self.assertEqual(run.call_args.args[0][-3:], [str(root), "10", "a"*40])
                self.assertEqual(save.read_bytes(), b"original save")

    def test_no_copy_launcher_ignores_but_preserves_old_temporary_workspace(self):
        with TemporaryDirectory() as work:
            folder = Path(work).resolve()
            root = folder / "Blue Android"
            marker = root / source_bootstrap.MARKER
            marker.parent.mkdir(parents=True)
            marker.write_bytes(b"existing installation marker")
            pending = root.with_name(root.name + "-Compilar-Fontes") / "receita.json"
            pending.parent.mkdir()
            old = json.dumps({"release": 10, "revision": "a"*40}).encode()
            pending.write_bytes(old)
            recipe = folder / "official-recipe"
            refs = (f"{'a'*40}\trefs/tags/android-source-world-10-aaaaaaa\n"
                    f"{'b'*40}\trefs/tags/android-source-world-11-bbbbbbb")
            opts = ["--game-dir", str(root), "--sem-copia"]
            with patch.object(source_bootstrap.shutil, "which", side_effect=lambda n: "git" if n == "git" else None), \
                    patch.object(source_bootstrap, "git", side_effect=lambda *args, **_:
                                 args[-1] if args[0] == "ls-tree" else refs) as git, \
                    patch.object(source_bootstrap, "recipe_checkout", return_value=recipe), \
                    patch.object(source_bootstrap.subprocess, "run") as run:
                with self.assertRaisesRegex(ValueError, "sem cópia"):
                    source_bootstrap.main(opts)
                run.assert_not_called()
                fast = recipe / "scripts/android/world_source_fast.py"
                fast.parent.mkdir(parents=True)
                fast.touch()
                run.return_value.returncode = 0
                self.assertEqual(source_bootstrap.main(opts), 0)
                self.assertTrue(all(x.args[-1] == "refs/tags/android-source-world-*"
                                    for x in git.call_args_list if x.args[0] == "ls-remote"))
                self.assertEqual(run.call_args.args[0][-3:], [str(root), "11", "b"*40])
                self.assertEqual(pending.read_bytes(), old)
                self.assertEqual(marker.read_bytes(), b"existing installation marker")

    def test_no_copy_does_not_start_first_install(self):
        with TemporaryDirectory() as work, patch.object(
                source_bootstrap.shutil, "which", return_value="available"), patch.object(
                source_bootstrap, "git") as git:
            with self.assertRaisesRegex(ValueError, "jogo já instalado"):
                source_bootstrap.main(["--game-dir", str(Path(work).resolve()), "--sem-copia"])
            git.assert_not_called()

    def staging_files(self, content):
        def assemble(root, staged, previous):
            (staged / "mkxp.json").write_text("{}", encoding="utf8")
            (staged / "Game.ini").write_text("[Game]", encoding="ascii")
            (staged / "Game.exe").write_bytes(b"engine")
            data = staged / "Data"
            data.mkdir()
            for region, maps in (("kanto", {"7": 301}), ("hoenn", {"1": 700})):
                (data / f"blue-{region}-install.json").write_text(json.dumps({"maps": maps}))
            if previous is None:
                (data / "retired.dat").write_bytes(b"old managed file")
            else:
                (staged / updater.package.HOENN_DIVE_LINKS).write_bytes(b"installed Dive coordinates")
            (data / "Map700.rxdata").write_bytes(content)
            (data / "PluginScripts.rxdata").write_bytes(content)
            scripts = staged / updater.package.MOBILE
            scripts.parent.mkdir(parents=True)
            scripts.write_bytes(content)
        return assemble

    def test_fresh_compilation_then_unsupported_update_never_copies(self):
        with TemporaryDirectory() as work, contextlib.redirect_stdout(io.StringIO()), \
                patch.object(updater.package, "request_compile"), patch.object(updater.package, "verify_regions"), \
                patch.object(updater.package, "compiled_mobile", return_value="c"*64):
            root = Path(work).resolve() / "Blue"
            holder = root.with_name("Blue-Compilar-Fontes")
            staged = holder / "game"
            with patch.object(updater, "assemble", self.staging_files(b"first")):
                updater.workflow(root, 1, "a"*40)
            self.assertFalse(root.exists())
            (staged / updater.COMPILED).write_text(updater.package.fingerprint(staged), encoding="ascii")
            updater.workflow(root, 1, "a"*40)
            self.assertFalse(holder.exists())
            self.assertFalse((root / updater.COMPILED).exists())
            self.assertEqual(updater.current_install(root)["revision"], "a"*40)
            self.assertEqual((root / "Data/Map700.rxdata").read_bytes(), b"first")
            self.assertEqual((root / "Data/retired.dat").read_bytes(), b"old managed file")
            self.assertEqual((root / "mkxp.json").read_text(), "{}")
            save = root / "File G.rxdata"
            save.write_bytes(b"player")
            updater.workflow(root, 1, "a"*40)
            with patch.object(updater, "prepare") as prepare, self.assertRaisesRegex(ValueError, "sem cópia"):
                updater.workflow(root, 2, "b"*40)
            prepare.assert_not_called()
            self.assertEqual(updater.current_install(root)["revision"], "a"*40)
            self.assertEqual(save.read_bytes(), b"player")
            self.assertFalse(holder.exists())
            with self.assertRaisesRegex(ValueError, "anterior"):
                updater.workflow(root, 0, "9"*40)

    def test_rejects_legacy_install_without_writing_to_it(self):
        with TemporaryDirectory() as work:
            root = Path(work).resolve()
            updater.put_json(root / updater.MARKER, {"schema": 1, "channel": "multiregion",
                                                    "revision": "a"*40, "files": {}})
            before = sorted(root.rglob("*"))
            with self.assertRaisesRegex(ValueError, "outra edição"):
                updater.workflow(root, 1, "b"*40)
            self.assertEqual(sorted(root.rglob("*")), before)

    def test_world_inventory_keeps_celadon_and_hoenn_dive_files(self):
        with TemporaryDirectory() as work:
            game = Path(work).resolve()
            data = game / "Data"
            data.mkdir()
            receipt = data / "blue-kanto-k06-services.json"
            receipt.write_text("{}")
            links = game / updater.package.HOENN_DIVE_LINKS
            links.write_text("BLUE_HOENN_DIVE_LINKS_V1\n", encoding="ascii")
            (data / "File G.rxdata").write_bytes(b"user")
            self.assertEqual(updater.source_inventory(game),
                             {"Data/blue-kanto-k06-services.json": receipt, updater.package.HOENN_DIVE_LINKS: links})

    def test_non_windows_kanto_overlay_requires_exact_world_ownership(self):
        from k06_approach_migration import managed_world_assembly
        with TemporaryDirectory() as work:
            root = Path(work).resolve()
            project, target = root / "recipe", root / "Blue"
            game = project / "game"
            game.mkdir(parents=True)
            owner = project / ".blue-work/android-source-owner.json"
            with patch.dict("os.environ", {"BLUE_KANTO_WORLD_TARGET": str(target)}):
                self.assertFalse(managed_world_assembly(project, game))
                owner.parent.mkdir()
                updater.put_json(owner, {"game": str(game), "target": str(target)})
                self.assertTrue(managed_world_assembly(project, game))
                self.assertFalse(managed_world_assembly(project, target))
                updater.put_json(owner, {"game": str(game), "target": str(root / "Other")})
                self.assertFalse(managed_world_assembly(project, game))

    @unittest.skipUnless(os.name == "nt", "Git packs are read-only on Windows.")
    def test_retry_removes_readonly_cache_only_for_the_same_installation(self):
        with TemporaryDirectory() as work:
            folder = Path(work).resolve()
            root = folder / "Blue"
            game = folder / "recipe" / "game"
            owner = game.parent / ".blue-work/android-source-owner.json"
            updater.reset_assembly(game, owner, root)
            pack = game / ".git/objects/pack/source.idx"
            pack.parent.mkdir(parents=True)
            pack.write_bytes(b"source")
            pack.chmod(stat.S_IREAD)
            with self.assertRaisesRegex(ValueError, "fora desta montagem"):
                updater.reset_assembly(game, owner, folder / "Another install")
            self.assertTrue(pack.is_file())
            updater.reset_assembly(game, owner, root)
            self.assertFalse(game.exists())
