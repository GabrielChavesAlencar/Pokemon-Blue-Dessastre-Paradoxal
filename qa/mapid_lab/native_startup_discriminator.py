"""Parked baseline/candidate/baseline native startup discriminator, not a release proof."""
from contextlib import contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path
import secrets
import sys
import time

from regional_identity_native import REPO, SAVE_DIR, inject, report_failure
from scripts.mapid_windows import deployment as d
from kanto_reindexed_continue import physical_space
from native_title_retry import assert_owned_save
import native_startup_fault as faults
from windows_owned_job import OwnedWindowsJob, windows_for
from windows_default_audio_endpoint import query_default_render_endpoint

BASELINE = "373fccf77f6ee08d6aec00f288531dec65a9e0f5"
MARKER = "MAPID_NATIVE_STARTUP_ABA_DIAGNOSTIC"
ALLOWED = {"refs/heads/qa/mapid-physical-installer-parity",
           "refs/heads/qa/mapid-regional-opening-audio"}


@contextmanager
def observe_game(game, mesa):
    script = d.plain(game / "Data/Scripts.rxdata")
    hook = d.plain(game / "Data/regional_identity_native.rb")
    runtime_log = d.plain(game / "Data/blue-radical-ai.log")
    d.need(not any(os.path.lexists(p) for p in (hook, runtime_log)), "preexisting startup diagnostic")
    prior = script.read_bytes()
    staged = inject(prior)
    added = []
    wrote = False
    try:
        for name in ("opengl32.dll", "libglapi.dll", "libgallium_wgl.dll"):
            source, target = d.plain(mesa / "x64" / name), d.plain(game / name)
            d.need(not os.path.lexists(target), "cannot replace installed renderer")
            if source.is_file():
                with target.open("xb") as out:
                    added.append(target)
                    out.write(source.read_bytes())
        d.need(any(x.name == "opengl32.dll" for x in added), "pinned hosted renderer missing")
        with hook.open("xb") as out:
            added.append(hook)
            out.write(Path(__file__).with_suffix(".rb").read_bytes())
        wrote = True
        script.write_bytes(staged)
        yield
    finally:
        if wrote:
            script.write_bytes(prior)
        for item in added:
            until = time.monotonic() + 5
            while True:
                try:
                    item.unlink()
                    break
                except PermissionError:
                    if time.monotonic() >= until:
                        raise
                    time.sleep(.10)
        if runtime_log.is_file():
            runtime_log.unlink()


def cue(proof, nonce, key, expected):
    path = proof / f"{key}.txt"
    if not path.exists():
        return False
    d.need(path.read_text(encoding="ascii").strip() == nonce + "," + expected,
           "unrelated or incorrect native startup checkpoint")
    return True


def observe_one(job, pid, game, slot, proof, nonce):
    fired = False
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        error = proof / "error.txt"
        if error.is_file():
            raise RuntimeError(error.read_text(encoding="utf-8", errors="replace")[-2500:])
        if cue(proof, nonce, "title", "New Game"):
            return "title_with_key" if fired else "title_without_key"
        if job.poll(0) is not None:
            raise RuntimeError("owned startup exited before the native title")
        windows = windows_for({pid})
        if any(w["type"] == "dialog" for w in windows):
            raise RuntimeError("owned startup displayed an error dialog")
        if (not fired and cue(proof, nonce, "intro_input", "native") and
                any(w["type"] == "SDL game window" for w in windows)):
            # Exactly one physical Space in the native intro, only within the
            # same owned focused HWND. No button is pressed on the New Game menu.
            fired = True
            physical_space(job, pid, game, slot)
        time.sleep(.10)
    raise RuntimeError("bounded native startup did not reach title")


class RealAudioEndpointUnavailable(RuntimeError):
    """The actual hosted Windows lacks the default WASAPI render endpoint."""


def launch(game, saves, proof, label, backend):
    proof.mkdir()
    saves.mkdir(parents=True, exist_ok=False)
    slot = d.plain(saves / "File A.rxdata")
    nonce = secrets.token_hex(16)
    assert_owned_save(saves, slot, None)
    env = {k: v for k, v in os.environ.items()
           if not any(x in k.upper() for x in ("TOKEN", "SECRET", "PASSWORD")) and
           not k.upper().startswith("ALSOFT_") and
           k.upper() not in ("SDL_AUDIODRIVER", "AUDIODEV")}
    # Each A/B/A sequence uses one unchanged backend. Real-endpoint tests
    # never switch to null. Explicit headless diagnosis mirrors the existing
    # successful hosted native proof and makes no speaker-output claim.
    env.update(GALLIUM_DRIVER="llvmpipe", BLUE_MAPID_IDENTITY_SAVES=str(saves),
               BLUE_MAPID_IDENTITY_PROOF=str(proof), BLUE_MAPID_IDENTITY_NONCE=nonce)
    if backend == "standard_hosted_headless":
        env["ALSOFT_DRIVERS"] = "null"
    else:
        env["ALSOFT_LOGLEVEL"] = "3"
    with (proof / "native.log").open("xb") as log, OwnedWindowsJob() as owned:
        started = time.monotonic()
        pid = owned.start(game / "Game.exe", game, env, log, ())
        try:
            result = observe_one(owned, pid, game, slot, proof, nonce)
        except (RuntimeError, ValueError) as exc:
            status = owned.poll(0)
            if status is None:
                # A detached SDL window may disappear before the process's
                # real exit code appears. Observe it for one second, no keys.
                deadline = time.monotonic() + 1
                while status is None and time.monotonic() < deadline and not windows_for({pid}):
                    time.sleep(.10)
                    status = owned.poll(0)
            try:
                faults._REPORTED = False  # One exact owned-pid query per A/B/A launch.
                faults.report_startup_fault(owned, pid, game, proof)
                report_failure(proof, nonce, owned, label, 0, "aba", started)
            except (OSError, RuntimeError, ValueError) as problem:
                print("MAPID_STARTUP_ABA_DIAGNOSTIC_UNAVAILABLE", type(problem).__name__, flush=True)
            if faults.is_native_startup_fault(status):
                result = "native_0xc0000094"
            elif (proof / "error.txt").is_file():
                result = "ruby_observer_error"
            elif status is not None:
                result = f"native_exit_0x{status & 0xffffffff:08x}"
            else:
                result = "title_not_proved"
            print(f"MAPID_STARTUP_ABA_FAILURE label={label} reason={str(exc)[-1500:]}", flush=True)
        finally:
            if owned.pids():
                owned.stop()
            d.need(not owned.pids(), "startup discriminator left an owned process")
    assert_owned_save(saves, slot, None)
    print(f"MAPID_STARTUP_ABA_CASE label={label} result={result}", flush=True)
    return result


