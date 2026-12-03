"""Exercise two provenance-bound synthetic migrations on the hosted Windows runner."""
import contextlib
import json
import os
from pathlib import Path
import secrets
import sys
import time
import zlib

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from crash_recovery import exercise
from kanto_reindexed_continue import physical_space
from kanto_synthetic_save import OLD_REV, PROFILE_K04, PROFILE_K06, fixture_data
from migration import NATIVE_SLOT, VERSION, digest, install, rollback
from projection import Source
from registry import RegistryError, need
from scripts.mapid_windows.deployment import all_parents, plain
from scripts.official_rules.prepare_restore import Marshal, RubyString, dump
from server.ruby_marshal import loads, text
from windows_owned_job import OwnedWindowsJob, windows_for

BRANCH = "refs/heads/qa/mapid-windows-phase2"
FILE = "File A.rxdata"
CASES = {PROFILE_K04: (86, 604, 347, 12, 20, "Route 9", 165),
         PROFILE_K06: (125, 276, 598, 6, 9, "Celadon Diner", 182)}
RENDERER = ("opengl32.dll", "libglapi.dll", "libgallium_wgl.dll")


def profile_origin(game, profile):
    source, old, _, _, _, label, count = CASES[profile]
    data = game / "Data"
    install_path = data / "blue-kanto-install.json" if profile == PROFILE_K06 else game / "Kanto pilot.json"
    catalog = json.loads(plain(install_path).read_bytes())
    need(isinstance(catalog.get("maps"), dict) and len(catalog["maps"]) == count and
         catalog["maps"].get(str(source)) == old and catalog["maps"].get("88") == 606,
         f"{profile}: legacy manifest lacks the exact Kanto ownership")
    index_path = plain(data / "MapInfos.rxdata")
    index = loads(index_path.read_bytes())
    need(isinstance(index, dict) and len(index) == 207 + count and
         text(index[old].attrs["@name"]) == label and
         "Rock Tunnel" in text(index[606].attrs["@name"]), f"{profile}: legacy map name/index changed")
    files = [install_path, index_path, data / f"Map{old:03}.rxdata", data / "Map606.rxdata"]
    return {file.relative_to(game).as_posix(): digest(plain(file).read_bytes()) for file in files}


def receipt(profile, origin, data):
    return {"schema": "mapid-phase2-native-fixture-v1", "profile": profile,
            "revision": OLD_REV, "fixture_scripts_revision": os.environ["GITHUB_SHA"],
            "origin_files": origin, "slot_sha256": digest(data)}


def verify_receipt(claim, profile, origin, original, projection):
    need(profile in CASES and claim == receipt(profile, origin, original),
         "unverified profile, revision, source files or save bytes")
    _, old, new, x, y, _, _ = CASES[profile]
    need(projection.reference({"profile": profile, "revision": OLD_REV,
                               "role": "region-start", "value": [old, x, y]}) == [new, x, y] and
         projection.reference({"profile": profile, "revision": OLD_REV,
                               "role": "respawn", "value": [606, 7, 8]}) == [349, 7, 8],
         "typed legacy owner/position projection changed")


def inject(raw):
    archive = Marshal(raw)
    rows = archive.read()
    main, = [entry for entry in rows if entry[1] == b"Main"]
    script = zlib.decompress(main[2]).decode("utf-8")
    anchor = "    Game.set_up_system"
    need(archive.i == len(raw) and script.count(anchor) == 1, "unexpected native Main bootstrap")
    payload = '''
    begin
      load "Data/migration_phase2_native.rb"
      BlueMapIDPhase2.run
    rescue Exception => error
      File.binwrite(File.join(ENV.fetch("BLUE_PHASE2_ROOT"),"error.txt"),error.full_message)
      exit! 1
    end
    exit
'''
    main[2] = RubyString(zlib.compress(script.replace(anchor, anchor + payload).encode("utf-8")))
    return b"\x04\x08" + dump(rows)


@contextlib.contextmanager
def native_hooks(game, mesa):
    script = plain(game / "Data/Scripts.rxdata")
    original = script.read_bytes()
    additions = []
    payload = plain(game / "Data/migration_phase2_native.rb")
    try:
        pairs = [(payload, Path(__file__).with_suffix(".rb"))]
        pairs.extend((plain(game / name), plain(mesa / "x64" / name))
                     for name in RENDERER if (mesa / "x64" / name).is_file())
        need(any(dst.name == "opengl32.dll" for dst, _ in pairs), "verified renderer is missing")
        for destination, source in pairs:
            with destination.open("xb") as stream:
                additions.append(destination)
                stream.write(source.read_bytes())
        script.write_bytes(inject(original))
        yield
    finally:
        script.write_bytes(original)
        for file in reversed(additions):
            for retry in range(15):
                try:
                    file.unlink()
                    break
                except PermissionError:
                    if retry == 14:
                        raise
                    time.sleep(.15)
        need(script.read_bytes() == original, "native bootstrap not restored")


