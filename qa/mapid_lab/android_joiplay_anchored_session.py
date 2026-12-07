"""Resume the exact no-JSON workshop with an anchored JoiPlay directory check."""
import base64
import os

from qa.mapid_lab.android_integrated_compile_handoff import (
    DIR, HANDOFF, absolute_dir, identity, no_entry, parent, private_lock,
    selected_files, state_read, sync_dir, verify_existing, verify_inventory,
)
from qa.mapid_lab.android_integrated_compile_receipt import (
    ARCHIVE, ENGINE_REQUEST, ERROR, MAX_RUBY, OWNER, PREFIX, RECEIPT, REQUEST,
    SOURCE, STAGE, canonical_json, observe, record, require,
    validate_compiler_archive, validate_owner,
)
from qa.mapid_lab.android_integrated_no_json_session import (
    marker_bytes, pristine, read_prepared, rearm_consumed_request, scoped_identity,
)
from qa.mapid_lab.android_integrated_no_json_upgrade import (
    Replacement, UpgradePlan, handoff, plan, transaction_steps,
)
from qa.mapid_lab.android_integrated_no_json_upgrade_io import apply, make, read_equal
from qa.mapid_lab.android_joiplay_anchored_directory import rebind_exact_archive

PREPARED = "anchored-directory-recovery-v1.json"


def anchored_plan(source, old):
    before=old.replacements[0].after
    archive=rebind_exact_archive(before,old.owner["nonce"])
    owner=dict(old.owner,compiler=record(archive))
    validate_compiler_archive(archive,owner)
    files=dict(old.files)
    files.update({ARCHIVE: owner["compiler"], OWNER: record(canonical_json(owner))})
    verify_inventory(source,owner,files)
    return UpgradePlan(owner,files,record(canonical_json(files))["sha256"],(
        Replacement(ARCHIVE,before,archive),
        Replacement(OWNER,canonical_json(old.owner),canonical_json(owner)),
        Replacement(HANDOFF,handoff(old.owner,old.files),handoff(owner,files)),
    ))


def migrate(private_stage, download_dir, journal_parent, *,
            source, owner, original, ordinary, checkpoint=None):
    """Must run under the launcher workshop lock; no transfer or new folder."""
    validate_owner(source,owner)
    require(owner["schema"]==2 and private_stage.name==PREFIX+owner["nonce"] and
            download_dir.name=="Download","not the owned v2 JoiPlay workshop")
    with absolute_dir(private_stage) as src, absolute_dir(download_dir) as download, \
            private_lock(journal_parent,owner["nonce"]) as journal_fd:
        pub=os.open(private_stage.name,DIR,dir_fd=download)
        try:
            ids=scoped_identity(src,download,pub)
            require(len({tuple(v) for v in ids.values()})==3,"recovery scopes alias")
            source_record=record(canonical_json(source))
            observe(src,SOURCE,source_record)
            saved=read_prepared(journal_fd)
            require(saved is not None and saved["source_record"]==source_record and
                    type(saved["journal"]) is dict and all(saved["journal"].get(k)==v for k,v in ids.items()),
                    "no-JSON recovery is not owned by these exact directories")
            require(type(saved["archive_b64"]) is str and len(saved["archive_b64"])<=(MAX_RUBY+2)//3*4,
                    "previous archived compiler exceeds limit")
            original_compiler=base64.b64decode(saved["archive_b64"],validate=True)
            old=plan(source,saved["owner"],saved["files"],saved["journal"],original,ordinary,
                     original_compiler,handoff(saved["owner"],saved["files"]))
            new=anchored_plan(source,old)
            require(owner in (old.owner,new.owner),"launcher read an unexpected recovery owner")
            previous=dict(saved["journal"],inventory=old.inventory_sha256)
            done=dict(previous,inventory=new.inventory_sha256)
            request=(owner["nonce"]+","+owner["scope_digest"]).encode("ascii")
            steps=transaction_steps(new,previous,request)
            seal=canonical_json(dict(schema=1,source=source_record,scope=ids,
                                     before=old.inventory_sha256,after=new.inventory_sha256))
            checkpoint_raw,_=read_equal(journal_fd,PREPARED,4096)
            current=state_read(journal_fd)
            if checkpoint_raw is None:
                pristine(pub)
                require(owner==old.owner and current==previous and
                        marker_bytes(pub)==handoff(old.owner,old.files),
                        "the exact prior no-JSON upgrade is not complete")
                require(selected_files(src,source,old.owner)==old.files,"previous private inventory differs")
                for rel, meta in old.files.items():
                    if rel!=ENGINE_REQUEST or not no_entry(pub,rel):
                        verify_existing(pub,rel,meta)
                temp=make(journal_fd,seal)
                try:
                    require(no_entry(journal_fd,PREPARED),"directory recovery record already exists")
                    os.replace(temp,PREPARED,src_dir_fd=journal_fd,dst_dir_fd=journal_fd)
                    sync_dir(journal_fd)
                finally:
                    try:
                        os.unlink(temp,dir_fd=journal_fd)
                    except FileNotFoundError:
                        pass
                require(read_equal(journal_fd,PREPARED,4096)[0]==seal,"directory recovery record failed readback")
            else:
                require(checkpoint_raw==seal,"directory recovery record differs")
                if owner==new.owner and current==done and marker_bytes(pub)==handoff(new.owner,new.files):
                    with parent(pub,REQUEST) as (here,leaf):
                        observed_request=read_equal(here,leaf,128)[0]
                    if observed_request==request or any(not no_entry(pub,p) for p in (RECEIPT,ERROR,STAGE)):
                        return False
                pristine(pub)

            def final_check():
                st=os.stat(private_stage.name,dir_fd=download,follow_symlinks=False)
                require(identity(st)==ids["workshop"],"public workshop path changed")
                require(selected_files(src,source,new.owner)==new.files,"new private inventory differs")
                missing=no_entry(pub,ENGINE_REQUEST)
                for rel,meta in new.files.items():
                    if rel!=REQUEST and not (rel==ENGINE_REQUEST and missing):
                        verify_existing(pub,rel,meta)
                require(marker_bytes(pub)==handoff(new.owner,new.files),"new public marker differs")
                if missing:
                    rearm_consumed_request(src,pub,new.files[ENGINE_REQUEST])

            apply(dict(private=src,public=pub,journal=journal_fd),steps,
                  before_resume=final_check,checkpoint=checkpoint)
            return True
        finally:
            os.close(pub)
