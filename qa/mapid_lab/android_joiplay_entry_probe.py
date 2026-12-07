"""Create the payload for a disposable JoiPlay probe; no filesystem writes."""
import base64
import fcntl
import os

from qa.mapid_lab.android_integrated_compile_handoff import (
    DIR, HANDOFF, LOCK, RD, absolute_dir, no_entry, parent, regular, state_read, verify_existing,
)
from qa.mapid_lab.android_integrated_compile_receipt import (
    ARCHIVE, MAX_RUBY, OWNER, PREFIX, REQUEST, SOURCE, canonical_json, observe, record, require, validate_owner,
)
from qa.mapid_lab.android_integrated_no_json_session import pristine, read_prepared, scoped_identity
from qa.mapid_lab.android_integrated_no_json_upgrade import handoff, plan
from qa.mapid_lab.android_integrated_no_json_upgrade_io import read_equal
from qa.mapid_lab.android_joiplay_entry_diagnostic import checked_probe_inputs, probe_archive

DIAGNOSTIC_INI = (b"[Game]\r\nLibrary=RGSS104E.dll\r\n"
                  b"Scripts=Data\\Scripts.rxdata\r\nTitle=MapID Diagnostico\r\n")


def probe_payload(private_stage, download_dir, journal_parent, *, source, owner, original, ordinary):
    """Require the active workshop lock in the caller; do not alter the source."""
    validate_owner(source, owner)
    nonce = owner["nonce"]
    require(owner["schema"] == 2 and private_stage.name == PREFIX+nonce and download_dir.name == "Download",
            "not an exact completed Android workshop")
    with absolute_dir(private_stage) as src, absolute_dir(download_dir) as download, absolute_dir(journal_parent) as journals:
        pub = os.open(private_stage.name, DIR, dir_fd=download)
        try:
            fd = os.open("workshop-export-"+nonce, DIR, dir_fd=journals)
            try:
                st = os.fstat(fd)
                require(st.st_uid == os.geteuid() and not st.st_mode & 0o077, "probe journal is not private")
                lock = os.open(LOCK, RD, dir_fd=fd)
                try:
                    regular(os.fstat(lock), LOCK)
                    fcntl.flock(lock, fcntl.LOCK_EX|fcntl.LOCK_NB)
                    saved = read_prepared(fd)
                    current = state_read(fd)
                    ids = scoped_identity(src, download, pub)
                    raw_source = canonical_json(source)
                    require(saved is not None and saved["source_record"] == record(raw_source) and
                            type(saved["journal"]) is dict and all(saved["journal"].get(k) == v for k,v in ids.items()) and
                            len({tuple(x) for x in ids.values()}) == 3,
                            "probe requires the completed repair and its original directories")
                    require(observe(src, SOURCE, record(raw_source), keep=True) == raw_source,
                            "probe private source differs")
                    require(type(saved["archive_b64"]) is str and len(saved["archive_b64"]) <= ((MAX_RUBY+2)//3)*4,
                            "probe old compiler exceeds limit")
                    oldarchive = base64.b64decode(saved["archive_b64"], validate=True)
                    p = plan(source, saved["owner"], saved["files"], saved["journal"], original, ordinary,
                             oldarchive, handoff(saved["owner"], saved["files"]))
                    require(owner == p.owner and current == dict(saved["journal"], inventory=p.inventory_sha256),
                            "probe repair has not reached its final checkpoint")
                    pristine(pub)
                    # A large read is done only for the compiler, not for any map or audio.
                    verify_existing(pub, ARCHIVE, p.files[ARCHIVE])
                    request, marker = None, None
                    with parent(pub, REQUEST) as (pd, leaf):
                        request = read_equal(pd, leaf, 128)[0]
                    with parent(pub, HANDOFF) as (pd, leaf):
                        marker = read_equal(pd, leaf, 512)[0]
                    archive = observe(src, ARCHIVE, p.files[ARCHIVE], keep=True)
                    scope_nonce, scope = checked_probe_inputs(p, archive, request, marker)
                    exe = observe(src, "Game.exe", p.files["Game.exe"], keep=True)
                    return {"Game.exe":exe, "Game.ini":DIAGNOSTIC_INI, ARCHIVE:probe_archive(scope_nonce,scope),
                            REQUEST:request, HANDOFF:marker}
                finally:
                    os.close(lock)
            finally:
                os.close(fd)
        finally:
            os.close(pub)
