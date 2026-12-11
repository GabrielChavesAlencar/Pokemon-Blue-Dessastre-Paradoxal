"""Run the exact H09/H11 source migration and synthetic native save QA in CI."""
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import zlib

CASES = {
    "H09_WRITER": (54, "a33ad5278f08cd742c7ccbf8d017dee07f708672"),
    "H11_READER": (63, "8a464ce4e29b3dce12640223af05452f426223c1"),
}
REGIONS = ("KANTO", "HOENN", "DECADES")
WORK = Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
PRODUCT = Path.cwd().resolve()
GAME = WORK / "BlueLegacyRecipe"
FIXTURES = WORK / "kalos-legacy-fixtures"
MESA = WORK / "world-source-mesa"
THIS = Path(__file__).resolve().parent
assert os.environ.get("GITHUB_ACTIONS") == "true"
sys.path[:0] = [str(PRODUCT), str(PRODUCT / "scripts/regions"), str(PRODUCT / "scripts/official_rules")]
from prepare_restore import Marshal, RubyString, dump
from scripts.android import package, world_source_update as update
from scripts.android.source_update import compiler_config, write_compiler_ini
from qa_k04_migration import save_namespace_valid


def mesa_copy(game):
    files = []
    for src in MESA.rglob("*.dll"):
        dst = game / src.name
        if src.parent.name.lower() == "x64" and not dst.exists():
            shutil.copyfile(src, dst)
            files.append(dst)
    assert files
    return files


def boot(game, profile, mode_env, stop, limit):
    profile.mkdir()
    env = {**os.environ, **mode_env, "APPDATA": str(profile), "LOCALAPPDATA": str(profile)}
    for i in range(2):
        with (profile / f"engine-{i}.log").open("wb") as out:
            try:
                done = subprocess.run([str(game / "Game.exe"), "debug"], cwd=game, env=env,
                                      stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT,
                                      timeout=limit, check=False)
                code = done.returncode
            except subprocess.TimeoutExpired:
                code = "timeout"
        if stop():
            return code
    raise RuntimeError(f"No native receipt after two attempts (exit {code})")


def exact_install(release, revision):
    args = [sys.executable, "scripts/android/world_source_update.py", str(GAME), str(release), revision]
    subprocess.run(args, check=True)
    staged = GAME.with_name(GAME.name + "-Compilar-Fontes") / "game"
    assert staged.is_dir()
    dlls = mesa_copy(staged)
    proof = staged / update.COMPILED
    boot(staged, WORK / f"kalos-compile-{release}", {}, proof.is_file, 170)
    for dll in dlls:
        dll.unlink()
    subprocess.run(args, check=True)
    receipt = update.current_install(GAME)
    assert (receipt["revision"], receipt["source_update"]["release"]) == (revision, release)
    package.verify_regions(GAME, allow_celadon=True)
    print(f"KALOS_LEGACY_SOURCE_INSTALL_OK:{release}", flush=True)


def native(role):
    copy = WORK / ("KalosLegacyEngine-" + role)
    assert not copy.exists()
    shutil.copytree(GAME, copy)
    mesa_copy(copy)
    path = copy / "mkxp.json"
    namespace = "Kalos Synthetic " + role
    path.write_text(compiler_config(path.read_text(encoding="utf-8-sig"), namespace), encoding="utf8")
    assert save_namespace_valid(copy, namespace)
    write_compiler_ini(copy)
    source = copy / "Data/Scripts.rxdata"
    rows = Marshal(source.read_bytes()).read()
    main = next(r for r in rows if r[1] == b"Main")
    script = zlib.decompress(main[2]).decode("utf8")
    needle = "    Game.set_up_system"
    assert script.count(needle) == 1
    hook = """    begin
      load "Data/kalos-legacy-native.rb"
      KalosLegacyNativeQA.run
    rescue Exception => error
      File.write("Data/kalos-legacy-error.txt",error.full_message)
      exit! 1
    end
    exit
"""
    main[2] = RubyString(zlib.compress(script.replace(needle, hook + needle).encode("utf8")))
    source.write_bytes(b"\x04\x08" + dump(rows))
    shutil.copyfile(THIS / "legacy_exact.rb", copy / "Data/kalos-legacy-native.rb")
    err = copy / "Data/kalos-legacy-error.txt"
    for region in REGIONS:
        report = FIXTURES / f"{role}-{region}.report"
        assert not report.exists() and not err.exists()
        env = {"KALOS_LEGACY_QA_SCRATCH": str(FIXTURES), "KALOS_LEGACY_QA_ROLE": role,
               "KALOS_LEGACY_QA_REGION": region}
        code = boot(copy, WORK / f"kalos-save-{role}-{region}", env,
                    lambda: report.is_file() or err.is_file(), 160)
        if err.is_file():
            diagnostic = err.read_text("utf8", errors="replace")[:16000]
            kind = re.findall(r"\((\w*Error|Errno::\w+)\)", diagnostic)
            frames = re.findall(r"kalos-legacy-native\.rb:(\d+)", diagnostic)
            msg = re.search(r"Kalos legacy save QA: ([\w ]{1,100})", diagnostic)
            raise RuntimeError(f"{role} {region}: {msg[1] if msg else kind[:1]}; QA lines={frames[:6]}")
        marker = f"KALOS_LEGACY_{role}_OK:{region}"
        assert code == 0 and report.read_text("ascii") == marker
        print(marker, flush=True)


def digest_all():
    paths = [FIXTURES / f"{r}.{ext}" for r in REGIONS for ext in ("save", "expected")]
    assert all(p.is_file() and 0 < p.stat().st_size < 64 * 1024 * 1024 for p in paths)
    return "\n".join(hashlib.sha256(p.read_bytes()).hexdigest() for p in paths)


if __name__ == "__main__":
    role = sys.argv[1]
    release, revision = CASES[role]
    assert subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip() == revision
    manifest = FIXTURES / "synthetic-fixture-digest.txt"
    if role == "H09_WRITER":
        assert not GAME.exists()
        FIXTURES.mkdir()
    else:
        assert update.current_install(GAME)["revision"] == CASES["H09_WRITER"][1]
        assert digest_all() == manifest.read_text("ascii")
    exact_install(release, revision)
    native(role)
    if role == "H09_WRITER":
        manifest.write_text(digest_all(), encoding="ascii")
    else:
        assert digest_all() == manifest.read_text("ascii")
        print("KALOS_LEGACY_H09_TO_H11_SYNTHETIC_NATIVE_SAVE_OK:3", flush=True)
