"""Drive the native Sinnoh field prologue with only hosted, owned Windows input."""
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
from windows_owned_job import OwnedWindowsJob, windows_for

REPO = "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal"
REF = "refs/heads/qa/mapid-physical-starters"
SAVE_DIR = Path("Blue MapID Lab") / "Windows Isolado"
CASE = "blue-mapid-sinnoh-physical-native"


def inject(raw):
    stream = Marshal(raw)
    rows = stream.read()
    entries = [r for r in rows if r[1] == b"Main"]
    d.need(stream.i == len(raw) and len(entries) == 1, "unexpected installed Main archive")
    entry = entries[0]
    source = zlib.decompress(entry[2]).decode("utf-8")
    anchor = "    Game.set_up_system"
    d.need(source.count(anchor) == 1 and "BlueMapIDSinnohPhysicalNative" not in source, "invalid native bootstrap")
    hook = '''
    begin
      load "Data/mapid_sinnoh_physical_native.rb"
      BlueMapIDSinnohPhysicalNative.install
    rescue StandardError => error
      File.binwrite(File.join(ENV.fetch("BLUE_MAPID_SINNOH_PROOF"),"error.txt"),error.full_message)
      exit! 1
    end
'''
    entry[2] = RubyString(zlib.compress(source.replace(anchor, anchor + hook).encode("utf-8")))
    return b"\x04\x08" + dump(rows)


def wait(job, pid, game, slot, proof, nonce, key, *, expected=None, timeout=45, advance_title=False):
    next_press = time.monotonic() + 3
    deadline = time.monotonic() + timeout
    target = proof / (key + ".txt")
    while time.monotonic() < deadline:
        error = proof / "error.txt"
        if error.is_file():
            raise RuntimeError(error.read_text(encoding="utf-8", errors="replace"))
        if target.is_file():
            line = target.read_text(encoding="utf-8").strip()
            d.need(line.startswith(nonce + ","), "unrelated native proof: " + key)
            value = line.split(",", 1)[1]
            d.need(expected is None or value == expected, f"{key} differs: {value!r} != {expected!r}")
            return value
        if job.poll(0) is not None:
            break
        windows = windows_for({pid})
        d.need(not any(w["type"] == "dialog" for w in windows), "native title or field error dialog")
        if advance_title and time.monotonic() >= next_press and any(w["type"] == "SDL game window" for w in windows):
            physical_space(job, pid, game, slot)
            next_press = time.monotonic() + 1.25
        time.sleep(.10)
    cues = sorted(f.name for f in proof.glob("*.txt"))
    log = proof / "native.log"
    raise RuntimeError(f"native checkpoint absent: {key}; observed {cues}\n" +
                       (log.read_text(encoding="utf-8", errors="replace")[-5000:] if log.is_file() else ""))


class Sinnoh(Opening):
    def route(self, name):
        self.serial += 1
        serial = self.serial
        request = self.proof / f"request-{serial}.txt"
        tmp = request.with_suffix(".tmp")
        with tmp.open("x", encoding="ascii") as handle:
            handle.write(f"{self.nonce}|{name}")
        tmp.rename(request)
        response = self.proof / f"response-{serial}.txt"
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            self.check_process()
            if response.is_file():
                nonce, mid, x, y, facing, info, steps, final = response.read_text(encoding="ascii").split("|")
                d.need(nonce == self.nonce, "unrelated native path response")
                return (int(mid), int(x), int(y)), int(facing), info, [int(v) for v in steps.split(",") if v], int(final or 0)
            time.sleep(.06)
        raise RuntimeError(f"Field did not settle for Sinnoh route target {name}")

    def approach_target(self, name, mid, *, kind="action"):
        prior = None
        stalls = 0
        for i in range(150):
            position, heading, info, steps, final = self.route(name)
            d.need(position[0] == mid and info.startswith(kind + ",") and final in (2, 4, 6, 8),
                   f"No native route to {name}: {position} {info}")
            if i == 0 or not steps:
                print(f"MAPID_SINNOH_NATIVE_APPROACH {name} {position} {info} path={len(steps)}", flush=True)
            if not steps:
                if kind in ("touch", "seam"):
                    self.press(final, duration=.30)
                else:
                    if heading != final:
                        self.press(final)
                        final_position, new_heading, *_ = self.route(name)
                        d.need(final_position == position and new_heading == final,
                               f"Native facing failed at original action event {name}")
                    self.press()
                return
            stalls = stalls + 1 if position == prior else 0
            d.need(stalls < 3, f"Native movement did not advance toward {name}: {position}")
            prior = position
            self.press(steps[0], duration=.24)
        raise RuntimeError(f"Exceeded bounded native movement budget at {name}")


