"""Bind the v2 recovery to one stopped, already exported installer-owned session."""
import base64
import json
import os

from qa.mapid_lab.android_integrated_compile_handoff import (
    DIR, HANDOFF, JOURNAL, NOT_INPUT, absolute_dir, identity, no_entry, parent,
    private_lock, selected_files, state_read, sync_dir, verify_existing,
)
from qa.mapid_lab.android_integrated_compile_receipt import (
    ARCHIVE, ENGINE_REQUEST, ERROR, MAX_RUBY, OWNER, PREFIX, RECEIPT, REQUEST, SOURCE, STAGE, canonical_json, observe,
    record, require, validate_owner,
)
from qa.mapid_lab.android_integrated_no_json_upgrade import handoff, plan, transaction_steps
from qa.mapid_lab.android_integrated_no_json_upgrade_io import apply, make, read_equal

PREPARED = "no-json-recovery-v1.json"
LIMIT = 64_000_000


def read_prepared(journal_fd):
    raw,_ = read_equal(journal_fd,PREPARED,LIMIT)
    if raw is None:
        return None
    data=json.loads(raw)
    require(type(data) is dict and canonical_json(data)==raw and data.keys()==
            {"schema","source_record","owner","archive_b64","files","journal"},
            "private no-JSON recovery record is invalid")
    require(type(data["schema"]) is int and data["schema"]==1,
            "unsupported no-JSON recovery record")
    return data


def save_prepared(journal_fd, prepared):
    blob=canonical_json(prepared)
    require(len(blob)<=LIMIT and no_entry(journal_fd,PREPARED),
            "private no-JSON recovery record is already present or too large")
    tmp=make(journal_fd,blob)
    try:
        os.replace(tmp,PREPARED,src_dir_fd=journal_fd,dst_dir_fd=journal_fd)
        sync_dir(journal_fd)
    finally:
        try:
            os.unlink(tmp,dir_fd=journal_fd)
        except FileNotFoundError:
            pass
    require(read_equal(journal_fd,PREPARED,LIMIT)[0]==blob, "private recovery record failed readback")


def scoped_identity(src, download, pub):
    return dict(source=identity(os.fstat(src)),download=identity(os.fstat(download)),
                workshop=identity(os.fstat(pub)))


def marker_bytes(pub):
    with parent(pub,HANDOFF) as (here,leaf):
        return read_equal(here,leaf,4096)[0]


def pristine(pub):
    for rel in NOT_INPUT-{HANDOFF}:
        require(no_entry(pub,rel), "JoiPlay already produced output or wrote a diagnostic: "+rel)


def rearm_consumed_request(src,pub,meta):
    # JoiPlay can consume this stock compile trigger before the patched Main
    # reaches its own stage marker. Every other original file must already
    # have matched; never copy unverified bytes or overwrite an existing file.
    require(no_entry(pub,ENGINE_REQUEST), "compile request appeared during rearm")
    require(type(meta) is dict and type(meta.get("size")) is int and 0<=meta["size"]<=128,
            "invalid private compile request length")
    raw=observe(src,ENGINE_REQUEST,meta,keep=True)
    with parent(pub,ENGINE_REQUEST) as (here,leaf):
        fd=os.open(leaf,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600,dir_fd=here)
        with os.fdopen(fd,"wb") as out:
            out.write(raw)
            out.flush()
            os.fsync(out.fileno())
        sync_dir(here,shared=True)
    verify_existing(pub,ENGINE_REQUEST,meta)


