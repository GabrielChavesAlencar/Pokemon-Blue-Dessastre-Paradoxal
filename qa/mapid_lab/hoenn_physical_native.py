"""Hoenn physical opening and cold Continue in an owned hosted Windows runtime.

The runner composes exact candidate bytes, not a claim of production readiness.
Call sidecar()/inject() to wrap owned Scratch Main, then one_region() with hashes
from the independently composed final runtime. Restore the original archive and
remove the sidecar after all owned Job processes are stopped.
"""
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import re
import secrets
import sys
import time
import zlib

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.mapid_windows import deployment as d
from scripts.official_rules.prepare_restore import Marshal, RubyString, dump
from kanto_native_opening import Opening
from mapid_five_start_native import REPO, SAVE_DIR, SELECTION_LABELS
from kanto_reindexed_continue import physical_key, physical_space
from windows_owned_job import OwnedWindowsJob, windows_for
from native_title_retry import MAX_TITLE_ATTEMPTS, PreTitleWindowLost, assert_owned_save, safe_pre_title

REF = "refs/heads/qa/mapid-physical-starters"
MARKER = "MAPID_HOENN_PHYSICAL_BIRCH_NATIVE_OK"
SIDECAR = "mapid_hoenn_physical_native.rb"
PILOT_BLOB = "f8ea2fd812b3e26da053861a256c4ebcc347f94b"
BRIDGE_BLOB = "2ed7bf1fadada658cf29c6d9e7f54ab09d63cec4"
METHODS = (
    "state", "localized", "starter", "clock", "mother", "home_exit_allowed?",
    "home_exit_blocked", "route_birch", "choose_birch_ball", "on_birch_route?",
    "grant_birch_starter", "rescue_birch_battle", "hide_starter_balls", "qa6_at_map?",
    "hoenn_hall_registered?",
)


def pinned_source(path, expected):
    raw = path.read_bytes()
    # Core.autocrlf may otherwise disguise the exact Git blob on Windows.
    for candidate in (raw, raw.replace(b"\r\n", b"\n")):
        if sha1(f"blob {len(candidate)}\0".encode("ascii") + candidate).hexdigest() == expected:
            return candidate.decode("utf-8").replace("\r\n", "\n")
    raise RuntimeError("Hoenn opening source does not match its reviewed blob: " + path.name)


def provider():
    original = pinned_source(ROOT / "scripts/regions/HoennPilot.rb", PILOT_BLOB)
    methods = []
    for name in METHODS:
        parts = re.findall(r"^  def self\." + re.escape(name) + r"(?=[(\n])[^\n]*\n.*?^  end$",
                           original, re.M | re.S)
        d.need(len(parts) == 1, "non-unique physical Hoenn provider method: " + name)
        methods.append(parts[0])
    # The exact legacy clock/Mom/ball/battle functions, never the old
    # module's install-time global hooks or its standalone receipt parser.
    # This is the provider only in this scratch runtime. A legacy/personal
    # state cannot reach the output because the observer guards native saves.
    return """raise "unexpected Hoenn legacy provider loaded" if defined?(BlueHoennPilot)
module BlueHoennPilot
  STARTERS = [:TREECKO,:TORCHIC,:MUDKIP].freeze
  def self.metadata
    [[2004,25,6].freeze, {7=>2000,8=>2004,12=>2006,101=>2001}.freeze].freeze
  end

  # Fail closed on story paths outside this exact fresh-start proof.
  def self.qa8_league_badges?
    raise "Hoenn League data is outside this proof"
  end
""" + "\n\n".join(methods) + """
  private_class_method :grant_birch_starter, :hoenn_hall_registered?
end
"""


def sidecar():
    bridge = pinned_source(Path(__file__).with_name("hoenn_physical_birch_bridge.rb"), BRIDGE_BLOB)
    crypto = Path(__file__).with_name("hoenn_physical_native_digest.rb").read_text(encoding="utf-8")
    observer = Path(__file__).with_suffix(".rb").read_text(encoding="utf-8")
    return "\n".join([provider(), bridge, crypto, observer]).encode("utf-8")


