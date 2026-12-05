"""Observe actual regional playback after updating an owned hosted installation."""
from contextlib import contextmanager
from hashlib import sha256
import os
from pathlib import Path
import secrets
import sys
import time

from regional_identity_native import (CASES, REPO, SAVE_DIR, Opening, enter_identity,
                                      inject, report_failure, wait)
from native_title_retry import (MAX_TITLE_ATTEMPTS, PreTitleWindowLost, assert_owned_save,
                                safe_pre_title)
from scripts.mapid_windows import deployment as d
from windows_owned_job import OwnedWindowsJob

BASELINE = "373fccf77f6ee08d6aec00f288531dec65a9e0f5"
TRACKS = {
    1002: "HGSS 104 New Bark Town", 1074: "HGSS 107 Elms Lab", 1026: "HGSS 109 Route 29",
    3000: "BlueLab_Sinnoh_Twinleaf", 3001: "BlueLab_Sinnoh_Twinleaf",
    3002: "BlueLab_Sinnoh_Twinleaf", 3004: "BlueLab_Sinnoh_Route201",
}
MARKER = "MAPID_REGIONAL_OPENING_BGM_NATIVE_OK"
REFS = {"refs/heads/qa/mapid-regional-opening-audio",
        "refs/heads/qa/mapid-physical-installer-parity"}


class Walker(Opening):
    request_number = 1

    def ask(self, name):
        idx = self.request_number
        self.request_number += 1
        req = self.proof / f"audio-route-{idx}.txt"
        out = self.proof / f"audio-path-{idx}.txt"
        tmp = req.with_suffix(".tmp")
        tmp.write_text(f"{self.nonce}|{name}", encoding="ascii")
        tmp.rename(req)
        deadline = time.monotonic() + 12
        while time.monotonic() < deadline:
            self.check_process()
            if out.is_file():
                nonce, pos, facing, steps, direction, next_tile = out.read_text(encoding="ascii").split("|")
                d.need(nonce == self.nonce, "unrelated physical route response")
                return tuple(map(int, pos.split(","))), int(facing), \
                    [int(x) for x in steps.split(",") if x], int(direction) if direction else None, next_tile
            time.sleep(.06)
        raise RuntimeError("physical route observer did not respond: " + name)

    def reach(self, goal, mid, *, action=False):
        last, stalls = None, 0
        for iteration in range(150):
            pos, facing, steps, direction, next_tile = self.ask(goal)
            d.need(pos[0] == mid and direction in (2, 4, 6, 8) and
                   all(x in (2, 4, 6, 8) for x in steps),
                   f"no authenticated physical itinerary to {goal}: {pos} next={next_tile}")
            stalls = stalls + 1 if pos == last else 0
            if iteration == 0 or not steps or stalls:
                print(f"MAPID_AUDIO_NATIVE_APPROACH goal={goal} pos={pos} facing={facing} "
                      f"path={len(steps)} next={next_tile} stalls={stalls}", flush=True)
            d.need(stalls < 3, f"physical input did not move toward {goal}: {pos}, "
                   f"facing={facing}, next={next_tile}")
            last = pos
            if not steps:
                if action:
                    if facing != direction:
                        self.press(direction, duration=.095)
                        new_pos, new_facing, *_ = self.ask(goal)
                        d.need(new_pos == pos and new_facing == direction,
                               "native NPC facing altered the address")
                    self.press()
                else:
                    self.press(direction, duration=.30)
                return
            # Essentials first turns, then requires 75ms of sampled input.
            # One 240ms physical key and a fresh settled path avoids the old
            # 90ms pulse/cumulative assumptions at a turn or boundary.
            self.press(steps[0], duration=.24)
        raise RuntimeError("physical route exceeded bounded walking input: " + goal)