class NativeCase:
    def __init__(self, root, profile):
        self.root = root
        self.profile = profile
        self.nonce = secrets.token_hex(16)
        self.root.mkdir()
        for name in ("seed", "candidate", "sealed", "continue-migrated", "continue-restored",
                     "roaming", "local", "home", "mapid-w06-model-phase2", "blue-mapid-w06c-phase2"):
            (self.root / name).mkdir()

    def text(self, name):
        path = self.root / name
        if not path.is_file():
            return None
        value = path.read_text(encoding="ascii").strip()
        prefix = self.nonce + ","
        need(value.startswith(prefix), "native witness lacks this case's nonce")
        return value[len(prefix):]

    def boot(self, game, mode, party=None):
        env = {key: value for key, value in os.environ.items()
               if not any(word in key.upper() for word in ("TOKEN", "SECRET", "PASSWORD"))}
        env.update(BLUE_PHASE2_ROOT=str(self.root), BLUE_PHASE2_PROFILE=self.profile,
                   BLUE_PHASE2_NONCE=self.nonce, BLUE_PHASE2_MODE=mode, BLUE_PHASE2_PARTY=str(party or 0),
                   APPDATA=str(self.root / "roaming"), LOCALAPPDATA=str(self.root / "local"),
                   USERPROFILE=str(self.root / "home"), GALLIUM_DRIVER="llvmpipe", ALSOFT_DRIVERS="null")
        ready = party is None
        compile_only = mode == "compile-legacy"
        request = game / "Data/blue-compile-request.txt"
        need(request.is_file() == compile_only, f"unexpected compile request in {mode}")
        log = self.root / f"{mode}.log"
        deadline = time.monotonic() + (250 if compile_only else 85)
        with log.open("xb") as output, OwnedWindowsJob() as job:
            pid = job.start(game / "Game.exe", game, env, output, ())
            try:
                while time.monotonic() < deadline:
                    error = self.root / "error.txt"
                    if error.is_file():
                        raise RuntimeError(error.read_text(encoding="utf-8", errors="replace")[-9000:])
                    exit_code = job.poll(100)
                    if exit_code is not None:
                        break
                    windows = windows_for({pid})
                    need(not any(w["type"] == "dialog" for w in windows),
                         f"native {mode} error dialog: {windows!r}")
                    if not ready and self.text("ready.txt") == "File A,0":
                        time.sleep(.55)
                        physical_space(job, pid, game, self.root / mode / FILE)
                        ready = True
                else:
                    raise RuntimeError(f"native {mode} timeout")
                if compile_only:
                    need(exit_code == 0 and not request.exists() and
                         (game / "Data/PluginScripts.rxdata").is_file() and
                         not (self.root / "seed" / FILE).exists(),
                         "legacy compile did not complete without a save")
                    return "compiled"
                result = self.text(mode + ".txt")
                if exit_code == 0 and result is not None:
                    if party is not None:
                        need(ready and self.text("choice.txt") == "File A,0",
                             "native Continue did not select the verified slot")
                        for name in ("ready.txt", "choice.txt"):
                            (self.root / name).unlink()
                    return result
                raise RuntimeError(f"native {mode} exited {exit_code}: " +
                                   log.read_text(encoding="utf-8", errors="replace")[-9000:])
            finally:
                if job.pids():
                    job.stop()