def one_session(game, proof, saves, mode, *, prior=None):
    proof.mkdir()
    slot = saves / "File A.rxdata"
    nonce = secrets.token_hex(16)
    env = {k: v for k, v in os.environ.items() if not any(x in k.upper() for x in ("TOKEN", "SECRET", "PASSWORD"))}
    env.update(BLUE_MAPID_PHYSICAL_PROLOGUE_QA="1", BLUE_MAPID_SINNOH_SAVES=str(saves),
               BLUE_MAPID_SINNOH_PROOF=str(proof), BLUE_MAPID_SINNOH_NONCE=nonce,
               BLUE_MAPID_SINNOH_MODE=mode, GALLIUM_DRIVER="llvmpipe", ALSOFT_DRIVERS="null")
    if prior is not None:
        env["BLUE_MAPID_SINNOH_PRIOR_FIELD"] = prior
    with (proof / "native.log").open("xb") as log, OwnedWindowsJob() as owned:
        pid = owned.start(game / "Game.exe", game, env, log, ())
        def observe(key, expected=None, *, timeout=45, advance=False):
            value = wait(owned, pid, game, slot, proof, nonce, key, expected=expected,
                         timeout=timeout, advance_title=advance)
            print(f"MAPID_SINNOH_NATIVE {key}={value}", flush=True)
            return value
        try:
            driver = Sinnoh(owned, pid, game, saves, proof, nonce)
            if mode == "continue":
                observe("title", "File A", timeout=80, advance=True)
                time.sleep(.55)
                driver.press()
                observe("continued", prior, timeout=60)
                observe("continued_ready", prior, timeout=15)
                return pid

            observe("title", "New Game", timeout=80, advance=True)
            time.sleep(.55)
            driver.press()
            observe("region_menu", "Decades,Kanto,Johto,Hoenn,Sinnoh,default=0")
            time.sleep(.55)
            for _ in range(4):
                driver.press(2, duration=.12)
            driver.press()
            observe("initial", "3000,9,8,2,party=0", timeout=60)
            observe("arrive_1", "3000,9,8", timeout=15)

            driver.approach_target("SN_BEDROOM_TO_1F", 3000, kind="touch")
            observe("arrive_2", "3001,12,3")
            driver.approach_target("SN_NPC_MOTHER", 3001)
            observe("at_mother_intro")
            driver.checkpoint("mother_intro", seconds=35, advance=True)

            driver.approach_target("SN_1F_TO_TWINLEAF", 3001, kind="touch")
            observe("arrive_3", "3002,12,22")
            driver.approach_target("SN_TOWN_TO_BARRY_HOME", 3002, kind="touch")
            observe("arrive_4", "3003,7,10")
            driver.approach_target("SN_NPC_BARRY_INTRO", 3003)
            observe("at_barry_intro")
            driver.checkpoint("barry_intro", seconds=35, advance=True)
            driver.approach_target("SN_BARRY_HOME_TO_TOWN", 3003, kind="touch")
            observe("arrive_5", "3002,22,12")

            driver.approach_target("TWINLEAF_R201", 3002, kind="seam")
            r201 = observe("arrive_6")
            d.need(r201.split(",")[0] == "3004", "Twinleaf did not step into Route 201")
            driver.approach_target("R201_LAKEFRONT", 3004, kind="seam")
            lakefront = observe("arrive_7")
            d.need(lakefront.split(",")[0] == "3009", "Route 201 bypassed Verity Lakefront")
            driver.approach_target("SN_LAKEFRONT_TO_LAKE_1", 3009, kind="touch")
            observe("arrive_8", "3005,44,42")
            driver.approach_target("SN_NPC_ROWAN_BRIEFCASE", 3005)
            observe("at_rowan_briefcase_seen")
            driver.checkpoint("rowan_briefcase_seen", seconds=35, advance=True)
            # Inspect all three real mounted ball events. Only the Turtwig
            # event is used. The observer does not activate any of them.
            for ball in ("SN_BALL_TURTWIG", "SN_BALL_CHIMCHAR", "SN_BALL_PIPLUP"):
                ball_pos, _, info, _, final = driver.route(ball)
                d.need(ball_pos[0] == 3005 and info.startswith("action," + ball + ",") and final,
                       f"Native physical target unavailable: {ball}")
            driver.approach_target("SN_BALL_TURTWIG", 3005)
            # First let normal dialogue reveal the choice. The button
            # confirming it is separate from the in-front-of-ball input.
            observe("at_ball")
            observe("ball_prompt")
            time.sleep(1.0)
            driver.press()
            driver.checkpoint("ball_confirmed", seconds=25, advance=True)
            driver.checkpoint("ball_recorded", seconds=35, advance=True)
            starter = observe("starter_ready")
            d.need(starter.split(",")[0] == "3005" and starter.split(",")[3:5] == ["TURTWIG", "5"] and
                   not slot.exists(), "Unexpected physical starter, position or pre-save slot")
            coord = ",".join(starter.split(",")[:3])
            driver.save(coord)
            d.need(d.plain(slot).is_file() and sorted(p.name for p in saves.glob("*.rxdata")) == ["File A.rxdata"],
                   "unexpected native synthetic slot inventory")
            return starter, pid
        except Exception:
            for p in sorted(proof.glob("*.txt")):
                if p.name.startswith(("request-", "response-")):
                    continue
                line = p.read_text(encoding="utf-8", errors="replace").strip()
                if line.startswith(nonce + ","):
                    print(mode, p.stem, line.split(",", 1)[1], flush=True)
            raise
        finally:
            if owned.pids():
                owned.stop()
            d.need(not owned.pids(), "owned native Sinnoh subprocess remained")


