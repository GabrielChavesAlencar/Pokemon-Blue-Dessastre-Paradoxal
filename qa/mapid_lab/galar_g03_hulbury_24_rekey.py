"""Rekey the exact G03 Hulbury delta as a sealed 24-map QA data world.

Compatibility seal only: no activation or native gameplay happens here.
"""
import json,os,sys
from hashlib import sha256
from pathlib import Path
import galar_g02_full_r02_world as core
from galar_g02_south_delta import load_checked
import galar_postwick_pilot as native

TOUCH={"Data/Map7003.rxdata","Data/MapInfos.rxdata","Data/Tilesets.rxdata"}
ADD={"Data/Map7004.rxdata","Data/Map7015.rxdata",
     "Graphics/Tilesets/QA_Galar04_Route5.png","Graphics/Tilesets/QA_Galar03_Hulbury.png"}
EXTRA={"Graphics/Characters/trainer_BLUE_GALAR_HOP_QA.png","Graphics/Trainers/BLUE_GALAR_ROUTE5_YELL.png",
      "Graphics/Characters/trainer_BLUE_GALAR_NESSA_QA.png","Graphics/Trainers/BLUE_GALAR_ROUTE5_HOP.png",
      "Graphics/Characters/trainer_YOUNGSTER.png","Graphics/Characters/trainer_GENTLEMAN.png","Graphics/Trainers/YOUNGSTER.png"}
def sha(x):return sha256(x).hexdigest()
def enc(v):return (json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=False)+"\n").encode()
def ck(v,m):
    if not v:raise ValueError(m)
def stage(world,delta,out):
    root=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and all(
       p.resolve().parent==root and not p.is_symlink() for p in (world,delta,out)),"fresh hosted scratch required")
    rb=(world/"receipt.json").read_bytes();w=json.loads(rb)
    db=(delta/"receipt.json").read_bytes();d=json.loads(db)
    ck(w["candidate_maps"]==22 and w["rekeyed_first_mine"] and
       list(d[k] for k in ("from","maps","new_ids","guarded"))==[sha(rb),24,[7004,7015],4] and
       [d[k] for k in ("new_mount","native","installer","trainer_catalogs_live")]==[False]*4 and
       TOUCH|ADD<=set(d["delta"])<=TOUCH|ADD|EXTRA and
       [w[k] for k in ("native","installer","mounted","launcher_linked","first_mine_source_armed")]==[False]*5,
       "untrusted proposed delta or prior mount")
    shadow={k:load_checked(world,k,h) for k,h in w["files"].items()}
    old=shadow.copy()
    for rel,item in d["delta"].items():
        present=shadow.get(rel)
        ck((present is not None)==(rel in TOUCH) and (sha(present) if present is not None else None)==item["before"],
           "conflicting predecessor material "+rel)
        shadow[rel]=load_checked(delta/"delta",rel,item["after"])
    ck(all(shadow[k]==v for k,v in old.items() if k not in TOUCH),"unlisted original changed")
    for mid in (7004,7015):
        ck(sha(shadow[f"Data/Map{mid}.rxdata"])==d["new_maps"][str(mid)],"new approved board digest mismatched")
    idx=native.loads(shadow["Data/MapInfos.rxdata"])
    old_idx=native.loads(old["Data/MapInfos.rxdata"])
    ck(set(idx)==set(old_idx)|{7004,7015} and all(idx[k]==v for k,v in old_idx.items()),"MapInfo rewrote earlier data")
    rail=json.loads(shadow[core.RAIL_RECEIPT])
    ck(rail["journey_digest"]==d["rail_journey_preserved"] and
       all(sha(shadow[f"Data/Map{x['id']}.rxdata"])==x["sha256"] for x in rail["maps"].values()),
       "rekey cannot rewrite the first railway")
    for rel in (core.OPEN,core.RAIL_MAN):
        o=json.loads(shadow[rel])
        for path in TOUCH&o["files"].keys():o["files"][path]=sha(shadow[path])
        shadow[rel]=enc(o)
    opening=sha(shadow[core.OPEN])
    previous=json.loads(shadow[core.OLD]);previous["manifest_candidate_sha256"]=opening
    shadow[core.OLD]=enc(previous)
    rail["files"]={k:sha(shadow[k]) for k in rail["files"]}
    shadow[core.RAIL_RECEIPT]=enc(rail)
    r=json.loads(shadow[core.AUDIT])
    ck([r[key] for key in ("reviewed_maps","guarded_rail_transfers","guarded_motostoke_transfers","guarded_first_mine_transfers")]==
       [22,6,8,8] and "guarded_hulbury_transfers" not in r,"unexpected predecessor audit")
    r.update(reviewed_maps=24,guarded_hulbury_transfers=4,
       checked_transfer_commands=r["checked_transfer_commands"]+4,opening_sha256=opening,
       rail_cohort_receipt_sha256=sha(shadow[core.RAIL_RECEIPT]))
    shadow[core.AUDIT]=enc(r)
    # Do not arm the old 22-map bootstrap. Keep it byte-identical and
    # deliberately inconsistent with this expanded map count until 24-map
    # handlers are generated and their compatibility proof has passed.
    shadow[core.R+"hulbury-world-delta.json"]=db
    new_receipt={**w,"candidate_maps":24,"rekeyed_hulbury":True,
       "source_22_world_sha256":sha(rb),"hulbury_delta_sha256":sha(db),
       "combined_audit_sha256":sha(shadow[core.AUDIT]),"nine_map_opening_sha256":opening,
       "rail_audit_opening_sha256":opening,"hulbury_source_armed":False,"expanded_boot_permitted":False,
       "files":{k:sha(v) for k,v in sorted(shadow.items())}}
    out.mkdir()
    for rel,data in shadow.items():
        p=out/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
    (out/"receipt.json").write_bytes(enc(new_receipt))
    print("MAPID_GALAR_G03_HULBURY_24_MAP_REKEY_OK maps=24 rail_unchanged=true guards_armed=false native=false")
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
