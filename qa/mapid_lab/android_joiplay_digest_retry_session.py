"""Apply the standalone Digest transaction in only its leased compile copy."""
import base64
import json
import os
import re

from qa.mapid_lab.android_compiler_output_receipt import MAX_BYTES, MAX_TOTAL
from qa.mapid_lab.android_integrated_compile_handoff import (
    DIR, HANDOFF, absolute_dir, identity, no_entry, parent, private_lock, scope_bytes,
    selected_files, state_read, sync_dir, verify_existing,
)
from qa.mapid_lab.android_integrated_compile_receipt import (
    ARCHIVE, ENGINE_REQUEST, OWNER, PREFIX, REQUEST, SOURCE,
    canonical_json, observe, record, require,
)
from qa.mapid_lab.android_integrated_no_json_session import scoped_identity
from qa.mapid_lab.android_integrated_no_json_upgrade import handoff, pending_steps
from qa.mapid_lab.android_integrated_no_json_upgrade_io import make, probe_shared, read_equal
from qa.mapid_lab.android_joiplay_digest_retry_transaction import CONTROLS, RESET, plan

LEASE = "joiplay-digest-retry-v1.json"
MAX_CHECKPOINT = 4 * (MAX_TOTAL + 2 * MAX_BYTES) // 3 + 24_000_000


def limit(path):
    return MAX_BYTES if path in RESET or path == ARCHIVE else (
        2_000_000 if re.fullmatch(r"Data/Map[0-9]{3,5}\.rxdata", path) else 32768
    )


def read(root, path):
    with parent(root, path) as (here, leaf):
        return read_equal(here, leaf, limit(path))[0]


def replace_file(root, operation, *, shared):
    with parent(root, operation.path) as (here, leaf):
        bound = limit(operation.path)
        observed = read_equal(here, leaf, bound)
        require(observed[0] == operation.before, "retry file differs: " + operation.path)
        if operation.after is None:
            require(observed[1] is not None and read_equal(here, leaf, bound) == observed,
                    "retry file changed before removal")
            os.unlink(leaf, dir_fd=here)
        else:
            temp = make(here, operation.after)
            try:
                require(read_equal(here, leaf, bound) == observed, "retry file changed before write")
                os.replace(temp, leaf, src_dir_fd=here, dst_dir_fd=here)
            finally:
                try:
                    os.unlink(temp, dir_fd=here)
                except FileNotFoundError:
                    pass
        sync_dir(here, shared=shared)
        require(read_equal(here, leaf, bound)[0] == operation.after,
                "retry file replacement failed readback")


def pack(blob):
    return None if blob is None else base64.b64encode(blob).decode("ascii")


