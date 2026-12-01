"""Assemble the official source recipe locally, then verify and install it."""
from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts/regions")]

from scripts.android import package, world_source_flash as flash
from scripts.android.build_manifest import installed_manifest
from scripts.android import source_bootstrap as launcher
from scripts.android.source_bootstrap import INSTALLER, SHA
from scripts.android.source_update import (
    RECOVERY_FILE, atomic_file, compiler_config, recover_under_lock, recovery_plan, update_lock,
    write_compiler_ini,
)
from scripts.android.update_client import MARKER, _save_file, read_installed
from scripts.android.world_source_fast import (
    FAST_JOURNAL, FAST_PROFILE, FAST_WRITABLE, backup_base, no_copy_update, verify_target,
)
from scripts.install_game import install

BUILD = "Data/blue-mobile-build.txt"
MOBILE_MARKER = "Data/blue-mobile.txt"
COMPILED = "Data/blue-android-compiled.txt"
MODE = "pinned-world-sources"
ENGINE_FILES = {
    "game.exe", "game.ini", "mkxp.json", "preload.rb", "rgss104e.dll",
    "x64-msvcrt-ruby310.dll", "zlib1.dll", "soundfont.sf2", "credits.txt",
}
EXTRA_DATA = {
    "blue-trainer-album.dat", "blue-hub-presets.dat", "blue-pt-br.dat",
    "blue-music.rxdata", "blue-music-categories.rxdata", "blue-official-rules.dat",
    "blue-radical-ai.dat", "blue-kanto-k06-approach.json", "blue-kanto-k06-services.json",
}


def put_json(path, value):
    atomic_file(path, (json.dumps(value, sort_keys=True) + "\n").encode("utf8"))


def source_inventory(game):
    if not game.is_dir() or game.resolve() != game:
        raise ValueError("Pasta de montagem inválida.")
    files = {}
    names = set()
    for path in game.rglob("*"):
        rel = path.relative_to(game)
        name = rel.as_posix()
        if (_save_file(rel) or not (
                package.allowed(rel) or name.casefold() in ENGINE_FILES or name in package.REGIONAL_FILES or
                name in (BUILD, MOBILE_MARKER, INSTALLER, package.HOENN_DIVE_LINKS) or
                (rel.parts[0] == "Data" and rel.name in EXTRA_DATA))):
            continue
        if path.is_symlink() or path.resolve() != path:
            raise ValueError(f"Caminho indireto na montagem: {name}")
        if not path.is_file():
            continue
        if name.casefold() in names or ":" in name or "\\" in name:
            raise ValueError(f"Caminho inválido ou ambíguo na montagem: {name}")
        names.add(name.casefold())
        files[name] = path
    return files


def current_install(root):
    if not root.exists():
        return None
    result = read_installed(root)
    stamp = result.get("source_update")
    if (result["channel"] != "multiregion" or not isinstance(stamp, dict) or stamp.get("mode") != MODE):
        raise ValueError("Esta pasta pertence a outra edição. Extraia o instalador em uma pasta nova.")
    if type(result["source_update"].get("release")) is not int:
        raise ValueError("Identidade da instalação pela fonte inválida.")
    return result


def reset_assembly(game, owner, root):
    identity = {"game": str(game), "target": str(root)}
    if game.exists() or game.is_symlink():
        if (game.resolve() != game or not owner.is_file() or owner.resolve() != owner or
                json.loads(owner.read_bytes()) != identity):
            raise ValueError("Já existe uma pasta game fora desta montagem. Seus arquivos foram preservados.")

        def remove_readonly(action, name, error):
            file = Path(name)
            # Git packs in the disposable Windows checkout may be read-only.
            if (os.name != "nt" or not isinstance(error[1], PermissionError) or
                    not file.is_file() or file.is_symlink() or not file.resolve().is_relative_to(game) or
                    file.stat().st_mode & stat.S_IWRITE):
                raise error[1]
            file.chmod(stat.S_IREAD | stat.S_IWRITE)
            action(name)

        shutil.rmtree(game, onerror=remove_readonly)
    put_json(owner, identity)


def assemble(root, staged, previous):
    if previous is not None:
        raise ValueError("A montagem integral é somente para uma instalação nova.")
    game = ROOT / "game"
    # Reuse the verified downloads, then rebuild the private working game.
    reset_assembly(game, ROOT / ".blue-work/android-source-owner.json", root)
    state = ROOT / ".blue-work/installation.json"
    state.unlink(missing_ok=True)
    guard = "BLUE_KANTO_WORLD_TARGET"
    previous_guard = os.environ.get(guard)
    os.environ[guard] = str(root)
    try:
        install(ROOT, game, install_windows_editor=False)
    finally:
        if previous_guard is None:
            os.environ.pop(guard, None)
        else:
            os.environ[guard] = previous_guard
    from install_kanto import verify_installed as kanto
    from install_hoenn import verify_installed as hoenn
    kanto(game)
    hoenn(game)
    atomic_file(game / INSTALLER, (ROOT / "scripts/android/source_bootstrap.py").read_bytes())
    # The marker is consumed by Mobile.rb before the first title screen.
    atomic_file(game / MOBILE_MARKER, b"experimental-v1\n")
    for name, path in source_inventory(game).items():
        out = staged / name
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, out)