def playback(cue, game, mid):
    expected = TRACKS[mid]
    cue(f"audio_arrived_{mid}", timeout=30)
    receipt = cue(f"bgm_{mid}", timeout=25)
    name, auto, native, position = receipt.split("|")
    d.need(name in {expected + ".ogg", expected + "_n.ogg"} and
           (auto, native, position) == ("autoplay=1", "native_play=1", "position_advanced=1"),
           f"wrong native audio witness for MapID {mid}: {receipt}")
    installed = d.plain(game / "Audio/BGM" / name)
    d.need(installed.read_bytes()[:4] == b"OggS", "native playback asset is not installed OGG")
    print(f"MAPID_REGION_BGM_NATIVE_MAP_OK map={mid} track={name!r} {auto} {native} {position}",
          flush=True)


def prove(game, saves, base, region):
    idx, spawn = CASES[region]
    slot = saves / "File A.rxdata"
    clean = {k: v for k, v in os.environ.items()
             if not any(x in k.upper() for x in ("TOKEN", "SECRET", "PASSWORD"))}
    clean.update(BLUE_MAPID_IDENTITY_SAVES=str(saves), BLUE_MAPID_IDENTITY_REGION=region,
                 BLUE_MAPID_IDENTITY_OPTION="0", BLUE_MAPID_IDENTITY_MODE="new",
                 GALLIUM_DRIVER="llvmpipe", ALSOFT_DRIVERS="null")
    for attempt in range(1, MAX_TITLE_ATTEMPTS + 1):
        assert_owned_save(saves, slot, None)
        proof = base / f"attempt-{attempt}" / f"{region.lower()}-0" / "new"
        proof.mkdir(parents=True)
        nonce = secrets.token_hex(16)
        env = {**clean, "BLUE_MAPID_IDENTITY_PROOF": str(proof), "BLUE_MAPID_IDENTITY_NONCE": nonce}
        try:
            with (proof / "native.log").open("xb") as log, OwnedWindowsJob() as job:
                started = time.monotonic()
                pid = job.start(game / "Game.exe", game, env, log, ())
                walker = Walker(job, pid, game, saves, proof, nonce)

                def cue(key, expected=None, *, timeout=45, advance=False):
                    return wait(job, pid, game, slot, proof, nonce, key, expected=expected,
                                timeout=timeout, advance_title=advance)

                try:
                    safe_pre_title(wait, job, pid, game, slot, proof, nonce, "New Game")
                    time.sleep(.55)
                    walker.press()
                    cue("region_menu", "ready")
                    time.sleep(.55)
                    for _ in range(idx):
                        walker.press(2, duration=.12)
                    walker.press()
                    enter_identity(walker, 0)
                    cue("initial", timeout=65)
                    cue("field_ready", ",".join(map(str, spawn)))
                    playback(cue, game, spawn[0])
                    if region == "JOHTO":
                        walker.reach("elm", 1002)
                        playback(cue, game, 1074)
                        walker.reach("bark", 1074)
                        cue("audio_visit_1002_2")
                        walker.reach("route29", 1002)
                        playback(cue, game, 1026)
                    else:
                        walker.reach("downstairs", 3000)
                        playback(cue, game, 3001)
                        walker.reach("mother", 3001, action=True)
                        d.need(walker.checkpoint("sinnoh_mother", seconds=35, advance=True) == "done",
                               "the real mother dialogue did not finish")
                        walker.reach("twinleaf", 3001)
                        playback(cue, game, 3002)
                        walker.reach("route201", 3002)
                        playback(cue, game, 3004)
                    d.need(job.poll(0) is None, "owned Game.exe stopped during the audio proof")
                except Exception:
                    try:
                        report_failure(proof, nonce, job, region, 0, "new", started)
                    except (OSError, RuntimeError) as diagnostic_error:
                        print("MAPID_AUDIO_DIAGNOSTIC_UNAVAILABLE", type(diagnostic_error).__name__,
                              flush=True)
                    raise
                finally:
                    if job.pids():
                        job.stop()
                    d.need(not job.pids(), "native audio proof left an owned process")
        except PreTitleWindowLost:
            assert_owned_save(saves, slot, None)
            if attempt == MAX_TITLE_ATTEMPTS:
                raise
            print(f"MAPID_AUDIO_PRETITLE_RETRY region={region} attempt={attempt + 1}", flush=True)
            time.sleep(1)
        else:
            break
    assert_owned_save(saves, slot, None)


