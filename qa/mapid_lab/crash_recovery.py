"""W06c controlled abrupt-process QA on one synthetic Lab slot.

No detached/manual recovery interface: the owning parent must still hold the
Popen handle for the exact child it started, signaled and reaped. A lock from
an earlier invocation, an arbitrary path, or unrecognized bytes are never erased.
"""
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
import tempfile
import time

from migration import NATIVE_SLOT, VERSION, atomic, digest, install, need, rollback, safe_folder

MARKER = "MAPID_W06C_WINDOWS_NATIVE_ABRUPT_RECOVERY_OK"
PHASES = ("before_journal", "before_publish", "after_publish")
SCHEMA = "blue-mapid-lab-w06c"
WINDOWS_TERMINATE_CODE = 166
SENTINEL = b"untouched lab-only neighboring slot\x00"


def encoded(doc):
    return json.dumps(doc, sort_keys=True, separators=(",", ":")).encode("ascii")


def no_link(p):
    # On Windows, a directory junction is not a symlink according to
    # is_symlink(). Refuse any reparse point too.
    return (not p.is_symlink() and
            not getattr(p.lstat(), "st_file_attributes", 0) & 0x400)


def is_dir(p):
    return p.is_dir() and no_link(p)


def file_bytes(p):
    need(p.is_file() and no_link(p), "unrecognized synthetic file")
    return p.read_bytes()


def bounded_root(root):
    p = safe_folder(root)
    need(p.name.startswith("mapid-w06-model-abrupt-") and is_dir(p) and
         p == p.resolve(strict=True) and is_dir(p.parent) and
         file_bytes(p/".mapid-lab-synthetic") == VERSION.encode("ascii"),
         "not an exact disposable W06c case directory")
    return p


def lease(pid, phase, token, expected_before, expected_after):
    return {"schema": SCHEMA, "pid": pid, "phase": phase, "token": token,
            "slot": NATIVE_SLOT, "before": expected_before, "after": expected_after}


def journal_claim(row):
    return {"schema": VERSION, "before": row["before"], "after": row["after"]}


def _child(root, phase, token, before, after):
    root = bounded_root(root)
    need(phase in PHASES and re.fullmatch(r"[0-9a-f]{48}", token) and
         re.fullmatch(r"[0-9a-f]{64}", before) and re.fullmatch(r"[0-9a-f]{64}", after) and before != after,
         "invalid child test parameters")
    candidate = file_bytes(root/"candidate.rxdata")
    need(digest(candidate) == after, "changed candidate")
    row = lease(os.getpid(), phase, token, before, after)

    def pause(actual_phase):
        if actual_phase != phase:
            return
        atomic(root/"phase.reached", encoded(row))
        # No continuation command exists. The parent issues a real kill to
        # prove that finally cannot run, never sends input to this pipe.
        sys.stdin.buffer.read(1)
        raise RuntimeError("W06c child lost its owner before an abrupt kill")

    install(root, before, candidate, failpoint=pause, name=NATIVE_SLOT, _lab_lease=encoded(row))