def prepare(root, holder, identity, previous):
    if previous is not None:
        raise ValueError("A cópia de compilação é somente para uma instalação nova.")
    if holder.exists():
        raise ValueError(f"Pasta de compilação já existe: {holder}. Preserve seus arquivos e verifique a tentativa anterior.")
    flash_release = identity["release"] >= flash.FIRST
    if flash_release:
        flash.verify_target(ROOT, identity["revision"])
    holder.mkdir()
    game = holder / "game"
    game.mkdir()
    try:
        assemble(root, game, previous)
        if flash_release:
            flash.prepare_fresh_source(game)
        for name in ("mkxp.json", "Game.ini"):
            shutil.copyfile(game / name, holder / name)
        config = compiler_config((holder / "mkxp.json").read_text("utf-8-sig"),
                                 "Blue Android Fontes " + identity["revision"][:12])
        atomic_file(game / "mkxp.json", config.encode("utf8"))
        write_compiler_ini(game)
        package.request_compile(game)
        put_json(holder / "receita.json", identity)
    except Exception:
        if holder.resolve() == holder and holder.parent == root.parent:
            shutil.rmtree(holder)
        raise


def finish(root, holder, identity, previous):
    if previous is not None:
        raise ValueError("Uma instalação existente requer atualização sem cópia.")
    game = holder / "game"
    marker = game / COMPILED
    if not marker.is_file() or marker.read_text("ascii") != package.fingerprint(game):
        return False
    if (game / "Data/blue-android-build-request.txt").exists():
        raise ValueError("A compilação ainda está ativa.")
    package.verify_regions(game,allow_celadon=True)
    native_cache = (game / "Data/PluginScripts.rxdata").read_bytes()
    mobile = package.compiled_mobile(native_cache, (game / package.MOBILE).read_bytes())
    build = ("Compatibility: 2\nRevision: " + identity["revision"] + "\nBuild-UTC: " +
             datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z") +
             "\nMobile-SHA256: " + mobile + "\nPlugins-SHA256: " + package.fingerprint(game) + "\n")
    atomic_file(game / BUILD, build.encode("ascii"))
    for name in ("mkxp.json", "Game.ini"):
        atomic_file(game / name, (holder / name).read_bytes())
    planned = json.loads(installed_manifest("multiregion", identity["revision"], source_inventory(game)))
    planned["source_update"] = {"mode": MODE, "release": identity["release"],
                                "recipe_revision": identity["revision"]}
    if identity["release"] >= flash.FIRST:
        flash.verify_target(ROOT, identity["revision"])
        planned["source_update"]["fast_profile"] = flash.PROFILE
        flash.verify_current_flash(game, planned)
    else:
        try:
            verify_target(ROOT, identity["revision"])
        except (ValueError, OSError, subprocess.SubprocessError):
            pass
        else:
            planned["source_update"]["fast_profile"] = FAST_PROFILE
    if root.exists() or root.is_symlink():
        raise ValueError("A pasta de destino passou a existir durante a montagem.")
    if any(_save_file(path.relative_to(game)) for path in game.rglob("*")):
        raise ValueError("A cópia de compilação contém saves. Preserve-os antes de concluir.")
    for name in (COMPILED, "Data/blue-android-stage.txt", "errorlog.txt"):
        (game / name).unlink(missing_ok=True)
    put_json(game / MARKER, planned)
    # Rename within shared storage. The final folder only appears after
    # the compiler and all regional proofs pass.
    game.rename(root)
    return True


def clear_finished_workspace(holder):
    if holder.resolve() != holder or holder.is_symlink():
        raise ValueError("Pasta de compilação indireta.")
    if any(_save_file(path.relative_to(holder)) for path in holder.rglob("*")):
        raise ValueError(f"Há saves de teste na pasta temporária. Preserve-os antes de remover {holder}.")
    shutil.rmtree(holder)


def bridge_recipe(root):
    """Use the already published, exact 113 code, never a target-dependent fallback."""
    release = 113
    revision = flash.BASES[release]
    refs = launcher.git("ls-remote", "--refs", "--tags", launcher.REMOTE,
                        f"refs/tags/android-source-world-{release}-{revision[:7]}")
    if launcher.release_revisions(refs).get(release) != revision:
        raise ValueError("Não foi possível verificar a receita 113 para a atualização anterior.")
    identity = flash.fast.digest(str(root).encode("utf8"))[:24]
    parent = (Path.home() / ".cache/pokemon-blue-android/fontes" / identity).resolve()
    return launcher.recipe_checkout(parent, revision)


