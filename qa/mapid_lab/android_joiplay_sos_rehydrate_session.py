"""Independently checkpoint the fourth, narrow SOS retry in the owned workshop."""
import base64
import json
import os

from qa.mapid_lab.android_integrated_compile_handoff import (
    DIR,absolute_dir,identity,no_entry,order,parent,private_lock,selected_files,
    state_read,sync_dir,verify_existing,
)
from qa.mapid_lab.android_integrated_compile_receipt import (
    CACHE,ENGINE_REQUEST,ERROR,MAX_RUBY,OUTPUT,PREFIX,RECEIPT,REQUEST,SOURCE,STAGE,
    canonical_json,observe,output_paths,record,require,validate_owner,
)
from qa.mapid_lab.android_integrated_no_json_session import marker_bytes,read_prepared,scoped_identity
from qa.mapid_lab.android_integrated_no_json_upgrade import handoff,plan as no_json_plan
from qa.mapid_lab.android_integrated_no_json_upgrade_io import make,read_equal
from qa.mapid_lab.android_joiplay_anchored_session import PREPARED as ANCHORED,anchored_plan
from qa.mapid_lab.android_joiplay_controller_retry_session import PREPARED as PREREQ
from qa.mapid_lab.android_joiplay_decades_preload import PATH as PRELOAD,RECORD as PRELOAD_RECORD
from qa.mapid_lab.android_joiplay_sos_rehydrate_io import apply_retry,limit
from qa.mapid_lab.android_joiplay_sos_removed_dat import EXPECTED,verify_stock
from qa.mapid_lab.android_integrated_no_json_upgrade import Replacement
from qa.mapid_lab.android_joiplay_sos_native_merge import OBSERVED
from qa.mapid_lab.android_joiplay_sos_native_merge_plan import plan
from qa.mapid_lab.android_joiplay_sos_retry_plan import CONTROLS,LOG,MAX_LOG,PARENT
PBS=frozenset(OBSERVED)

PREPARED="native-merged-sos-rehydrated-v2.json"
MAX_EVIDENCE=64_000_000


def exact_bytes(fd,rel):
    with parent(fd,rel) as (root,leaf):
        return read_equal(root,leaf,limit(rel))[0]


def encode(raw):
    require(type(raw) is bytes,"required stopped compiler evidence is missing")
    return base64.b64encode(raw).decode("ascii")