@contextmanager
def install_observer(game, mesa):
    script = d.plain(game / "Data/Scripts.rxdata")
    hook = d.plain(game / "Data/regional_identity_native.rb")
    mutable_log = d.plain(game / "Data/blue-radical-ai.log")
    d.need(not any(os.path.lexists(x) for x in (hook, mutable_log)), "stale runtime observer/log")
    original = script.read_bytes()
    staged = inject(original)
    sources = (Path(__file__).with_name("regional_identity_native.rb"),
               Path(__file__).with_suffix(".rb"))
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
            stream.write(b"\n".join(x.read_bytes() for x in sources))
        wrote = True
        script.write_bytes(staged)
        yield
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
        if mutable_log.is_file():
            mutable_log.unlink()


def run(tmp, mesa, revision):
    d.need(os.name == "nt" and os.getenv("RUNNER_OS") == "Windows" and
           os.getenv("GITHUB_ACTIONS") == "true" and os.getenv("GITHUB_REPOSITORY") == REPO and
           os.getenv("RUNNER_ENVIRONMENT") == "github-hosted" and os.getenv("GITHUB_REF") in REFS and
           os.getenv("BLUE_MAPID_PHYSICAL_NATIVE_AUTHORIZED") == "1" and revision == os.getenv("GITHUB_SHA") and
           tmp == Path(os.environ["RUNNER_TEMP"]).resolve(strict=True) and mesa.is_relative_to(tmp),
           "regional audio QA requires the authorized disposable Windows runner only")
    root = d.all_parents(Path(os.environ["LOCALAPPDATA"]) / "BlueMapIDLabDeployment")
    state_path = d.plain(root / "state.json")
    pointer = state_path.read_bytes()
    state = d.read_state(root)
    current, previous = state["current"], state["previous"]
    d.need(current["revision"] == revision and previous and previous["revision"] == BASELINE,
           "audio proof requires the actual 373fccf -> candidate installer upgrade")
    folder = root / "versions" / revision
    previous_manifest = d.plain(root / "versions" / BASELINE / "manifest.json")
    d.need(sha256(previous_manifest.read_bytes()).hexdigest() == previous["manifest_sha256"],
           "previous installed manifest pin differs")
    d.verify(folder, revision, current["manifest_sha256"])
    game = folder / "runtime"
    proof = tmp / "blue-mapid-regional-opening-audio"
    saves = d.all_parents(Path(os.environ["APPDATA"]) / SAVE_DIR)
    d.need(not any(os.path.lexists(x) for x in (proof, saves)),
           "refusing existing hosted profile or scratch proof")
    proof.mkdir()
    failures = []
    try:
        with install_observer(game, mesa):
            for region in ("JOHTO", "SINNOH"):
                held = d.plain(saves.with_name(f"Windows Isolado - opening audio {region}"))
                d.need(not os.path.lexists(held) and not os.path.lexists(saves),
                       "refusing to reuse a hosted audio profile")
                saves.mkdir(parents=True)
                try:
                    prove(game, saves, proof / region.lower(), region)
                except (OSError, RuntimeError, ValueError) as error:
                    failures.append(region)
                    print(f"MAPID_REGION_BGM_NATIVE_REGION_FAILED region={region}: {error}",
                          flush=True)
                else:
                    print(f"MAPID_REGION_BGM_NATIVE_REGION_OK region={region}", flush=True)
                finally:
                    if saves.exists():
                        d.all_parents(saves).rename(held)
    finally:
        d.need(state_path.read_bytes() == pointer and
               sha256(previous_manifest.read_bytes()).hexdigest() == previous["manifest_sha256"],
               "audio observer changed the installed pointer or prior manifest")
        d.verify(folder, revision, current["manifest_sha256"])
    d.need(not failures, "independent regional audio proof failed: " + ",".join(failures))
    print(MARKER, "johto=3 sinnoh=4 maps=7 native_asset_play=7 saves_created=0 runtime_restored=1",
          flush=True)


if __name__ == "__main__":
    runner_temp, runner_mesa = (Path(p).resolve(strict=True) for p in sys.argv[1:3])
    run(runner_temp, runner_mesa, sys.argv[3])
