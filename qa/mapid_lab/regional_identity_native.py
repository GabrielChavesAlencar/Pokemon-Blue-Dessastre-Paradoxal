"""Use the installed Game.exe and native input to prove six regional protagonist profiles."""
from hashlib import sha256
import os
from pathlib import Path
import secrets
import sys
import time
import zlib

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.mapid_windows import deployment as d
from scripts.official_rules.prepare_restore import Marshal, RubyString, dump
from kanto_native_opening import Opening
from kanto_reindexed_continue import physical_key, physical_space
from windows_owned_job import OwnedWindowsJob
from native_title_retry import MAX_TITLE_ATTEMPTS, PreTitleWindowLost, assert_owned_save, safe_pre_title
from mapid_five_start_native import REPO, SAVE_DIR, wait


CASES = {"JOHTO": (2, (1002, 13, 34)),
         "HOENN": (3, (2004, 25, 6)),
         "SINNOH": (4, (3000, 9, 8))}
MARKER = "MAPID_REGIONAL_IDENTITY_NATIVE_OK"

def inject(raw):
    stream = Marshal(raw)
    rows = stream.read()
    entries = [r for r in rows if r[1] == b"Main"]
    d.need(stream.i == len(raw) and len(entries) == 1, "unexpected installed Main archive")
    entry = entries[0]
    source = zlib.decompress(entry[2]).decode("utf-8")
    anchor = "    # MAPID_PHYSICAL_RELEASE_PROVIDERS_BOUND"
    d.need(source.count(anchor) == 1 and "BlueMapIDRegionalIdentityQA" not in source, "invalid native bootstrap")
    hook = '''
    if ENV["BLUE_MAPID_IDENTITY_PROOF"]
      proof = ENV.fetch("BLUE_MAPID_IDENTITY_PROOF")
      nonce = ENV.fetch("BLUE_MAPID_IDENTITY_NONCE")
      begin
        File.binwrite(File.join(proof,"bootstrap.txt"),nonce + ",main_enter")
        load "Data/regional_identity_native.rb"
        File.binwrite(File.join(proof,"bootstrap.txt"),nonce + ",sidecar_loaded")
        BlueMapIDRegionalIdentityQA.install
        File.binwrite(File.join(proof,"bootstrap.txt"),nonce + ",observer_installed")
      rescue LoadError, SyntaxError, StandardError => error
        File.binwrite(File.join(proof,"error.txt"),error.full_message)
        exit! 1
      end
    end
'''
    entry[2] = RubyString(zlib.compress(source.replace(anchor, anchor + hook).encode("utf-8")))
    return b"\x04\x08" + dump(rows)


