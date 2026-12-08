"""Retry exact measured native transfers without adopting rewritten map bytes."""
from qa.mapid_lab.android_integrated_compile_handoff import HANDOFF
from qa.mapid_lab.android_integrated_compile_receipt import ARCHIVE, ENGINE_REQUEST, require
from qa.mapid_lab.android_integrated_no_json_upgrade import Replacement
from qa.mapid_lab.android_joiplay_digest_retry_session import _migrate
from qa.mapid_lab.android_joiplay_digest_retry_transaction import CONTROLS, RESET
from qa.mapid_lab.android_native_keep_transfers import checked_ledger, verify_transfer_pair
from qa.mapid_lab.android_native_keep_transfers_archive import patch_archive
from qa.mapid_lab.android_native_regional_retry_plan import _plan
from qa.mapid_lab.android_native_stable_retry import require_known_stopped_output

LEASE = "joiplay-authored-transfers-retry-v1.json"


def merited_resets(entries, transport, private, public):
    "Reconcile exact before/after pairs only, and never source overlay maps."
    paths = frozenset(entries)
    require(paths <= transport.keys() and not paths.intersection(RESET | CONTROLS),
            "measured transfers collide with the existing recovery scope")
    ops = []
    total = 0
    for path in sorted(paths):
        pair = entries[path]
        old, native = private[path], public[path]
        verify_transfer_pair(path, pair, transport[path], old, native)
        total += len(old) + len(native)
        require(total <= 5_000_000, "measured transfer recovery is oversized")
        ops.append(("public", Replacement(path, native, old)))
    return tuple(ops)


def plan(source, owner, transport, journal, private, public, observed):
    known = checked_ledger(observed)
    resets = merited_resets(known, transport, private, public)
    new_owner, files, steps = _plan(
        source, owner, transport, journal,
        {p:private[p] for p in RESET | {ARCHIVE, ENGINE_REQUEST}},
        {p:public[p] for p in RESET | CONTROLS},
        check=require_known_stopped_output,
        patch=lambda s,o,a,f:patch_archive(s,o,a,observed),
    )
    positions = [i for i,(kind,op) in enumerate(steps) if kind=="public" and op.path==HANDOFF]
    require(len(positions) == 1, "native transfer repair has no exact handoff")
    i, = positions
    return new_owner, files, steps[:i] + resets + steps[i:]


def migrate(private_stage, download_dir, journal_parent, *, source, owner, observed, checkpoint=None):
    verified = checked_ledger(observed)
    return _migrate(
        private_stage, download_dir, journal_parent, source=source, owner=owner,
        checkpoint=checkpoint, lease=LEASE,
        planner=lambda s,o,f,j,a,b:plan(s,o,f,j,a,b,observed),
        extra_reset=frozenset(verified),
    )