def migrate(private_stage, download_dir, journal_parent, *,
            source, owner, original, ordinary, checkpoint=None):
    """Reconcile the old archive and exact inventory under the original transfer lease.

    The launcher must have verified the private active-session lease and hold
    the workshop lock. No public folders are created, searched or copied here.
    Return False on a persisted finished migration, including after compilation.
    """
    validate_owner(source,owner)
    require(owner["schema"]==2 and private_stage.name==PREFIX+owner["nonce"] and
            download_dir.name=="Download", "not the already copied v2 compiler")
    with absolute_dir(private_stage) as src, absolute_dir(download_dir) as download, \
            private_lock(journal_parent,owner["nonce"]) as journal_fd:
        pub=os.open(private_stage.name,DIR,dir_fd=download)
        try:
            ids=scoped_identity(src,download,pub)
            require(len({tuple(v) for v in ids.values()})==3,"recovery scopes alias")
            require(observe(src,SOURCE,record(canonical_json(source)),keep=True)==canonical_json(source),
                    "recovery source record differs")
            current=state_read(journal_fd)
            saved=read_prepared(journal_fd)
            first=saved is None
            if first:
                pristine(pub)
                require(type(current) is dict and all(current.get(k)==v for k,v in ids.items()),
                        "old transfer journal does not own these three directories")
                before=selected_files(src,source,owner)
                archived=observe(src,ARCHIVE,owner["compiler"],keep=True)
                saved=dict(schema=1,source_record=record(canonical_json(source)),owner=owner,
                           archive_b64=base64.b64encode(archived).decode("ascii"),files=before,journal=current)
            else:
                require(saved["source_record"]==record(canonical_json(source)) and
                        type(saved["journal"]) is dict and all(saved["journal"].get(k)==v for k,v in ids.items()),
                        "stored recovery plan belongs to a different workshop")
                require(type(saved["archive_b64"]) is str and len(saved["archive_b64"])<=(MAX_RUBY+2)//3*4,
                        "stored compiler archive exceeds limit")
                archived=base64.b64decode(saved["archive_b64"],validate=True)
            before=saved["files"]
            old=saved["owner"]
            new=plan(source,old,before,saved["journal"],original,ordinary,archived,
                     marker_bytes(pub) if first else handoff(old,before))
            require(owner in (old,new.owner), "launcher read a different compiler owner")
            steps=transaction_steps(new,saved["journal"],(owner["nonce"]+","+owner["scope_digest"]).encode("ascii"))
            if first:
                missing_trigger=no_entry(pub,ENGINE_REQUEST)
                for rel,meta in before.items():
                    if not (missing_trigger and rel==ENGINE_REQUEST):
                        verify_existing(pub,rel,meta)
                if missing_trigger:
                    rearm_consumed_request(src,pub,before[ENGINE_REQUEST])
                # Durable before bytes are required for regeneration after any interruption.
                save_prepared(journal_fd,saved)
            else:
                with parent(pub,REQUEST) as (here,leaf):
                    request=read_equal(here,leaf,128)[0]
                if (owner==new.owner and current==dict(saved["journal"],inventory=new.inventory_sha256)
                        and request==steps[-1][1].after and marker_bytes(pub)==new.replacements[-1].after):
                    # Once JoiPlay has run, it may legitimately consume request or write
                    # outputs; the normal export path will independently verify receipts.
                    return False
                if owner==new.owner and current==dict(saved["journal"],inventory=new.inventory_sha256):
                    if (marker_bytes(pub)==new.replacements[-1].after and
                            any(not no_entry(pub,p) for p in (RECEIPT,ERROR,STAGE))):
                        return False
                pristine(pub)

            def final_check():
                st=os.stat(private_stage.name,dir_fd=download,follow_symlinks=False)
                require(identity(st)==ids["workshop"], "public workshop path was replaced")
                require(selected_files(src,source,new.owner)==new.files, "recovered private inventory differs")
                for rel,meta in new.files.items():
                    if rel!=REQUEST:
                        verify_existing(pub,rel,meta)
                require(marker_bytes(pub)==new.replacements[-1].after, "recovered public marker differs")

            apply({"private":src,"public":pub,"journal":journal_fd},steps,
                  before_resume=final_check,checkpoint=checkpoint)
            return True
        finally:
            os.close(pub)