def decode(raw,maximum):
    require(type(raw) is str and len(raw)<=(maximum+2)//3*4,"invalid SOS recovery evidence")
    result=base64.b64decode(raw,validate=True)
    require(0<len(result)<=maximum,"SOS recovery evidence exceeds limit")
    return result


def object_read(raw,why):
    if raw is None:
        raise ValueError(why)
    obj=json.loads(raw)
    require(type(obj) is dict and canonical_json(obj)==raw,why)
    return obj


def migrate(private_stage,download_dir,journal_parent,*,source,owner,original,ordinary,checkpoint=None,expected_dats=EXPECTED):
    validate_owner(source,owner)
    require(owner["schema"]==2 and private_stage.name==PREFIX+owner["nonce"] and
            download_dir.name=="Download","retry must own the exact v2 working copy")
    with absolute_dir(private_stage) as src,absolute_dir(download_dir) as download, \
            private_lock(journal_parent,owner["nonce"]) as jf:
        pub=os.open(private_stage.name,DIR,dir_fd=download)
        try:
            ids=scoped_identity(src,download,pub)
            require(len({tuple(v) for v in ids.values()})==3,"retry directories alias")
            source_record=record(canonical_json(source))
            observe(src,SOURCE,source_record)
            saved=read_prepared(jf)
            require(saved is not None and saved["source_record"]==source_record and
                    all(saved["journal"].get(k)==v for k,v in ids.items()),"initial compiler lease differs")
            no_json=no_json_plan(source,saved["owner"],saved["files"],saved["journal"],original,ordinary,
                                decode(saved["archive_b64"],MAX_RUBY),handoff(saved["owner"],saved["files"]))
            anchor=anchored_plan(source,no_json)
            seal=dict(schema=1,source=source_record,scope=ids,before=no_json.inventory_sha256,after=anchor.inventory_sha256)
            require(read_equal(jf,ANCHORED,4096)[0]==canonical_json(seal),"anchored compiler record differs")
            prereq=read_equal(jf,PREREQ,MAX_EVIDENCE)[0]
            old_retry=object_read(prereq,"official Decades preload recovery required")
            require(old_retry.keys()=={"schema","source","scope","anchored","has_private_preload","cache","log"} and
                    old_retry.get("schema")==1 and old_retry.get("source")==source_record and
                    old_retry.get("scope")==ids and old_retry.get("anchored")==anchor.inventory_sha256,
                    "official preload retry scope differs")

            observe(src,PRELOAD,PRELOAD_RECORD)
            stock_files=dict(anchor.files)
            stock_files[PRELOAD]=PRELOAD_RECORD
            stock_digest=record(canonical_json(stock_files))["sha256"]
            stock_journal=dict(saved["journal"],inventory=stock_digest,next=len(order(stock_files)))
            live_journal=state_read(jf)
            retry=read_equal(jf,PREPARED,MAX_EVIDENCE)[0]
            descriptor=dict(schema=1,source=source_record,scope=ids,transport=stock_digest,
                            prior=record(prereq),dat_lease=record(canonical_json(expected_dats)))
            boot=(owner["nonce"]+","+owner["scope_digest"]).encode("ascii")

            if retry is None:
                require(owner==anchor.owner and live_journal==stock_journal and
                        marker_bytes(pub)==handoff(anchor.owner,stock_files),
                        "the prior verified preload transfer is not complete")
                observed={rel:exact_bytes(pub,rel) for rel in CONTROLS}
                require(PBS<=stock_files.keys(),"native merge file inventory is incomplete")
                pairs={}
                for path in sorted(PBS):
                    require(stock_files[path]["size"]<=limit(path),"oversized private merge input")
                    prior=observe(src,path,stock_files[path],keep=True)
                    current=exact_bytes(pub,path)
                    pairs[path]=[encode(prior),encode(current)]
                payload=dict(descriptor,cache=encode(observed[CACHE]),log=encode(observed[LOG]),pbs=pairs)
            else:
                payload=object_read(retry,"native merged restart evidence is invalid")
                require(payload.keys()==descriptor.keys()|{"cache","log","pbs"} and
                        all(payload.get(k)==v for k,v in descriptor.items()) and
                        type(payload["pbs"]) is dict and payload["pbs"].keys()==PBS,
                        "native merged restart evidence identifies another workshop")
                observed={path:None for path in CONTROLS}
                observed.update({CACHE:decode(payload["cache"],MAX_RUBY),LOG:decode(payload["log"],MAX_LOG),
                                 REQUEST:boot,STAGE:b"compiler"})

            cache_meta=anchor.owner["before_outputs"][CACHE]
            require(cache_meta is not None or no_entry(src,CACHE),"private cache appeared unexpectedly")
            stock_cache=observe(src,CACHE,cache_meta,keep=True) if cache_meta is not None else None
            engine=observe(src,ENGINE_REQUEST,stock_files[ENGINE_REQUEST],keep=True)
            plugins={k:observe(src,row["source"],source["files"][row["source"]],keep=True)
                     for k,row in source["plugin_bindings"].items()}
            pbs={}
            for p,both in payload["pbs"].items():
                require(type(both) is list and len(both)==2 and p in stock_files,"invalid native merge snapshot")
                private,public_bytes=(decode(raw,limit(p)) for raw in both)
                reference=None
                if p.startswith("PBS/pokemon"):
                    rel=PARENT+p.rsplit("/",1)[1]
                    require(rel in stock_files and stock_files[rel]["size"]<=limit(p),"unattested or oversized SOS reference")
                    reference=observe(src,rel,stock_files[rel],keep=True)
                pbs[p]=(private,public_bytes,reference)
            new,steps=plan(source,anchor.owner,stock_files,stock_journal,anchor.replacements[0].after,
                           stock_cache,engine,observed,pbs,plugins)
            dat_bytes=verify_stock(stock_files,lambda p,m:observe(src,p,m,keep=True),expected=expected_dats)
            steps=steps[:-2]+tuple(("public",Replacement(p,None,raw)) for p,raw in sorted(dat_bytes.items()))+steps[-2:]
            require(owner in (anchor.owner,new.owner),"private owner changed unexpectedly")
            saved_bytes=canonical_json(payload)
            if retry is None:
                require(selected_files(src,source,anchor.owner)==stock_files,"unowned private SOS inputs")
                for path,rec in stock_files.items():
                    if path not in {CACHE,ENGINE_REQUEST,*PBS,*dat_bytes}:
                        verify_existing(pub,path,rec)
                for path in dat_bytes:
                    require(no_entry(pub,path),"audited missing DAT path has changed: "+path)
                for path in output_paths(owner)-stock_files.keys()-{CACHE}:
                    require(no_entry(pub,path),"unexpected partial output: "+path)
                require(len(saved_bytes)<=MAX_EVIDENCE,"SOS restart evidence too large")
                temp=make(jf,saved_bytes)
                try:
                    require(no_entry(jf,PREPARED),"SOS restart evidence already exists")
                    os.replace(temp,PREPARED,src_dir_fd=jf,dst_dir_fd=jf)
                    sync_dir(jf)
                finally:
                    try:
                        os.unlink(temp,dir_fd=jf)
                    except FileNotFoundError:
                        pass
            else:
                done=dict(stock_journal,inventory=new.inventory_sha256)
                if owner==new.owner and live_journal==done and marker_bytes(pub)==handoff(new.owner,new.files):
                    if exact_bytes(pub,REQUEST)==boot or any(not no_entry(pub,p) for p in (STAGE,RECEIPT,ERROR)):
                        return False

            def durable_check():
                require(read_equal(jf,PREPARED,MAX_EVIDENCE)[0]==saved_bytes,"private SOS evidence failed readback")

            def final_check():
                require(identity(os.stat(private_stage.name,dir_fd=download,follow_symlinks=False))==ids["workshop"],
                        "public SOS copy path was replaced")
                require(selected_files(src,source,new.owner)==new.files,"private revised SOS inventory differs")
                for path,rec in new.files.items():
                    if path!=REQUEST:
                        verify_existing(pub,path,rec)
                for path in (output_paths(new.owner)-new.files.keys())|{LOG,STAGE,ERROR,OUTPUT,RECEIPT}:
                    require(no_entry(pub,path),"SOS retry output claimed too early: "+path)
                require(marker_bytes(pub)==handoff(new.owner,new.files),"new SOS transport marker differs")

            return apply_retry(dict(public=pub,private=src,journal=jf),steps,
                               durable_check=durable_check,before_resume=final_check,checkpoint=checkpoint,
                               expected_dats=expected_dats)
        finally:
            os.close(pub)
