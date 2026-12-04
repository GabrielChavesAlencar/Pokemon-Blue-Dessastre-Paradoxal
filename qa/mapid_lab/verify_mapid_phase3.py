"""Exercise the real portable setup on a disposable Windows Actions runner."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from kanto_native_start import run as play_new_and_continue
from scripts.mapid_windows import deployment as d
from verify_installed_mapid_windows import smoke

REPOSITORY = "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal"
BRANCH = "refs/heads/qa/mapid-windows-phase3"
BASELINE = "301ae9712d4f85a8826deb05cab256816576dac7"
OLD_BYTES = b"interrupted unverified MapID Lab staging"


def run_setup(exe, *options, status=0, env=None):
    result = subprocess.run([str(exe), *options], env=env, cwd=exe.parent, timeout=2400,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, encoding="utf-8", errors="replace")
    print(result.stdout, end="", flush=True)
    d.need(result.returncode == status, f"{exe.name} returned {result.returncode}, expected {status}")
    return result.stdout


def verify_current(root, revision):
    current = d.read_state(root)["current"]
    d.need(current["revision"] == revision, "wrong active Lab revision")
    d.verify(root / "versions" / revision, revision, current["manifest_sha256"])
    return current


def stamps(folder):
    return {p.relative_to(folder).as_posix(): (p.stat().st_size, p.stat().st_mtime_ns)
            for p in folder.rglob("*") if p.is_file()}


def smoke_installed(exe, root, tmp, mesa, revision):
    game = root / "versions" / revision / "runtime"
    fixtures = []
    try:
        for source in (mesa / "x64").glob("*.dll"):
            target = d.plain(game / source.name)
            with target.open("xb") as out:
                fixtures.append(target)
                with source.open("rb") as stream:
                    shutil.copyfileobj(stream, out)
        d.need(any(p.name == "opengl32.dll" for p in fixtures), "runner renderer missing")
        smoke(exe, game, tmp, revision)
        print(f"MAPID_PHASE3_NATIVE_WINDOW_OK revision={revision}", flush=True)
    finally:
        for path in fixtures:
            deadline = time.monotonic() + 5
            while True:
                try:
                    path.unlink()
                    break
                except PermissionError:
                    if time.monotonic() >= deadline:
                        raise
                    time.sleep(.10)
    verify_current(root, revision)
    # The launcher needs the runner's real LocalAppData to locate the Lab.
    # Retire only the clean smoke profile, under the same disposable root.
    for home in {Path(os.environ[key]).resolve(strict=True) for key in ("APPDATA", "LOCALAPPDATA")}:
        namespace = d.all_parents(home / "Blue MapID Lab")
        if namespace.exists():
            retained = d.plain(home / f"Blue MapID Lab phase3-smoke-{revision}")
            d.need(not retained.exists() and namespace.is_dir(), "unexpected smoke profile")
            namespace.rename(retained)


@contextmanager
def block_pointer_move(path):
    # The real process may read the old pointer, while the filesystem refuses
    # atomic replacement until this handle closes.
    import ctypes
    from ctypes import wintypes

    api = ctypes.WinDLL("kernel32", use_last_error=True)
    api.CreateFileW.argtypes = (wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID,
                               wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE)
    api.CreateFileW.restype = wintypes.HANDLE
    api.CloseHandle.argtypes = (wintypes.HANDLE,)
    handle = api.CreateFileW(str(path), 0x80000000, 1, None, 3, 0, None)
    if handle == ctypes.c_void_p(-1).value:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        yield
    finally:
        api.CloseHandle(handle)


def old_install_controls(exe, candidate, root, revision):
    before = (root / "state.json").read_bytes()
    version = root / "versions" / BASELINE
    original_stamps = stamps(version)
    line = run_setup(exe, "--install").strip()
    d.need(line == f"MAPID_SETUP_EXE_INSTALL_UNCHANGED revision={BASELINE} downloads=0" and
           stamps(version) == original_stamps and (root / "state.json").read_bytes() == before,
           "identical install touched files or state")
    print("MAPID_PHASE3_REPEAT_OK downloads=0 writes=0", flush=True)
    refusal = run_setup(candidate, "--play", status=17)
    d.need("BLUE_MAPID_SETUP_REFUSED: Instale esta " in refusal and " antes de jogar." in refusal,
           "incompatible launcher was not refused")
    changed = version / "runtime/Data/Map347.rxdata"
    raw = changed.read_bytes()
    try:
        changed.write_bytes(raw + b"QA tamper")
        refusal = run_setup(exe, "--install", status=17)
        d.need("Data/Map347.rxdata" in refusal and "MAPID_SETUP_EXE_INSTALL_UNCHANGED" not in refusal,
               "non-entrypoint installed map tampering was accepted")
    finally:
        changed.write_bytes(raw)
    d.need((root / "state.json").read_bytes() == before, "a refused command changed active state")
    verify_current(root, BASELINE)
    print(f"MAPID_PHASE3_INTEGRITY_OK tampered_map_refused=1 incompatible={revision} state_preserved=1",
          flush=True)


def interrupted_download(exe, cache, root):
    tool, = cache.glob("git-*.zip")
    held = tool.with_suffix(".qa-held")
    d.need(not held.exists(), "unexpected tool cache control file")
    pin = d.digest(tool)
    before = (root / "state.json").read_bytes()
    tool.rename(held)
    try:
        log = run_setup(exe, "--install", status=17,
                        env={**os.environ, "BLUE_MAPID_QA_INTERRUPT_DOWNLOAD": "git"})
        d.need("MAPID_PHASE3_PARTIAL_DOWNLOAD bytes=" in log and not tool.exists() and
               not list(cache.glob("git-*.part")) and d.digest(held) == pin,
               "partial official transfer was promoted or changed verified archive")
    finally:
        held.rename(tool)
    d.need((root / "state.json").read_bytes() == before, "partial download changed active pointer")
    verify_current(root, BASELINE)
    print("MAPID_PHASE3_DOWNLOAD_INTERRUPTION_OK verified_promotion=0 previous_intact=1", flush=True)


def update_with_failed_swap(old_exe, new_exe, root, cache, tmp, mesa, revision):
    state_file = root / "state.json"
    before = state_file.read_bytes()
    old = verify_current(root, BASELINE)
    old_stamps = stamps(root / "versions" / BASELINE)
    archives = cache / "source-archives"
    before_cache = stamps(archives)
    d.need(len(before_cache) == 2, "missing original hash-pinned archive cache")
    incoming = root / "incoming" / revision / "runtime/Data"
    incoming.mkdir(parents=True)
    (incoming / "Map347.rxdata").write_bytes(OLD_BYTES)
    with block_pointer_move(state_file):
        log = run_setup(new_exe, "--install", status=17)
    destination = root / "versions" / revision
    journal = root / f"pending-{revision}.json"
    d.need("MAPID_SETUP_PINNED_ARCHIVE_CACHE johto=1 frlg=1" in log and
           "PermissionError" in log and "state.json" in log and
           state_file.read_bytes() == before and destination.is_dir(),
           "did not reach a blocked atomic pointer switch after reusing official archives")
    d.need(stamps(archives) == before_cache, "unchanged donor archives were rewritten")
    retained, = (root / "incoming").glob("retained-*")
    d.need((retained / "staging/runtime/Data/Map347.rxdata").read_bytes() == OLD_BYTES and
           not (retained / "staging/manifest.json").exists(), "old incoming was modified or trusted")
    pending = json.loads(journal.read_bytes())
    d.need(pending["prior"] == old, "pending switch is missing the previous verified revision")
    d.verify(destination, revision, pending["pin"])
    d.need((destination / "runtime/Data/Map347.rxdata").read_bytes() != OLD_BYTES,
           "unverified incoming data entered the candidate")
    candidate_stamps = stamps(destination)
    print("MAPID_PHASE3_WIN183_OK old_bytes_preserved=1 untrusted_bytes_reused=0", flush=True)
    smoke_installed(old_exe, root, tmp, mesa, BASELINE)
    print("MAPID_PHASE3_SWAP_FAILURE_OK previous_plays=1 pointer_unchanged=1", flush=True)
    log = run_setup(new_exe, "--install")
    current = verify_current(root, revision)
    d.need("MAPID_SETUP_RUNTIME_RESUMED updated" in log and "donor_downloads=0 builds=0" in log and
           not journal.exists() and current["manifest_sha256"] == pending["pin"] and
           d.read_state(root)["previous"] == old and stamps(root / "versions" / BASELINE) == old_stamps and
           stamps(destination) == candidate_stamps, "recovery did not reuse the verified runtime unchanged")
    print("MAPID_PHASE3_UPDATE_OK archives_reused=2 candidate_moved=1 recovery_builds=0 recovery_runtime_writes=0",
          flush=True)


def run():
    tmp = Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    revision = d.version(os.environ["GITHUB_SHA"])
    d.need(os.name == "nt" and os.environ.get("GITHUB_ACTIONS") == "true" and
           os.environ.get("GITHUB_REPOSITORY") == REPOSITORY and
           os.environ.get("GITHUB_REF") in (BRANCH, "refs/heads/qa/mapid-regional-travel-johto", "refs/heads/qa/mapid-regional-travel-hoenn", "refs/heads/qa/mapid-regional-travel-sinnoh", "refs/heads/qa/mapid-regional-travel-unova", "refs/heads/qa/mapid-regional-travel-kalos", "refs/heads/qa/mapid-five-starts-install") and
           revision != BASELINE,
           "phase 3 verifier runs only on the official disposable Windows runner")
    local = Path(os.environ["LOCALAPPDATA"]).resolve(strict=True)
    roaming = Path(os.environ["APPDATA"]).resolve(strict=True)
    root = local / "BlueMapIDLabDeployment"
    cache = local / "BlueMapIDLabSetupCache"
    old, new, fault = (tmp / name for name in ("Blue-MapID-Baseline.exe", "Blue-MapID-Lab.exe",
                                                "Blue-MapID-Download-QA.exe"))
    mesa = tmp / "blue-mapid-play-mesa"
    for path in (root, cache, roaming / "Blue MapID Lab", local / "Blue MapID Lab"):
        d.need(not os.path.lexists(path), "phase 3 requires a clean profile")
    outside = {}
    for parent, directory, name in (
        (local, "PokemonBlueDessastreParadoxal", "Blue-Story.exe"),
        (roaming, "Blue-Story", "File A.rxdata"),
        (local, "Blue-Story-Other-Region", "MapInfos.rxdata"),
    ):
        folder = parent / directory
        folder.mkdir()
        sentinel = folder / name
        sentinel.write_bytes(b"isolated outside-profile sentinel")
        outside[folder] = (d.digest(sentinel), stamps(folder))
    final_only = "--final-only" in sys.argv
    first_exe, first_revision = (new, revision) if final_only else (old, BASELINE)
    output = run_setup(first_exe, "--install")
    verify_current(root, first_revision)
    d.need("MAPID_SETUP_SHARED_RECIPE_990_STAGED maps=990" in output and
           "MAPID_SETUP_RUNTIME_COMPILED_NO_QA maps=990" in output and
           f"MAPID_SETUP_EXE_INSTALL_OK revision={first_revision}" in output,
           "clean executable install did not use the verified recipe")
    if os.environ["GITHUB_REF"] == "refs/heads/qa/mapid-five-starts-install":
        d.need("MAPID_SETUP_FIVE_STARTS_ADAPTER_STAGED johto=1002 hoenn=2000 sinnoh=3002 qa_hooks=0" in output,
               "the installed runtime lacks the exact New Game adapter")
    print("MAPID_PHASE3_CLEAN_INSTALL_OK maps=990", flush=True)
    if not final_only:
        old_install_controls(old, new, root, revision)
        interrupted_download(fault, cache, root)
        update_with_failed_swap(old, new, root, cache, tmp, mesa, revision)
        run_setup(new, "--install")
    # The existing SDL smoke proof creates its own temp directory per invocation.
    final_smoke = tmp / "phase3-active-smoke"
    final_smoke.mkdir()
    smoke_installed(new, root, final_smoke, mesa, revision)
    print("MAPID_PHASE3_ACTIVE_LAUNCHER_OK native_sdl_window=1", flush=True)
    play_new_and_continue(root, tmp, mesa, revision)
    for folder, (expected_hash, expected_stamps) in outside.items():
        item, = folder.iterdir()
        d.need(d.digest(item) == expected_hash and stamps(folder) == expected_stamps,
               "outside profile or installation changed")
    print(f"MAPID_PHASE3_COMPLETE revision={revision} external_unchanged=3 "
          f"exe_sha256={d.digest(new)} published=0", flush=True)


if __name__ == "__main__":
    run()