def inject(raw, *, installed=False):
    stream = Marshal(raw)
    rows = stream.read()
    entries = [r for r in rows if r[1] == b"Main"]
    d.need(stream.i == len(raw) and len(entries) == 1, "unexpected installed Main archive")
    entry = entries[0]
    source = zlib.decompress(entry[2]).decode("utf-8")
    anchor = ("    # MAPID_PHYSICAL_RELEASE_PROVIDERS_BOUND" if installed else "    Game.set_up_system")
    d.need(source.count(anchor) == 1 and "BlueMapIDHoennPhysicalQA" not in source, "invalid native bootstrap")
    hook = f'''
    if ENV["BLUE_MAPID_HOENN_GAME"]
      proof_dir = ENV.fetch("BLUE_MAPID_FIVE_PROOF")
      proof_nonce = ENV.fetch("BLUE_MAPID_FIVE_NONCE")
      begin
        File.binwrite(File.join(proof_dir, "bootstrap.txt"), proof_nonce + ",main_enter")
        load "Data/{SIDECAR}"
        File.binwrite(File.join(proof_dir, "bootstrap.txt"), proof_nonce + ",sidecar_loaded")
        BlueMapIDHoennPhysicalQA.install
        File.binwrite(File.join(proof_dir, "bootstrap.txt"), proof_nonce + ",observer_installed")
      rescue LoadError, SyntaxError, StandardError => error
        File.binwrite(File.join(proof_dir, "error.txt"), error.full_message)
        exit! 1
      end
    end
'''
    entry[2] = RubyString(zlib.compress(source.replace(anchor, anchor + hook).encode("utf-8")))
    return b"\x04\x08" + dump(rows)


class HoennOpening(Opening):
    """Reach the observer's physical stand point using actual arrow-key input."""

    def save_birch(self, field):
        d.need(self.checkpoint("round_trip_field") == field and not self.slot.exists(),
               "not at the settled native rescue position")
        time.sleep(.50)
        physical_key(self.job, self.pid, self.game, self.slot, vk=0x5A, scancode=0x2C)
        self.checkpoint("pause_open")
        current = self.checkpoint("pause_0")
        for step in range(1, 25):
            index, target, count = map(int, current.split(","))
            d.need(2 <= count <= 24 and 0 <= index < count and 0 <= target < count,
                   "invalid native pause menu witness")
            if index == target:
                self.press()
                break
            right = (target - index) % count
            direction = 6 if right <= count - right else 4
            cue = f"pause_{step}"
            changed = None
            for duration in (.095, .13, .16):
                self.press(direction, duration=duration)
                deadline = time.monotonic() + .8
                while time.monotonic() < deadline:
                    self.check_process()
                    changed = self.cue(cue)
                    if changed is not None:
                        break
                    time.sleep(.06)
                if changed is not None:
                    break
            d.need(changed is not None, f"no native menu movement from {index} toward Save at {target}")
            current = changed
        else:
            raise RuntimeError("Save was not reached using physical menu input")
        d.need(self.checkpoint("save_slot") == "File A" and not self.slot.exists(),
               "unexpected native save slot or existing file")
        time.sleep(.45)
        self.press()
        d.need(self.checkpoint("saved") == "File A", "real save did not complete")

    def walk_to(self, mid, eid, action):
        stalls = 0
        prior = None
        for _ in range(100):
            data = self.request(mid, eid, action)
            if prior is None:
                print("HOENN_WALK", mid, eid, action, data, flush=True)
            route = data["path"]
            d.need(route is not None, f"Hoenn physical footpath missing: {mid}, {eid}, {action}: {data}")
            steps, facing = route
            if not steps:
                if action in ("touch", "edge"):
                    self.press(facing, duration=.20)
                    return
                if data["direction"] == facing:
                    self.press()
                    return
                # Turn on a short pulse, not a forced move or a script call.
                self.press(facing, duration=.06)
            else:
                # The real field turn delay is 75 ms. Use the standard 240ms
                # pulse only for longer straight paths, not near an endpoint.
                duration = .22 if len(steps) >= 3 and len(set(steps[:3])) == 1 else .14
                self.press(steps[0], duration=duration)
            state = (data["position"], data["direction"])
            stalls = stalls + 1 if state == prior else 0
            d.need(stalls < 4, f"Hoenn movement stopped before {mid}/{eid}/{action}: {data}")
            prior = state
        raise RuntimeError(f"Hoenn physically walking ran out of steps: {mid}/{eid}/{action}")