def enter_identity(opening, option):
    name = "AB"[option]
    index = int(opening.checkpoint("character", seconds=60))
    d.need(0 <= index < 24, "unexpected position in native character grid")
    time.sleep(.55)
    for _ in range(index // 2):
        opening.press(6)
    if index % 2:
        opening.press(2)
    # Advance only the owned character confirmation until the name UI
    # advertises readiness; no repeated input in the name UI after that.
    deadline = time.monotonic() + 25
    while time.monotonic() < deadline:
        opening.check_process()
        if opening.cue("name_grid") == "0":
            time.sleep(.45)
            if option:
                opening.press(6)  # B next to A in the upper-case grid.
            opening.press()
            d.need(opening.checkpoint("first_letter_tab", seconds=10) == "1",
                   "native letter was not accepted or the automatic lowercase fade did not complete")
            opening.press(8)
            opening.press(4, duration=.08)  # A/B share the first mode control; Left wraps to OK.
            opening.press()
            break
        if opening.cue("name_keyboard") is not None:
            time.sleep(.45)
            args = opening.job, opening.pid, opening.game, opening.slot
            ready = time.monotonic() + 8
            while time.monotonic() < ready:
                opening.check_process()
                space = opening.cue("keyboard_space")
                if space is not None:
                    d.need(space == "20", "unrecognized pre-typing keyboard input")
                    physical_key(*args, vk=0x08, scancode=0x0E)  # one witnessed confirmation Space only
                    d.need(opening.checkpoint("keyboard_cleared", seconds=8) == "empty",
                           "native Backspace did not return the keyboard to an empty field")
                    break
                if opening.cue("keyboard_ready") == "empty":
                    break
                time.sleep(.05)
            else:
                raise RuntimeError("Native keyboard did not show its initial live buffer")
            name = ("ax", "by")[option]
            scancodes = ((0x1E, 0x2D), (0x30, 0x15))[option]
            for i, (letter, code) in enumerate(zip(name, scancodes)):
                physical_key(*args, vk=ord(letter.upper()), scancode=code)
                marker = ("keyboard_prefix", "keyboard_full")[i]
                d.need(opening.checkpoint(marker, seconds=8) == name[:i + 1],
                       "native keyboard did not observe the exact typed text")
            physical_key(*args, vk=0x0D, scancode=0x1C)
            break
        if opening.cue("choice") is None:
            opening.press()
            time.sleep(.40)
        else:
            time.sleep(.10)  # No more character confirmation keys after native acceptance.
    else:
        raise RuntimeError("Native trainer name screen did not open")
    d.need(opening.checkpoint("choice") == str(index) and
           opening.checkpoint("typed_name", seconds=20) == name,
           "native character index or typed name differs")
    return name



def report_failure(case, nonce, job, region, option, mode, started):
    """Print bounded runner-only evidence before closing the owned process."""
    print(f"MAPID_IDENTITY_DIAGNOSTIC region={region} choice={option} mode={mode} "
          f"elapsed={time.monotonic() - started:.1f}s exit={job.poll(0)}", flush=True)
    for path in sorted(case.glob("*.txt"))[:24]:
        with path.open("rb") as stream:
            line = stream.read(2500).decode("utf-8", errors="replace").strip()
        if path.name == "error.txt":
            print(f"MAPID_IDENTITY_RUBY_ERROR {line}", flush=True)
        elif line.startswith(nonce + ","):
            print(f"MAPID_IDENTITY_CUE {path.stem}={line[len(nonce) + 1:]}", flush=True)
    log = case / "native.log"
    if log.is_file():
        with log.open("rb") as stream:
            stream.seek(max(0, log.stat().st_size - 5000))
            tail = stream.read(5000).decode("utf-8", errors="replace").strip()
        if tail:
            print(f"MAPID_IDENTITY_NATIVE_LOG {tail}", flush=True)


def one_case(game, proof, saves, region, option):
    menu, pos = CASES[region]
    coordinate = ",".join(map(str, pos))
    proof.mkdir()
    saves.mkdir(parents=True, exist_ok=False)
    slot = saves / "File A.rxdata"
    env = {k: v for k, v in os.environ.items()
           if not any(x in k.upper() for x in ("TOKEN", "SECRET", "PASSWORD"))}
    env.update(BLUE_MAPID_IDENTITY_SAVES=str(saves), BLUE_MAPID_IDENTITY_REGION=region,
               BLUE_MAPID_IDENTITY_OPTION=str(option), GALLIUM_DRIVER="llvmpipe",
               ALSOFT_DRIVERS="null")
    for mode in ("new", "continue"):
        expected_sha = digest if mode == "continue" else None
        for attempt in range(1, MAX_TITLE_ATTEMPTS + 1):
            assert_owned_save(saves, slot, expected_sha)
            attempt_root = proof if attempt == 1 else proof / f"retry-{mode}-{attempt}" / proof.name
            try:
                case = attempt_root / mode
                case.mkdir(parents=True)
                nonce = secrets.token_hex(16)
                runenv = {**env, "BLUE_MAPID_IDENTITY_PROOF": str(case),
                          "BLUE_MAPID_IDENTITY_NONCE": nonce, "BLUE_MAPID_IDENTITY_MODE": mode}
                if mode == "continue":
                    runenv["BLUE_MAPID_IDENTITY_SAVED"] = ident
                with (case / "native.log").open("xb") as log, OwnedWindowsJob() as job:
                    started = time.monotonic()
                    pid = job.start(game / "Game.exe", game, runenv, log, ())
                    opening = Opening(job, pid, game, saves, case, nonce)

                    def cue(key, expected=None, *, timeout=45, advance=False):
                        value = wait(job, pid, game, slot, case, nonce, key, expected=expected,
                                     timeout=timeout, advance_title=advance)
                        print(f"MAPID_IDENTITY_STAGE region={region} choice={option} mode={mode} stage={key}", flush=True)
                        return value

                    try:
                        safe_pre_title(wait, job, pid, game, slot, case, nonce,
                                       "New Game" if mode == "new" else "File A")
                        print(f"MAPID_IDENTITY_STAGE region={region} choice={option} mode={mode} stage=title",
                              flush=True)
                        if mode == "new":
                            fresh_pid = pid
                            time.sleep(.55)
                            opening.press()
                            cue("region_menu", "ready")
                            time.sleep(.55)
                            for _ in range(menu):
                                opening.press(2, duration=.12)
                            opening.press()
                            typed_name = enter_identity(opening, option)
                            ident = cue("initial", timeout=65)
                            char, name = ident.split(",")
                            d.need(char.isascii() and char.isdigit() and name == typed_name and
                                   not slot.exists(), "bad native identity or premature save")
                            cue("field_ready", coordinate)
                            opening.save(coordinate)
                            d.need(d.plain(slot).is_file() and
                                   sorted(p.name for p in saves.glob("*.rxdata")) == ["File A.rxdata"],
                                   "native initial save did not produce only File A")
                            digest = sha256(slot.read_bytes()).hexdigest()
                        else:
                            d.need(pid != fresh_pid, "Continue did not cold start")
                            time.sleep(.55)
                            opening.press()
                            cue("continued", ident, timeout=65)
                            cue("field_ready", coordinate)
                            d.need(job.poll(0) is None, "Continue stopped the owned game")
                    except Exception:
                        try:
                            report_failure(case, nonce, job, region, option, mode, started)
                        except Exception as diagnostic_error:
                            print(f"MAPID_IDENTITY_DIAGNOSTIC_ERROR {type(diagnostic_error).__name__}: {diagnostic_error}",
                                  flush=True)
                        raise
                    finally:
                        if job.pids():
                            job.stop()
                        d.need(not job.pids(), "owned game process remained")
            except PreTitleWindowLost:
                assert_owned_save(saves, slot, expected_sha)
                if attempt == MAX_TITLE_ATTEMPTS:
                    raise
                print(f"MAPID_HOSTED_PRETITLE_RETRY mode={mode} attempt={attempt + 1} saved_bytes_unchanged=1",
                      flush=True)
                time.sleep(1)
            else:
                break
    d.need(sha256(slot.read_bytes()).hexdigest() == digest and
           sorted(p.name for p in saves.glob("*.rxdata")) == ["File A.rxdata"],
           "cold Continue touched save bytes or created a slot")
    print(f"MAPID_REGION_IDENTITY_CASE_OK region={region} choice={option} character_id={char} "
          f"name={name} physical_starter_pending=1 continued=1 slot_bytes_preserved=1", flush=True)
    return int(char)


def run(tmp, mesa, revision):
    ref = os.getenv("GITHUB_REF", "")
    d.need(os.name == "nt" and os.getenv("RUNNER_OS") == "Windows" and
           os.getenv("GITHUB_ACTIONS") == "true" and os.getenv("GITHUB_REPOSITORY") == REPO and
           os.getenv("RUNNER_ENVIRONMENT") == "github-hosted" and
           ref.startswith("refs/heads/qa/mapid-") and
           os.getenv("BLUE_MAPID_PHYSICAL_NATIVE_AUTHORIZED") == "1" and
           revision == os.getenv("GITHUB_SHA") and
           tmp == Path(os.environ["RUNNER_TEMP"]).resolve(strict=True) and mesa.is_relative_to(tmp),
           "identity QA requires the authorized hosted disposable Windows job")
    root = d.all_parents(Path(os.environ["LOCALAPPDATA"]) / "BlueMapIDLabDeployment")
    state_path = d.plain(root / "state.json")
    pointer = state_path.read_bytes()
    state = d.read_state(root)["current"]
    d.need(state["revision"] == revision, "wrong installed revision")
    folder = root / "versions" / revision
    game = folder / "runtime"
    d.verify(folder, revision, state["manifest_sha256"])
    proof = tmp / "blue-mapid-native-identity"
    saves = d.all_parents(Path(os.environ["APPDATA"]) / SAVE_DIR)
    script = d.plain(game / "Data/Scripts.rxdata")
    original = script.read_bytes()
    staged = inject(original)
    hook = d.plain(game / "Data/regional_identity_native.rb")
    log = d.plain(game / "Data/blue-radical-ai.log")
    d.need(not any(os.path.lexists(p) for p in (proof, saves, hook, log)),
           "refusing preexisting save profile, scratch proof, or observer")
    proof.mkdir()
    added = []
    wrote = False
    try:
        for name in ("opengl32.dll", "libglapi.dll", "libgallium_wgl.dll"):
            src, dst = d.plain(mesa / "x64" / name), d.plain(game / name)
            d.need(not os.path.lexists(dst), "would overwrite installed renderer")
            if src.is_file():
                with dst.open("xb") as stream:
                    added.append(dst)
                    stream.write(src.read_bytes())
        d.need(any(p.name == "opengl32.dll" for p in added), "verified renderer missing")
        with hook.open("xb") as stream:
            added.append(hook)
            stream.write(Path(__file__).with_suffix(".rb").read_bytes())
        wrote = True
        script.write_bytes(staged)
        errors = []
        for region in CASES:
            choices = []
            for option in range(2):
                key = f"{region.lower()}-{option}"
                held = d.plain(saves.with_name(f"Windows Isolado - identity {key}"))
                d.need(not any(os.path.lexists(x) for x in (saves, held)),
                       "refusing to reuse a hosted profile")
                print(f"MAPID_REGION_IDENTITY_CASE_START region={region} choice={option}", flush=True)
                try:
                    choices.append(one_case(game, proof / key, saves, region, option))
                except Exception as error:
                    errors.append(key)
                    print(f"MAPID_REGION_IDENTITY_CASE_FAILED case={key}: {error}", flush=True)
                finally:
                    if os.path.lexists(saves):
                        d.all_parents(saves).rename(held)
            if len(choices) == 2 and choices[0] == choices[1]:
                errors.append(region.lower() + "-same-character")
        d.need(not errors, "native identity or Continue proof failed: " + ",".join(errors))
    finally:
        if wrote:
            script.write_bytes(original)
        for item in added:
            deadline = time.monotonic() + 5
            while True:
                try:
                    item.unlink()
                    break
                except PermissionError:
                    if time.monotonic() >= deadline:
                        raise
                    time.sleep(.10)
        if log.is_file():
            log.unlink()
        d.need(state_path.read_bytes() == pointer, "installed pointer changed")
        d.verify(folder, revision, state["manifest_sha256"])
    print(MARKER, "regions=3 choices=6 typed_names=6 continued=6 runtime_restored=1", flush=True)


if __name__ == "__main__":
    runner_temp, runner_mesa = (Path(p).resolve(strict=True) for p in sys.argv[1:3])
    run(runner_temp, runner_mesa, sys.argv[3])