def run(tmp, mesa, revision):
    d.need(os.name == "nt" and os.getenv("RUNNER_OS") == "Windows" and
           os.getenv("RUNNER_ENVIRONMENT") == "github-hosted" and os.getenv("GITHUB_ACTIONS") == "true" and
           os.getenv("GITHUB_REPOSITORY") == REPO and os.getenv("GITHUB_REF") in ALLOWED and
           os.getenv("BLUE_MAPID_PHYSICAL_NATIVE_AUTHORIZED") == "1" and
           os.getenv("BLUE_MAPID_QA_NATIVE_STARTUP_DISCRIMINATOR") == "1" and
           revision == os.getenv("GITHUB_SHA") and revision != BASELINE and
           tmp == Path(os.environ["RUNNER_TEMP"]).resolve(strict=True) and mesa.is_relative_to(tmp),
           "only allowlisted, authorized disposable Windows startup discrimination is allowed")
    root = d.all_parents(Path(os.environ["LOCALAPPDATA"]) / "BlueMapIDLabDeployment")
    pointer = d.plain(root / "state.json")
    pointer_before = pointer.read_bytes()
    state = d.read_state(root)
    current, previous = state["current"],state["previous"]
    d.need(current["revision"] == revision and previous and previous["revision"] == BASELINE,
           "requires actual current candidate and retained 373fccf installation")
    backend = os.getenv("BLUE_MAPID_QA_NATIVE_STARTUP_BACKEND", "real_endpoint")
    d.need(backend in ("real_endpoint", "standard_hosted_headless"), "unknown startup audio mode")
    if backend == "real_endpoint":
        result = query_default_render_endpoint()
        print("MAPID_STARTUP_DEFAULT_WASAPI " + json.dumps(result, sort_keys=True), flush=True)
        if result["state"] != "present":
            print("MAPID_NATIVE_STARTUP_ABA_UNAVAILABLE backend=real_endpoint state=" + result["state"],
                  flush=True)
            if result["state"] == "no_default_endpoint" and result["hresult"] == "0x80070490":
                raise RealAudioEndpointUnavailable("no default WASAPI endpoint; not a native pass")
            raise RuntimeError("real-endpoint query failed; not a native pass")
    print("MAPID_NATIVE_STARTUP_ABA_BACKEND " + backend, flush=True)
    profiles = {"before":previous,"candidate":current,"after":previous}
    proof = tmp / "blue-mapid-native-startup-aba"
    saves = d.all_parents(Path(os.environ["APPDATA"]) / SAVE_DIR)
    d.need(not any(os.path.lexists(p) for p in (proof,saves)), "requires empty synthetic namespace")
    proof.mkdir()
    result = {}
    for label,row in profiles.items():
        held = d.plain(saves.with_name("Windows Isolado - startup ABA " + label))
        d.need(not any(os.path.lexists(p) for p in (saves, held)), "would reuse a prior startup profile")
        folder = root / "versions" / row["revision"]
        game = folder / "runtime"
        d.verify(folder,row["revision"],row["manifest_sha256"])
        try:
            with observe_game(game, mesa):
                result[label] = launch(game,saves,proof/label,label,backend)
        finally:
            if saves.exists():
                d.all_parents(saves).rename(held)
            d.need(pointer.read_bytes() == pointer_before, "startup probe changed activation pointer")
            d.verify(folder,row["revision"],row["manifest_sha256"])
    for row in (current,previous):
        blob = d.plain(root / "versions" / row["revision"] / "manifest.json").read_bytes()
        d.need(sha256(blob).hexdigest() == row["manifest_sha256"], "retained manifest drift")
    print(MARKER + " " + json.dumps({"backend": backend, **result}, sort_keys=True), flush=True)
    d.need(all(x.startswith("title_") for x in result.values()),
           "same-guest native startup discriminator failed or was inconclusive; do not publish")


if __name__ == "__main__":
    runner_temp, runner_mesa = (Path(p).resolve(strict=True) for p in sys.argv[1:3])
    run(runner_temp, runner_mesa, sys.argv[3])