def guard(game, proof_root, saves, map_sha256, *, installed=False):
    d.need(os.name == "nt" and os.getenv("GITHUB_ACTIONS") == "true" and os.getenv("RUNNER_OS") == "Windows" and
           os.getenv("RUNNER_ENVIRONMENT") == "github-hosted" and
           os.getenv("GITHUB_REPOSITORY") == REPO and
           os.getenv("GITHUB_REF") in (("refs/heads/qa/mapid-physical-installer-parity", "refs/heads/qa/mapid-iniciais-hoenn-fixes") if installed else (REF,)),
           "Hoenn native proof is only for its hosted Windows branch")
    temp = d.all_parents(Path(os.environ["RUNNER_TEMP"]))
    deployment = d.all_parents(Path(os.environ["LOCALAPPDATA"]) / "BlueMapIDLabDeployment")
    revision = os.environ["GITHUB_SHA"]
    d.need(re.fullmatch(r"[0-9a-f]{40}", revision) is not None and proof_root == d.all_parents(proof_root) and
           proof_root.is_relative_to(temp) and game == d.all_parents(game) and
           (game.is_relative_to(temp) or game == deployment / "versions" / revision / "runtime") and
           saves == d.all_parents(Path(os.environ["APPDATA"]) / SAVE_DIR) and not os.path.lexists(saves),
           "Hoenn proof not in an owned runner installation and empty native save location")
    d.need(isinstance(map_sha256, dict) and set(map_sha256) == {"2000", "2001", "2004"},
           "Hoenn candidate map receipt has an unexpected scope")
    for mid, expected in sorted(map_sha256.items()):
        d.need(re.fullmatch(r"[0-9a-f]{64}", expected) is not None and
               sha256(d.plain(game / "Data" / f"Map{mid}.rxdata").read_bytes()).hexdigest() == expected,
               "map did not match the independently composed Hoenn candidate: " + mid)


def wait(job, pid, game, slot, proof, nonce, key, *, expected=None, timeout=45, advance_title=False):
    """Wait on authenticated observations; report only the owned Game.exe's windows."""
    key_at = time.monotonic() + 3
    deadline = time.monotonic() + timeout
    target = proof / (key + ".txt")
    while time.monotonic() < deadline:
        error = proof / "error.txt"
        if error.is_file():
            raise RuntimeError(error.read_text(encoding="utf-8", errors="replace")[-6000:])
        if target.is_file():
            line = target.read_text(encoding="utf-8").strip()
            d.need(line.startswith(nonce + ","), "unrelated Hoenn native proof: " + key)
            value = line.split(",", 1)[1]
            d.need(expected is None or value == expected, f"{key} differs: {value!r} != {expected!r}")
            return value
        if job.poll(0) is not None:
            break
        if advance_title:
            windows = windows_for({pid})
            if any(w["type"] == "dialog" for w in windows):
                raise RuntimeError(f"owned Hoenn engine showed a dialog before {key}")
            if time.monotonic() >= key_at and any(w["type"] == "SDL game window" for w in windows):
                physical_space(job, pid, game, slot)
                key_at = time.monotonic() + 1.25
        time.sleep(.10)
    raise RuntimeError(f"Hoenn native checkpoint absent: {key}, return code: {job.poll(0)}")


def report_failure(owned, pid, proof, nonce):
    """Read no unrelated windows or files; don't hide an original test failure."""
    print("HOENN_OWNED_WINDOWS", json.dumps(windows_for({pid} & set(owned.pids())), ensure_ascii=True), flush=True)
    for path in sorted(proof.glob("*.txt")):
        if path.name.startswith(("request-", "response-")):
            continue
        line = path.read_text(encoding="utf-8", errors="replace").strip()
        if line.startswith(nonce + ","):
            print("HOENN_WITNESS", path.stem, line.split(",", 1)[1][:500], flush=True)
        elif path.name == "error.txt":
            print("HOENN_BOOTSTRAP_OR_OBSERVER_ERROR", ascii(line[-6000:]), flush=True)
    path = proof / "native.log"
    if path.is_file():
        with path.open("rb") as stream:
            stream.seek(max(0, path.stat().st_size - 5000))
            print("HOENN_OWNED_NATIVE_LOG_TAIL", ascii(stream.read(5000).decode("utf-8", errors="replace")), flush=True)


