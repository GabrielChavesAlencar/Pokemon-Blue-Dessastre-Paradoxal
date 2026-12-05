"""Fail-closed recovery for one observed hosted SDL loss before the native title."""
from hashlib import sha256
import time

from scripts.mapid_windows import deployment as d
from windows_owned_job import windows_for
from native_startup_fault import report_startup_fault

MAX_TITLE_ATTEMPTS = 2
_ALLOWED_PROOF = {"candidate.txt", "bootstrap.txt", "native.log"}


class PreTitleWindowLost(RuntimeError):
    """An owned SDL window vanished during a successfully released startup key."""


def assert_owned_save(saves, slot, original_sha):
    expected = [] if original_sha is None else ["File A.rxdata"]
    actual = sorted(path.name for path in saves.glob("*.rxdata"))
    d.need(actual == expected, "hosted startup unexpectedly modified slot inventory")
    if original_sha is not None:
        d.need(sha256(d.plain(slot).read_bytes()).hexdigest() == original_sha,
               "hosted startup changed original File A bytes")


def safe_pre_title(wait, job, pid, game, slot, proof, nonce, expected):
    try:
        return wait(job, pid, game, slot, proof, nonce, "title", expected=expected,
                    timeout=80, advance_title=True)
    except (RuntimeError, ValueError) as exc:
        try:
            report_startup_fault(job, pid, game, proof)
        except (OSError, ValueError) as diagnostic_error:
            print(f"MAPID_HOSTED_NATIVE_STARTUP_DIAGNOSTIC_UNAVAILABLE {type(diagnostic_error).__name__}",
                  flush=True)
        if not isinstance(exc, ValueError):
            raise
        # This exact error arises after keydown reached our original HWND and
        # keyup succeeded. A dialog, another window, a code exception or any
        # native menu cue is not recovery-eligible. Never simulate another key here.
        detail = str(exc)
        if not (detail.startswith("physical key not witnessed: seen=True; owned=False; released=True; release_error=0;")
                and "'same_hwnd': False" in detail and "'pid_in_job': True" in detail
                and "'foreground_is_game_pid': False" in detail and "'owned_dialog': False" in detail
                and "'owned_windows': []" in detail):
            raise
        deadline = time.monotonic() + 1.25
        while True:
            if any(path.name not in _ALLOWED_PROOF for path in proof.iterdir()):
                raise  # title/new cue, Ruby error, or other observable activity
            if windows_for({pid}):
                raise  # do not kill/restart a recovered window, dialog, or foreign handle
            status = job.poll(0)
            if status is not None or time.monotonic() >= deadline:
                break
            time.sleep(.10)
        try:
            report_startup_fault(job, pid, game, proof)
        except (OSError, ValueError) as diagnostic_error:
            print(f"MAPID_HOSTED_NATIVE_STARTUP_DIAGNOSTIC_UNAVAILABLE {type(diagnostic_error).__name__}",
                  flush=True)
        print(f"MAPID_HOSTED_PRETITLE_WINDOW_LOST exit={status} key_up=1 native_cue=0",
              flush=True)
        raise PreTitleWindowLost("owned SDL window vanished before title; startup key released") from exc