def run(root, tmp, mesa, revision):
    d.need(os.name == "nt" and os.getenv("GITHUB_ACTIONS") == "true" and
           os.getenv("GITHUB_REPOSITORY") == REPO and os.getenv("GITHUB_REF") == REF and
           os.getenv("RUNNER_ENVIRONMENT") == "github-hosted" and
           tmp == Path(os.environ["RUNNER_TEMP"]).resolve(strict=True) and revision == os.getenv("GITHUB_SHA") and
           mesa.is_relative_to(tmp), "Sinnoh physical proof is only for this hosted Windows branch")
    root = d.own(root)
    d.need(root == Path(os.environ["LOCALAPPDATA"]).resolve(strict=True) / "BlueMapIDLabDeployment",
           "wrong isolated MapID Lab root")
    state_path = d.plain(root / "state.json")
    pointer = state_path.read_bytes()
    state = d.read_state(root)["current"]
    d.need(state["revision"] == revision, "installed revision does not match this workflow")
    folder = root / "versions" / revision
    game = folder / "runtime"
    d.verify(folder, revision, state["manifest_sha256"])
    proof = tmp / CASE
    proof.mkdir()
    script = d.plain(game / "Data/Scripts.rxdata")
    raw = script.read_bytes()
    changed = inject(raw)
    hook = d.plain(game / "Data/mapid_sinnoh_physical_native.rb")
    mutable_log = d.plain(game / "Data/blue-radical-ai.log")
    d.need(not hook.exists() and not mutable_log.exists(), "stale observer or runtime diagnostic")

    # mkxp uses the Windows known folder, not a child APPDATA override.
    # Never move or touch anything in a nonempty prior profile.
    saves = d.all_parents(Path(os.environ["APPDATA"]) / SAVE_DIR)
    d.need(not os.path.lexists(saves) or (saves.is_dir() and not any(saves.iterdir())),
           "Before Sinnoh proof, active hosted save location must be absent or empty")
    held = d.plain(saves.with_name("Windows Isolado - Sinnoh native disposable"))
    d.need(not os.path.lexists(held), "refusing existing Sinnoh recovery/hold directory")
    existed = saves.exists()
    saves.mkdir(parents=True, exist_ok=True)
    slot = d.plain(saves / "File A.rxdata")

    added = []
    wrote_script = False
    try:
        for name in ("opengl32.dll", "libglapi.dll", "libgallium_wgl.dll"):
            src, dst = d.plain(mesa / "x64" / name), d.plain(game / name)
            d.need(not dst.exists(), "would overwrite installed renderer")
            if src.is_file():
                with dst.open("xb") as stream:
                    added.append(dst)
                    stream.write(src.read_bytes())
        d.need(any(p.name == "opengl32.dll" for p in added), "verified runner Mesa is missing")
        with hook.open("xb") as stream:
            added.append(hook)
            stream.write(Path(__file__).with_suffix(".rb").read_bytes())
        wrote_script = True
        script.write_bytes(changed)

        starter, pid_new = one_session(game, proof / "new", saves, "new")
        digest = sha256(slot.read_bytes()).hexdigest()
        pid_resume = one_session(game, proof / "continue", saves, "continue", prior=starter)
        d.need(pid_resume != pid_new and sha256(slot.read_bytes()).hexdigest() == digest and
               sorted(p.name for p in saves.glob("*.rxdata")) == ["File A.rxdata"],
               "Cold Continue changed the hosted slot bytes, process, or slot inventory")
    finally:
        try:
            if wrote_script:
                script.write_bytes(raw)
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
            if mutable_log.is_file():
                mutable_log.unlink()
            d.need(state_path.read_bytes() == pointer, "installed pointer changed")
            d.verify(folder, revision, state["manifest_sha256"])
        finally:
            d.all_parents(saves).rename(held)
            if existed:
                saves.mkdir(exist_ok=False)

    print("MAPID_SINNOH_PHYSICAL_NATIVE_OK region_only=1 party_at_title=0 "
          "bedroom_stairs=1 mother=1 barry=1 route201=1 lakefront=1 lake_verity=1 rowan=1 "
          "physical_ball=TURTWIG level=5 save=File_A cold_continue=1 slot_bytes_preserved=1 runtime_restored=1",
          flush=True)


if __name__ == "__main__":
    run(*(Path(arg).resolve(strict=True) for arg in sys.argv[1:4]), sys.argv[4])
