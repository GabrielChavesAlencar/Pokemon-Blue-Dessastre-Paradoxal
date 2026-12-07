"""Owner-bound, resumable third repair for the stopped Android compiler."""
import base64
import json
import os

from qa.mapid_lab.android_integrated_compile_handoff import (
    DIR, absolute_dir, identity, no_entry, order, parent, private_lock, selected_files,
    state_read, sync_dir, verify_existing,
)
from qa.mapid_lab.android_integrated_compile_receipt import (
    CACHE, ENGINE_REQUEST, ERROR, MAX_RUBY, OUTPUT, OWNER, PREFIX, RECEIPT, REQUEST,
    SOURCE, STAGE, canonical_json, observe, output_paths, record, require, validate_owner,
)
from qa.mapid_lab.android_integrated_no_json_session import marker_bytes, read_prepared, scoped_identity
from qa.mapid_lab.android_integrated_no_json_upgrade import handoff, plan as no_json_plan
from qa.mapid_lab.android_integrated_no_json_upgrade_io import make, read_equal
from qa.mapid_lab.android_joiplay_anchored_session import PREPARED as ANCHOR_RECORD, anchored_plan
from qa.mapid_lab.android_joiplay_controller_retry_io import apply_retry, limit
from qa.mapid_lab.android_joiplay_controller_retry_plan import LOG, MAX_LOG, REQUIRED_CURRENT, plan

from qa.mapid_lab.android_joiplay_decades_preload import PATH as PRELOAD_PATH, RECORD as PRELOAD_RECORD, verify as verify_preload

PREPARED="decades-preload-retry-v1.json"
LIMIT=64_000_000


def public_bytes(pub,rel):
    with parent(pub,rel) as (fd,leaf):
        return read_equal(fd,leaf,limit(rel))[0]