def unpack(path, encoded):
    n = limit(path)
    if encoded is None:
        return None
    require(type(encoded) is str and len(encoded) <= (n + 2) // 3 * 4, "retry evidence limit exceeded")
    result = base64.b64decode(encoded, validate=True)
    require(len(result) <= n, "retry evidence bytes exceed limit")
    return result


def migrate(private_stage, download_dir, journal_parent, *, source, owner, checkpoint=None):
    return _migrate(private_stage, download_dir, journal_parent, source=source, owner=owner,
                    checkpoint=checkpoint, lease=LEASE, planner=plan)


def _migrate(private_stage, download_dir, journal_parent, *, source, owner, checkpoint, lease, planner,
             extra_reset=frozenset()):
    """Retain exact failure bytes; re-arm only after source readback and journal sync."""
    require(type(extra_reset) is frozenset and len(extra_reset) <= 164 and
            not (extra_reset & (RESET | CONTROLS)) and
            all(re.fullmatch(r"Data/Map[0-9]{3,5}\.rxdata", p) for p in extra_reset),
            "invalid extra retry scope")
    reset_paths = RESET | extra_reset
    nonce = owner["nonce"]
    require(private_stage.name == PREFIX + nonce and download_dir.name == "Download",
            "not the owned download compile folder")
    with absolute_dir(private_stage) as src, absolute_dir(download_dir) as download, \
            private_lock(journal_parent, nonce) as jf:
        pub = os.open(private_stage.name, DIR, dir_fd=download)
        try:
            ids = scoped_identity(src, download, pub)
            require(len({tuple(i) for i in ids.values()}) == 3, "retry folders alias")
            source_rec = record(canonical_json(source))
            observe(src, SOURCE, source_rec)
            descriptor = dict(schema=1, source=source_rec, scope=ids)
            durable = read_equal(jf, lease, MAX_CHECKPOINT)[0]
            first = durable is None
            if first:
                ledger = selected_files(src, source, owner)
                journal = state_read(jf)
                require(type(journal) is dict and all(journal.get(k) == v for k,v in ids.items()),
                        "retry journal names another workshop")
                public = {p:read(pub, p) for p in sorted(reset_paths | CONTROLS)}
                payload = dict(descriptor, owner=owner, files=ledger, journal=journal,
                               observations={p:pack(v) for p,v in public.items()})
            else:
                payload = json.loads(durable)
                require(type(payload) is dict and canonical_json(payload) == durable and
                        payload.keys() == descriptor.keys() | {"owner","files","journal","observations"} and
                        all(payload[k] == v for k,v in descriptor.items()), "retry evidence names another workshop")
                ledger, journal = payload["files"], payload["journal"]
                require(type(journal) is dict and all(journal.get(k) == v for k,v in ids.items()) and
                        type(payload["observations"]) is dict and payload["observations"].keys() == reset_paths | CONTROLS,
                        "malformed retained retry evidence")
                public = {p:unpack(p,v) for p,v in payload["observations"].items()}
            original = payload["owner"]
            require(original["nonce"] == nonce and original["scope_digest"] == owner["scope_digest"],
                    "retry evidence changed the workshop identity")
            private = {p:(observe(src,p,ledger[p],keep=True) if p in ledger else None)
                       for p in reset_paths | {ENGINE_REQUEST}}
            private[ARCHIVE] = public[ARCHIVE]
            new_owner, new_files, steps = planner(source, original, ledger, journal, private, public)
            require(owner in (original, new_owner), "unrecognized private compiler owner")

            def stable_path():
                require(identity(os.stat(private_stage.name, dir_fd=download, follow_symlinks=False)) == ids["workshop"],
                        "public compiler folder was replaced")

            def unchanged_inputs():
                stable_path()
                for path, meta in ledger.items():
                    if path not in reset_paths | CONTROLS:
                        verify_existing(pub, path, meta)

            unchanged_inputs()
            if first:
                durable = canonical_json(payload)
                require(len(durable) <= MAX_CHECKPOINT, "retry evidence too large")
                temp = make(jf, durable)
                try:
                    require(no_entry(jf, lease), "Digest retry already journalled")
                    os.replace(temp, lease, src_dir_fd=jf, dst_dir_fd=jf)
                    sync_dir(jf)
                finally:
                    try:
                        os.unlink(temp, dir_fd=jf)
                    except FileNotFoundError:
                        pass
            require(read_equal(jf, lease, MAX_CHECKPOINT)[0] == durable, "retry evidence readback differs")
            roots = dict(private=src, public=pub, journal=jf)
            observed = {(loc,op.path):read(roots[loc],op.path) for loc,op in steps}
            todo = pending_steps(steps, observed)
            if not todo:
                return False
            with parent(pub, REQUEST) as (here, _):
                probe_shared(here)
            for loc, op in todo:
                if loc == "public" and op.path == REQUEST and op.before is None:
                    stable_path()
                    require(selected_files(src, source, new_owner) == new_files, "repaired private ledger differs")
                    for path, meta in new_files.items():
                        if path != REQUEST:
                            verify_existing(pub, path, meta)
                    require(read(pub, HANDOFF) == handoff(new_owner, new_files),
                            "new public handoff does not match retry ledger")
                    for path in (reset_paths | CONTROLS) - new_files.keys() - {HANDOFF}:
                        require(no_entry(pub,path), "unexpected retry output: " + path)
                    require(op.after == scope_bytes(new_owner), "retry request bytes are not owner bound")
                replace_file(roots[loc], op, shared=loc == "public")
                if checkpoint:
                    checkpoint(loc, op.path)
            return True
        finally:
            os.close(pub)