def run_profile(runner, integrated, legacy, mesa, profile, projection):
    case = NativeCase(runner / ("blue-mapid-phase2-" + profile), profile)
    _, old, new, x, y, _, _ = CASES[profile]
    staged = profile_origin(legacy, profile)
    original_slot = case.root / "seed" / FILE
    with native_hooks(legacy, mesa):
        case.boot(legacy, "compile-legacy")
        origin = profile_origin(legacy, profile)
        catalog, = (name for name in staged if name.endswith(".json"))
        need(staged.keys() == origin.keys() and staged[catalog] == origin[catalog],
             "legacy compilation changed the fixture ownership manifest")
        changed = [name for name in origin if origin[name] != staged[name]]
        print(f"MAPID_PHASE2_LEGACY_COMPILED profile={profile} "
              f"compiled_evidence={','.join(changed) or 'unchanged'}", flush=True)
        witness = case.boot(legacy, "seed")
    prefix = f"{old},{x},{y},"
    need(witness.startswith(prefix), "legacy seed coordinates did not match receipt")
    party_id = int(witness[len(prefix):])
    original = plain(original_slot).read_bytes()
    need(profile_origin(legacy, profile) == origin, "legacy map evidence changed while producing the slot")

    claim = receipt(profile, origin, original)
    wrong_profile = PROFILE_K04 if profile == PROFILE_K06 else PROFILE_K06
    rejected = (None, {**claim, "profile": wrong_profile}, {**claim, "revision": "0" * 40},
                {**claim, "slot_sha256": "0" * 64}, {**claim, "origin_files": {}})
    for wrong in rejected:
        try:
            verify_receipt(wrong, profile, origin, original, projection)
        except RegistryError:
            pass
        else:
            raise RegistryError("unverified receipt accepted")
        need(original_slot.read_bytes() == original and not any((case.root / "candidate").iterdir()) and
             not any((case.root / "sealed").iterdir()), "receipt refusal wrote candidate or original state")
    verify_receipt(claim, profile, origin, original_slot.read_bytes(), projection)
    print(f"MAPID_PHASE2_SEED_OK profile={profile} map={old} receipt_refusals=5", flush=True)
    (case.root / "provenance.json").write_text(json.dumps(claim, sort_keys=True), encoding="utf-8")
    with (case.root / "sealed" / FILE).open("xb") as output:
        output.write(original)
    tx = case.root / "mapid-w06-model-phase2"
    (tx / ".mapid-lab-synthetic").write_text(VERSION, encoding="ascii")
    active = tx / NATIVE_SLOT
    active.write_bytes(original)
    with native_hooks(integrated, mesa):
        expected = f"{new},{x},{y},{party_id}"
        need(case.boot(integrated, "translate") == expected, "destination or party changed in native translation")
        candidate = plain(case.root / "candidate" / FILE).read_bytes()
        need(candidate != original and active.read_bytes() == original, "transformation wrote the original or made no change")
        need(install(tx, digest(original), candidate, name=NATIVE_SLOT) == "installed" and
             active.read_bytes() == candidate, "native transaction did not commit candidate")
        try:
            install(tx, digest(original), candidate, name=NATIVE_SLOT)
        except RegistryError:
            pass
        else:
            raise RegistryError("duplicate migration was not refused")
        need((tx / "synthetic.backup").read_bytes() == original and active.read_bytes() == candidate,
             "duplicate run changed backup or candidate")
        visible = case.root / "continue-migrated" / FILE
        visible.write_bytes(active.read_bytes())
        need(case.boot(integrated, "continue-migrated", party_id) == expected and
             visible.read_bytes() == active.read_bytes() == candidate,
             "migrated File A changed during Continue")

    recovery = exercise(case.root / "blue-mapid-w06c-phase2", original, candidate)
    need(len(recovery["phases"]) == 3 and len(recovery["controls"]) == 5,
         "missing native-byte crash recovery or fail-closed cases")
    need(rollback(tx, name=NATIVE_SLOT) == "restored" and rollback(tx, name=NATIVE_SLOT) == "already_original",
         "exact or idempotent rollback did not finish")
    visible = case.root / "continue-restored" / FILE
    visible.write_bytes(active.read_bytes())
    need(profile_origin(legacy, profile) == origin, "original must reopen in the attested legacy runtime")
    with native_hooks(legacy, mesa):
        need(case.boot(legacy, "continue-restored", party_id) == f"{old},{x},{y},{party_id}",
             "restored File A did not reopen in the original fixture runtime")
    need(visible.read_bytes() == active.read_bytes() == original_slot.read_bytes() == original and
         (tx / "synthetic.backup").read_bytes() == original, "rollback or Continue changed original bytes")
    print(f"MAPID_PHASE2_NATIVE_PROFILE_OK profile={profile} revision={OLD_REV} old={old} new={new} "
          "continues=2 refusals=5 crash_phases=3 controls=5 rollback_exact=1 party_preserved=1", flush=True)


@contextlib.contextmanager
def short_runtime(game, name):
    # mkxp resolves assets before Ruby starts. Keep its path short in the
    # verified checkout, just as the portable compiler does.
    target = plain(ROOT.parent / name)
    need(not os.path.lexists(target), "short QA runtime path already occupied")
    os.rename(game, target)
    try:
        yield target
    finally:
        os.rename(target, game)


def run(runner, integrated, k04, k06, mesa):
    actual_runner = Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    work = (ROOT / ".blue-work").resolve(strict=True)
    need(os.name == "nt" and os.getenv("GITHUB_ACTIONS") == "true" and os.getenv("GITHUB_REF") == BRANCH and
         ROOT == ROOT.parent / "project" and ROOT.parent.name.startswith("recipe-") and
         runner == actual_runner and mesa == ROOT.parent / "scratch/verified-ci-mesa" and
         all(all_parents(path).resolve(strict=True) == path and path.is_relative_to(work)
             for path in (integrated, k04, k06)),
         "native saves are restricted to a hosted isolated branch and workspace")
    projection = fixture_data()
    with short_runtime(integrated, "run") as game:
        with short_runtime(k04, "legacy") as legacy:
            run_profile(runner, game, legacy, mesa, PROFILE_K04, projection)
        with short_runtime(k06, "legacy") as legacy:
            run_profile(runner, game, legacy, mesa, PROFILE_K06, projection)
