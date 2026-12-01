"""W06a: translate synthetic save references and validate failure-safe transaction semantics.

This is a dry-run QA model, not a reader or migrator for personal saves.
"""
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import tempfile

from projection import Source
from registry import RegistryError

VERSION = "blue-mapid-lab-w06a"
NATIVE_SLOT = "Blue MapID Lab Synthetic.rxdata"
POINTS = {"current": "region-start", "healing": "respawn", "dive": "dive", "fly": "fly"}


def need(ok, reason):
    if not ok:
        raise RegistryError(reason)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def migrate_model(before, projection, verified_profile, verified_revision, reviewed_positions):
    need(isinstance(before, dict) and set(before) == {"schema", "profile", "revision", "positions", "self_switches", "state"},
         "unrecognized synthetic save")
    need(before["schema"] == VERSION and identity(before) == (verified_profile, verified_revision),
         "missing or ambiguous save provenance")
    point = before["positions"]
    need(isinstance(point, dict) and "current" in point and set(point) <= POINTS.keys(), "invalid synthetic position fields")
    manifest = {}
    for key, q in point.items():
        need(isinstance(q,list) and tuple(q) in reviewed_positions,"exact safe landing not attested")
        manifest[key] = projection.reference(dict(profile=verified_profile,revision=verified_revision,role=POINTS[key],value=q))
    translated = []
    seen = set()
    need(isinstance(before["self_switches"], list), "invalid self-switch list")
    for row in before["self_switches"]:
        need(isinstance(row,list) and len(row)==4 and type(row[1]) is int and row[1]>0 and
             row[2] in ("A","B","C","D") and type(row[3]) is bool, "invalid event switch")
        old, event, switch, value = row
        new = projection.id_for(Source(verified_profile,verified_revision,old),"script-constant")
        token = (new,event,switch)
        need(token not in seen,"self-switch collision")
        seen.add(token)
        translated.append([*token,value])
    return {"schema": VERSION, "profile": "extended_lab", "source": [verified_profile, verified_revision],
            "positions": manifest, "self_switches": translated, "state": before["state"]}


def identity(saved):
    return saved["profile"], saved["revision"]


def safe_folder(root):
    path = Path(root)
    need(not path.is_symlink() and path.is_dir() and path.name.startswith("mapid-w06-model-"),"unsafe QA directory")
    marker = path/".mapid-lab-synthetic"
    need(marker.is_file() and not marker.is_symlink() and marker.read_text() == VERSION, "not a synthetic Lab profile")
    return path


def plain(p, allow_missing=False):
    need(not p.is_symlink() and (p.is_file() or (allow_missing and not p.exists())), "invalid synthetic file")
    return p


def atomic(p, value):
    f = None
    try:
        with tempfile.NamedTemporaryFile(prefix=".blue-mapid-write-",dir=p.parent,delete=False) as stream:
            f = Path(stream.name)
            stream.write(value)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(f,p)
    finally:
        if f is not None:
            f.unlink(missing_ok=True)


@contextmanager
def locked(root, *, lease=None):
    root = safe_folder(root)
    lock = root/"transaction.lock"
    try:
        lock.mkdir()
    except FileExistsError as exc:
        raise RegistryError("synthetic transaction already locked") from exc
    lease_file = lock/"owner.json"
    try:
        if lease is not None:
            atomic(lease_file, lease)
        yield root
    finally:
        if lease is not None:
            if lease_file.exists():
                need(plain(lease_file).read_bytes() == lease, "unexpected synthetic lock owner")
                lease_file.unlink()
        lock.rmdir()


def install(root, expected_old, replacement, failpoint=lambda phase: None, *, name="synthetic.save", _lab_lease=None):
    need(name in ("synthetic.save",NATIVE_SLOT), "not a fixed lab slot")
    if _lab_lease is not None:
        need(name == NATIVE_SLOT and Path(root).name.startswith("mapid-w06-model-abrupt-") and
             isinstance(_lab_lease, bytes), "leases restricted to the W06c native Lab slot")
    with locked(root, lease=_lab_lease) as d:
        slot = plain(d/name)
        installed = slot.read_bytes()
        need(digest(installed) == expected_old,"save changed; leave bytes untouched")
        back = plain(d/"synthetic.backup", True)
        journal = plain(d/"synthetic.journal", True)
        need(not back.exists() and not journal.exists(), "pending or retained backup: no overwrite")
        need(installed!=replacement,"migration has no changes")
        atomic(back,installed)
        if _lab_lease is not None:
            failpoint("before_journal")
        journal_data = json.dumps({"schema":VERSION,"before":digest(installed),"after":digest(replacement)},sort_keys=True).encode()
        atomic(journal,journal_data)
        failpoint("before_publish")
        atomic(slot,replacement)
        failpoint("after_publish")
        need(digest(slot.read_bytes()) == digest(replacement),"published bytes missing")
        return "installed"


def rollback(root, *, name="synthetic.save"):
    need(name in ("synthetic.save",NATIVE_SLOT), "not a fixed lab slot")
    with locked(root) as d:
        slot, back, journal = (plain(d/name) for name in (name,"synthetic.backup","synthetic.journal"))
        original = back.read_bytes()
        claim = json.loads(journal.read_bytes())
        need(claim["schema"] == VERSION and digest(original) == claim["before"],"invalid rollback backup")
        current = digest(slot.read_bytes())
        need(current in (claim["before"], claim["after"]),"unknown save bytes; no rollback overwrite")
        if current == claim["after"]:
            atomic(slot,original)
        need(slot.read_bytes() == original,"rollback did not restore exact bytes")
        return "restored" if current == claim["after"] else "already_original"