class OwnedCrashCase:
    """One parent-owned, one-use disposable child transaction."""
    def __init__(self, root, phase, old, new):
        self.root = bounded_root(root)
        need(phase in PHASES and isinstance(old, bytes) and isinstance(new, bytes) and old != new,
             "invalid synthetic test request")
        self.phase = phase
        self.old = old
        self.new = new
        self.proc = None
        self.proof = None
        self.exit_status = None
        self.killed = False
        self.removed = False
        self.slot = root/NATIVE_SLOT
        self.lock = root/"transaction.lock"
        self.owner = self.lock/"owner.json"
        self.phase_file = root/"phase.reached"
        self.backup = root/"synthetic.backup"
        self.journal = root/"synthetic.journal"
        self.neighbor = root/"Blue MapID Lab Neighbor.rxdata"
        need(set(root.iterdir()) == {root/".mapid-lab-synthetic"}, "case directory is not fresh")
        self.slot.write_bytes(old)
        self.neighbor.write_bytes(SENTINEL)
        (root/"candidate.rxdata").write_bytes(new)

    def __enter__(self):
        return self

    def __exit__(self, typ, exc, tb):
        # Clean up only the live process of this run. Never remove its lock
        # here; an invalid checkpoint/proof must leave the full state intact.
        if self.proc is not None:
            try:
                if self.proc.poll() is None:
                    self.proc.kill()
                self.proc.wait(timeout=15)
            finally:
                self.proc.stdin.close()

    def start(self):
        need(self.proc is None, "case already used")
        before, after, token = digest(self.old), digest(self.new), secrets.token_hex(24)
        self.proc = subprocess.Popen(
            [sys.executable, str(Path(__file__).resolve()), "--owned-child", str(self.root),
             self.phase, token, before, after], cwd=self.root,
            stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            env={k: v for k, v in os.environ.items()
                 if not any(part in k.upper() for part in ("TOKEN", "SECRET", "PASSWORD"))})
        self.expected = lease(self.proc.pid, self.phase, token, before, after)
        deadline = time.monotonic() + 15
        while not self.phase_file.exists():
            need(self.proc.poll() is None, "owned child exited before expected checkpoint")
            need(time.monotonic() < deadline, "owned child timed out before checkpoint")
            time.sleep(.02)
        self.proof = self.verify_owner(require_live=True)
        self.verify_bytes()

    def verify_owner(self, *, require_live=False):
        bounded_root(self.root)
        need(self.proc is not None and
             (not require_live or self.proc.poll() is None) and
             is_dir(self.lock) and set(self.lock.iterdir()) == {self.owner},
             "unrecognized lock or child no longer live at checkpoint")
        need(file_bytes(self.owner) == file_bytes(self.phase_file) == encoded(self.expected),
             "pid, phase or token mismatch; preserve lock")
        stat = self.lock.stat()
        need(stat.st_ino > 0, "transaction directory identity unavailable")
        return stat.st_dev, stat.st_ino

    def verify_bytes(self):
        need(file_bytes(self.backup) == self.old, "unknown backup bytes; preserve backup")
        data = file_bytes(self.slot)
        must_match = self.new if self.phase == "after_publish" else self.old
        need(data == must_match, "unknown save bytes for phase; no rollback overwrite")
        need(file_bytes(self.neighbor) == SENTINEL, "neighboring Lab slot changed")
        if self.phase == "before_journal":
            need(not os.path.lexists(self.journal), "journal unexpected before creation")
        else:
            claim = json.loads(file_bytes(self.journal))
            need(claim == journal_claim(self.expected), "unrecognized journal; preserve backup")

    def terminate(self):
        need(self.proof is not None and not self.killed and
             self.verify_owner(require_live=True) == self.proof,
             "no owned live child to terminate")
        if os.name == "nt":
            import _winapi
            # Use the original Popen process handle, not a looked-up PID.
            # Distinct exit code cannot be mistaken for a Python child error.
            _winapi.TerminateProcess(int(self.proc._handle), WINDOWS_TERMINATE_CODE)
            expected_exit = WINDOWS_TERMINATE_CODE
        else:
            self.proc.kill()
            expected_exit = -9  # SIGKILL
        self.exit_status = self.proc.wait(timeout=15)
        need(self.proc.poll() == self.exit_status == expected_exit,
             f"owned child did not report required abrupt exit ({self.exit_status})")
        self.killed = True

    def recover(self):
        need(self.killed and not self.removed and self.proc.poll() == self.exit_status and
             self.verify_owner() == self.proof,
             "owned termination or transaction identity unverified; preserve lock")
        self.verify_bytes()
        self.owner.unlink()
        self.lock.rmdir()
        self.removed = True
        outcome = ("already_original_before_journal" if self.phase == "before_journal"
                   else rollback(self.root, name=NATIVE_SLOT))
        need(file_bytes(self.slot) == file_bytes(self.backup) == self.old and
             file_bytes(self.neighbor) == SENTINEL and not os.path.lexists(self.lock),
             "recovery did not restore and retain the exact original bytes")
        if self.phase != "before_journal":
            need(rollback(self.root, name=NATIVE_SLOT) == "already_original", "rollback not idempotent")
        return outcome


def create_case(parent, phase, old, new):
    parent = parent.resolve(strict=True)
    need(is_dir(parent) and parent.name.startswith("blue-mapid-w06c-"),
         "not a W06c disposable parent")
    case = Path(tempfile.mkdtemp(prefix="mapid-w06-model-abrupt-", dir=parent))
    (case/".mapid-lab-synthetic").write_bytes(VERSION.encode("ascii"))
    return OwnedCrashCase(case, phase, old, new)


def exercise(parent, old, new):
    """Exercise the same child entry point on Linux fixture bytes or native Windows bytes."""
    from registry import RegistryError

    records = []
    expected = ("already_original_before_journal", "already_original", "restored")
    for phase, outcome in zip(PHASES, expected):
        with create_case(parent, phase, old, new) as tx:
            tx.start()
            tx.terminate()
            need(tx.recover() == outcome, "unexpected recovery path")
            try:
                install(tx.root, digest(old), new, name=NATIVE_SLOT)
            except RegistryError as exc:
                need("pending or retained backup" in str(exc), "unexpected replay refusal")
            else:
                raise RegistryError("replay overwrote retained backup")
            need(tx.slot.read_bytes() == tx.backup.read_bytes() == old, "replay changed original or backup")
            records.append({"phase": phase, "pid": tx.proc.pid, "exit_status": tx.exit_status,
                            "result": outcome, "slot_sha256": digest(old), "backup_sha256": digest(old),
                            "retained_backup_blocks_replay": True, "neighbor_unchanged": True})

    controls = {}
    for control in ("live_child", "wrong_token", "wrong_phase", "unknown_slot", "unknown_backup"):
        with create_case(parent, "after_publish", old, new) as tx:
            tx.start()
            if control != "live_child":
                tx.terminate()
            if control == "wrong_token":
                token = tx.expected["token"]
                altered = ("1" if token[0] == "0" else "0") + token[1:]
                atomic(tx.owner, encoded({**tx.expected, "token": altered}))
            elif control == "wrong_phase":
                atomic(tx.phase_file, encoded({**tx.expected, "phase": "before_publish"}))
            elif control == "unknown_slot":
                atomic(tx.slot, b"unknown Lab-only bytes\x00")
            elif control == "unknown_backup":
                atomic(tx.backup, b"unknown Lab-only backup bytes\x00")
            before = file_bytes(tx.slot)
            backup = file_bytes(tx.backup)
            try:
                tx.recover()
            except RegistryError:
                pass
            else:
                raise RegistryError("invalid ownership or bytes accepted")
            need(is_dir(tx.lock) and file_bytes(tx.backup) == backup and file_bytes(tx.slot) == before,
                 "fail-closed control changed transaction or backup")
            controls[control] = "preserved"
    return {"phases": records, "controls": controls}


if __name__ == "__main__":
    need(len(sys.argv) == 7 and sys.argv[1] == "--owned-child", "no public crash recovery CLI")
    _child(Path(sys.argv[2]), *sys.argv[3:])