def apply_legacy_bridge(root):
    recipe = bridge_recipe(root)
    revision = flash.BASES[113]
    subprocess.run([sys.executable, str(recipe / "scripts/android/world_source_update.py"),
                    str(root), "113", revision], cwd=recipe, check=True)
    current = current_install(root)
    if not current or current["source_update"]["release"] != 113 or current["revision"] != revision:
        raise ValueError("A atualização anterior 113 não foi concluída.")
    print("Versão anterior atualizada para 113. Execute o atualizador novamente para receber Flash.")


def workflow(root, release, revision):
    root = root.absolute()
    if root.resolve() != root or not root.parent.is_dir() or root == ROOT or root.is_relative_to(ROOT):
        raise ValueError("Selecione uma pasta no armazenamento do jogo, separada da receita.")
    holder = root.with_name(root.name + "-Compilar-Fontes")
    previous = current_install(root)
    if previous:
        # Refuse independent preview before taking a lock or performing
        # recovery: its original tool is solely responsible for its writes.
        flash.refuse_independent_preview(previous)
        recovery = root / RECOVERY_FILE
        if recovery.exists() or recovery.is_symlink():
            flash.refuse_independent_preview(previous, recovery_plan(root))
            with update_lock(root):
                pending = recovery_plan(root)
                if pending:
                    flash.refuse_independent_preview(current_install(root), pending)
                    baseline = pending.get("baseline")
                    if baseline in (FAST_JOURNAL, flash.JOURNAL):
                        allowed = FAST_WRITABLE if baseline == FAST_JOURNAL else flash.WRITABLE
                        if not pending["rows"].keys() <= allowed:
                            raise ValueError("O recibo rápido inclui arquivos fora do delta auditado.")
                        backup = backup_base(root)
                    else:
                        if holder.resolve() != holder:
                            raise ValueError("Conclua a operação original antes de prosseguir.")
                        backup = holder / "backup"
                    recover_under_lock(root, backup, pending)
            previous = current_install(root)
    if previous:
        flash.refuse_independent_preview(previous)
    if previous and previous["source_update"]["release"] >= release:
        if previous["source_update"]["release"] == release and previous["revision"] == revision:
            if release >= flash.FIRST:
                flash.verify_target(ROOT, revision)
                flash.verify_current_flash(root, previous)
            print("O jogo já está atualizado:", revision)
            return
        raise ValueError("A receita disponível é anterior à instalação ou tem uma identidade diferente.")
    if previous:
        if release >= flash.FIRST:
            if flash.needs_legacy_bridge(root, previous):
                flash.verify_target(ROOT, revision)
                apply_legacy_bridge(root)
                return
            count, size = flash.no_copy_update(root, ROOT, release, revision, previous)
        else:
            count, size = no_copy_update(root, ROOT, release, revision, previous)
        print(f"Atualização rápida verificada: {count} arquivos ({size:,} bytes), sem copiar o jogo.")
        print(f"Instalação verificada: {root / 'Game.exe'}")
        return
    if holder.resolve() != holder:
        raise ValueError("Pasta de compilação indireta.")
    identity = {"schema": 1, "target": str(root), "release": release, "revision": revision, "baseline": None}
    if not holder.exists():
        prepare(root, holder, identity, previous)
    elif not (holder / "receita.json").is_file() or json.loads((holder / "receita.json").read_bytes()) != identity:
        raise ValueError("Pasta de compilação incompatível com a revisão ou instalação atual.")
    if not finish(root, holder, identity, previous):
        error = holder / "game/Data/blue-android-error.txt"
        if error.is_file():
            report = error.read_text("utf8", errors="replace").splitlines()
            if report:
                raise RuntimeError(f"Compilação no JoiPlay falhou: {report[0]}. Consulte {error}.")
        print(f"Abra só para compilar no JoiPlay: {holder / 'game/Game.exe'}")
        print("Depois que o jogo fechar, execute ATUALIZAR-ANDROID.py novamente.")
        return
    # A completed workspace is no longer needed. Never touch the installed
    # folder or profiles outside this dedicated sibling.
    clear_finished_workspace(holder)
    print(f"Instalação verificada: {root / 'Game.exe'}")


def main():
    if len(sys.argv) != 4:
        raise ValueError("Execute ATUALIZAR-ANDROID.py.")
    root, version, revision = Path(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    if version < 1 or not SHA.fullmatch(revision) or head != revision:
        raise ValueError("A atualização requer a revisão publicada da receita.")
    workflow(root, version, revision)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, RuntimeError, subprocess.SubprocessError) as error:
        print("INSTALAÇÃO NÃO CONCLUÍDA:", error, file=sys.stderr)
        sys.exit(1)