def one_region(game, proof_root, saves, map_sha256, *, installed=False):
    guard(game, proof_root, saves, map_sha256, installed=installed)
    root = proof_root / "hoenn"
    root.mkdir()
    saves.mkdir(parents=True, exist_ok=False)
    slot = saves / "File A.rxdata"
    clean_env = {k: v for k, v in os.environ.items() if not any(s in k.upper() for s in ("TOKEN", "SECRET", "PASSWORD"))}
    clean_env.pop("BLUE_MAPID_PHYSICAL_PROLOGUE_QA", None)
    if installed:
        clean_env["BLUE_MAPID_HOENN_RELEASE_OBSERVE"] = "1"
    else:
        clean_env["BLUE_MAPID_PHYSICAL_PROLOGUE_QA"] = "1"
    clean_env.update(BLUE_MAPID_FIVE_SAVES=str(saves), BLUE_MAPID_HOENN_GAME=str(game),
                     GALLIUM_DRIVER="llvmpipe", ALSOFT_DRIVERS="null")
    fixes = installed and os.getenv("GITHUB_REF") in (
        "refs/heads/qa/mapid-iniciais-hoenn-fixes", "refs/heads/qa/mapid-physical-installer-parity")
    if fixes:
        clean_env["BLUE_MAPID_HOENN_FIXES_QA"] = "1"
    expect_bgm = installed and os.getenv("BLUE_MAPID_HOENN_VERIFIED_BGM_QA") == "1"
    launch = {}
    for mode in ("new", "continue"):
        expected_sha = launch["save_digest"] if mode == "continue" else None
        for attempt in range(1, MAX_TITLE_ATTEMPTS + 1):
            assert_owned_save(saves, slot, expected_sha)
            attempt_root = root if attempt == 1 else root / f"retry-{mode}-{attempt}" / "hoenn"
            try:
                proof = attempt_root / mode
                proof.mkdir(parents=True)
                nonce = secrets.token_hex(16)
                with (proof / "candidate.txt").open("xb") as f:
                    fields = ["MAPID_HOENN_HOSTED_DISPOSABLE_V1", nonce, os.environ["GITHUB_SHA"],
                              *(f"{mid}={map_sha256[mid]}" for mid in ("2000", "2001", "2004"))]
                    f.write(("\n".join(fields) + "\n").encode("ascii"))
                env = dict(clean_env, BLUE_MAPID_FIVE_PROOF=str(proof), BLUE_MAPID_FIVE_NONCE=nonce, BLUE_MAPID_FIVE_MODE=mode)
                if mode == "continue":
                    env.update(BLUE_MAPID_FIVE_PARTY_ID=launch["id"], BLUE_MAPID_HOENN_SAVED_POINT=launch["point"])
                    if fixes:
                        env["BLUE_MAPID_HOENN_IDENTITY"] = launch["identity"]
                with (proof / "native.log").open("xb") as log, OwnedWindowsJob() as owned:
                    pid = owned.start(game / "Game.exe", game, env, log, ())
                    opening = HoennOpening(owned, pid, game, saves, proof, nonce)

                    def observe(key, expected=None, *, timeout=45, advance=False):
                        return wait(owned, pid, game, slot, proof, nonce, key, expected=expected,
                                    timeout=timeout, advance_title=advance)

                    try:
                        safe_pre_title(wait, owned, pid, game, slot, proof, nonce,
                                       "New Game" if mode == "new" else "File A")
                        if mode == "new":
                            launch["pid"] = pid
                            time.sleep(.55)
                            opening.press()
                            observe("region_menu", SELECTION_LABELS)
                            time.sleep(.55)
                            for _ in range(3):
                                opening.press(2, duration=.12)
                                time.sleep(.20)
                            opening.press()
                            if fixes:
                                observe("character", "native", timeout=50)
                                opening.name()
                                launch["identity"] = observe("identity")
                            observe("initial", "HOENN,2004,25,6,2,empty", timeout=75)
                            observe("field_ready", "2004,25,6")
                            if expect_bgm:
                                observe("verified_bgm_2004", "BLUE_HOENN_Littleroot", timeout=20)
                            opening.walk_to(2004, 5, "use")
                            d.need(opening.checkpoint("clock", seconds=30, advance=True) == "2004,26,4", "wrong clock observation")
                            opening.walk_to(2004, 1, "touch")
                            observe("downstairs", "2004,10,5")
                            opening.walk_to(2004, 3, "touch")
                            d.need(opening.checkpoint("blocked_exit", seconds=30, advance=True) == "2004,10,10",
                                   "leaving before talking to Mom was not physically blocked")
                            opening.walk_to(2004, 6, "use_side" if fixes else "use")
                            mother = opening.checkpoint("mother", seconds=30, advance=True)
                            d.need(mother in (("2004,3,8", "2004,5,8") if fixes else ("2004,4,9",)),
                                   "wrong physical mother observation")
                            opening.walk_to(2004, 3, "touch")
                            observe("left_home", "2000,5,9")
                            if expect_bgm:
                                observe("verified_bgm_2000", "BLUE_HOENN_Littleroot", timeout=20)
                            opening.walk_to(2000, "north", "edge")
                            d.need(observe("seam").startswith("2001,"), "wrong destination at physical Route 101 seam")
                            if expect_bgm:
                                observe("verified_bgm_2001", "BLUE_HOENN_f4e32dc5c357be3d", timeout=20)
                                print("MAPID_HOENN_BGM_NATIVE_OK home=1 littleroot=1 route101=1", flush=True)
                            opening.walk_to(2001, 1, "touch")
                            d.need(opening.checkpoint("birch", seconds=30, advance=True) == "2001,10,18", "wrong Birch trigger")
                            opening.walk_to(2001, 5, "use")
                            observe("ball_open", "2001,10,17")
                            verdict = opening.play_rival()
                            d.need(verdict == "victory", "native battle didn't return a completed Birch rescue")
                            observe("battle_enemy", "ZIGZAGOON,2")
                            observe("battle_end", "victory")
                            mid, x, y, identity = observe("rescue_done").split(",")
                            d.need(mid == "2001" and identity.isascii() and identity.isdigit(), "bad native physical save witness")
                            observe("native_grant", "MUDKIP,5," + identity)
                            launch.update(id=identity, point=",".join((mid, x, y)))
                            d.need(not slot.exists(), "file was saved before the native pause menu")
                            opening.save_birch(launch["point"])
                            d.need(d.plain(slot).is_file() and sorted(p.name for p in saves.glob("*.rxdata")) == ["File A.rxdata"],
                                   "unexpected disposable save inventory")
                            launch["save_digest"] = sha256(slot.read_bytes()).hexdigest()
                        else:
                            d.need(launch["pid"] != pid, "Continue did not start a separate process")
                            time.sleep(.55)
                            opening.press()
                            observe("continued", f"File A,HOENN,{launch['point']},MUDKIP,5,{launch['id']}", timeout=60)
                            observe("field_ready", launch["point"], timeout=20)
                    except Exception:
                        try:
                            report_failure(owned, pid, proof, nonce)
                        except (OSError, RuntimeError) as diagnostic_error:
                            print("HOENN_DIAGNOSTICS_UNAVAILABLE", type(diagnostic_error).__name__, flush=True)
                        raise
                    finally:
                        if owned.pids():
                            owned.stop()
                        d.need(not owned.pids(), "owned Hoenn process remained")
            except PreTitleWindowLost:
                assert_owned_save(saves, slot, expected_sha)
                if attempt == MAX_TITLE_ATTEMPTS:
                    raise
                print(f"MAPID_HOSTED_PRETITLE_RETRY mode={mode} attempt={attempt + 1} saved_bytes_unchanged=1",
                      flush=True)
                time.sleep(1)
            else:
                break
    d.need(sha256(slot.read_bytes()).hexdigest() == launch["save_digest"] and
           sorted(p.name for p in saves.glob("*.rxdata")) == ["File A.rxdata"], "cold Continue mutated disposable saves")
    print(MARKER, "empty_spawn=2004,25,6 clock=1 pre_mom_exit_denied=1 mom=1 seam=2001 starter=MUDKIP level=5 "
          "zigzagoon=2 cold_continue=1 bytes_preserved=1", flush=True)
    return (2001, "MUDKIP")