def decode(private, key, maximum):
    raw=private.get(key)
    require(type(raw) is str and len(raw)<=(maximum+2)//3*4,"retry evidence exceeds limit")
    out=base64.b64decode(raw,validate=True)
    require(0<len(out)<=maximum,"retry evidence has an invalid length")
    return out


def migrate(private_stage,download_dir,journal_parent,*,source,owner,original,ordinary,checkpoint=None):
    """Launcher must hold the owning workshop lock and JoiPlay must be stopped."""
    validate_owner(source,owner)
    require(owner["schema"]==2 and private_stage.name==PREFIX+owner["nonce"] and
            download_dir.name=="Download","controller retry is limited to the exact v2 workshop")
    with absolute_dir(private_stage) as src, absolute_dir(download_dir) as download, \
            private_lock(journal_parent,owner["nonce"]) as jf:
        pub=os.open(private_stage.name,DIR,dir_fd=download)
        try:
            ids=scoped_identity(src,download,pub)
            require(len({tuple(v) for v in ids.values()})==3,"controller retry directories alias")
            source_record=record(canonical_json(source))
            observe(src,SOURCE,source_record)
            saved=read_prepared(jf)
            require(saved is not None and saved.get("source_record")==source_record and
                    type(saved.get("journal")) is dict and all(saved["journal"].get(k)==v for k,v in ids.items()),
                    "original private compiler lease differs")
            old=no_json_plan(source,saved["owner"],saved["files"],saved["journal"],original,ordinary,
                             decode(saved,"archive_b64",MAX_RUBY),handoff(saved["owner"],saved["files"]))
            anchored=anchored_plan(source,old)
            anchored_seal=canonical_json(dict(schema=1,source=source_record,scope=ids,
                                              before=old.inventory_sha256,after=anchored.inventory_sha256))
            require(read_equal(jf,ANCHOR_RECORD,4096)[0]==anchored_seal,"prior directory repair is not owned")
            anchored_journal=dict(saved["journal"],inventory=anchored.inventory_sha256)
            journal=state_read(jf)
            saved_retry,_=read_equal(jf,PREPARED,LIMIT)
            descriptor=dict(schema=1,source=source_record,scope=ids,anchored=anchored.inventory_sha256)
            boot=(owner["nonce"]+","+owner["scope_digest"]).encode("ascii")
            if saved_retry is None:
                require(owner==anchored.owner and journal==anchored_journal and
                        marker_bytes(pub)==handoff(anchored.owner,anchored.files),
                        "original anchored transfer has not finished")
                current={p:public_bytes(pub,p) for p in REQUIRED_CURRENT}
                require(type(current[CACHE]) is bytes and type(current[LOG]) is bytes,
                        "interrupted compilation evidence is missing")
                require(no_entry(pub,PRELOAD_PATH),"public preload is not owned by the interrupted attempt")
                already_private=not no_entry(src,PRELOAD_PATH)
                if already_private:
                    verify_preload(observe(src,PRELOAD_PATH,PRELOAD_RECORD,keep=True))
                payload=dict(descriptor,has_private_preload=already_private,
                             cache=base64.b64encode(current[CACHE]).decode("ascii"),
                             log=base64.b64encode(current[LOG]).decode("ascii"))
            else:
                payload=json.loads(saved_retry)
                require(type(payload) is dict and type(payload.get("has_private_preload")) is bool and canonical_json(payload)==saved_retry and
                        payload.keys()==descriptor.keys()|{"cache","log","has_private_preload"} and
                        all(payload.get(k)==v for k,v in descriptor.items()),
                        "retry record identifies a different workshop")
                current={p:None for p in REQUIRED_CURRENT}
                current.update({CACHE:decode(payload,"cache",MAX_RUBY), LOG:decode(payload,"log",MAX_LOG),
                                STAGE:b"compiler",REQUEST:boot})
            cache_record=anchored.owner["before_outputs"][CACHE]
            if cache_record is None:
                require(no_entry(src,CACHE),"unexpected private plugin cache")
            private_cache=(observe(src,CACHE,cache_record,keep=True) if cache_record is not None else None)
            engine=observe(src,ENGINE_REQUEST,anchored.files[ENGINE_REQUEST],keep=True)
            bindings=source["plugin_bindings"]
            binding_sources={k:observe(src,v["source"],source["files"][v["source"]],keep=True)
                             for k,v in bindings.items()}
            new,steps=plan(source,anchored,anchored_journal,private_cache,engine,current,binding_sources,
                           has_private_preload=payload["has_private_preload"])
            require(owner in (anchored.owner,new.owner),"private compiler owner changed")
            exact_record=canonical_json(payload)
            if saved_retry is None:
                expected_private=dict(anchored.files)
                if payload["has_private_preload"]:
                    expected_private[PRELOAD_PATH]=PRELOAD_RECORD
                require(selected_files(src,source,anchored.owner)==expected_private,"private inputs changed before retry")
                for rel,meta in anchored.files.items():
                    if rel not in (CACHE,ENGINE_REQUEST):
                        verify_existing(pub,rel,meta)
                for rel in output_paths(anchored.owner)-anchored.files.keys()-{CACHE}:
                    require(no_entry(pub,rel),"unexpected partial output: "+rel)
                require(len(exact_record)<=LIMIT,"retry checkpoint exceeds limit")
                tmp=make(jf,exact_record)
                try:
                    require(no_entry(jf,PREPARED),"retry record already exists")
                    os.replace(tmp,PREPARED,src_dir_fd=jf,dst_dir_fd=jf)
                    sync_dir(jf)
                finally:
                    try:
                        os.unlink(tmp,dir_fd=jf)
                    except FileNotFoundError:
                        pass
            else:
                done=dict(anchored_journal,inventory=new.inventory_sha256,next=len(order(new.files)))
                if owner==new.owner and journal==done and marker_bytes(pub)==handoff(new.owner,new.files):
                    if public_bytes(pub,REQUEST)==boot or any(not no_entry(pub,p) for p in (RECEIPT,ERROR,STAGE)):
                        return False

            def final_check():
                require(identity(os.stat(private_stage.name,dir_fd=download,follow_symlinks=False))==ids["workshop"],
                        "public retry workshop path was reassigned")
                require(selected_files(src,source,new.owner)==new.files,"private retry inventory changed")
                for rel,meta in new.files.items():
                    if rel!=REQUEST:
                        verify_existing(pub,rel,meta)
                for rel in (output_paths(new.owner)-new.files.keys())|{ERROR,OUTPUT,RECEIPT,STAGE,LOG}:
                    require(no_entry(pub,rel),"unexpected output before retry: "+rel)
                require(marker_bytes(pub)==handoff(new.owner,new.files),"retry handoff changed")

            def durable_check():
                require(read_equal(jf,PREPARED,LIMIT)[0]==exact_record,"private retry evidence has not been retained")
            return apply_retry(dict(private=src,public=pub,journal=jf),steps,
                               durable_check=durable_check,before_resume=final_check,checkpoint=checkpoint)
        finally:
            os.close(pub)
