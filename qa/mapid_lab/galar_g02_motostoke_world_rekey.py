"""Rebind the opening manifests to the detached Motostoke room union."""
import json
import os
from pathlib import Path
import sys
from hashlib import sha256

import galar_g02_full_r02_world as core
from galar_g02_south_delta import load_checked

def sha(b):return sha256(b).hexdigest()
def enc(x):return (json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(",",":"))+"\n").encode()
def ck(v,m):
    if not v:raise ValueError(m)
def stage(world,merged,out):
    tmp=Path(os.environ.get("RUNNER_TEMP","/")).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and all(p.resolve().parent==tmp and not p.is_symlink()
        for p in (world,merged,out)) and not out.exists(),"new hosted scratch only")
    before=(world/"receipt.json").read_bytes()
    w=json.loads(before)
    delta=(merged/"receipt.json").read_bytes()
    m=json.loads(delta)
    ck(w["rekeyed_south"] and w["candidate_maps"]==15 and not w["native"] and not w["south_source_armed"] and
      m["base_world"]==sha(before) and m["map_count"]==18 and m["added_maps"]==3 and
      m["stock_proof"]["southern_ids_absent_in_stock"]==[7101,7102,7103] and
      m["confirmed_motostoke_transfers"]==8 and not any(m[k] for k in ("native","installer","mounted","armed")),
      "require exact detached Motostoke proof")
    all_files={k:load_checked(world,k,p) for k,p in w["files"].items()}
    ck(set(m["changed"])=={"Data/Map7002.rxdata","Data/MapInfos.rxdata","Data/Tilesets.rxdata",
                     "Data/trainers.dat","Data/trainer_types.dat","Data/items.dat"} and
       set(m["added"])=={f"Data/Map{i}.rxdata" for i in (7101,7102,7103)}|{
                     f"Graphics/Tilesets/QA_Galar_Motostoke_{k}.png" for k in ("lobby","budew","arena")}|{
                     "Graphics/Trainers/BLUE_GALAR_MOTOSTOKE_R03_HOP.png"},
       "unexpected active file or asset beyond the authorized room set")
    for rel,proof in m["changed"].items():
        ck(sha(all_files[rel])==proof["before"],"stale binary replacement in "+rel)
        all_files[rel]=load_checked(merged,rel,proof["after"])
    for rel,pin in m["added"].items():
        ck(rel not in all_files,"overlapping Motostoke scratch file")
        all_files[rel]=load_checked(merged,rel,pin)
    opening=json.loads(all_files[core.OPEN])
    rail_candidate=json.loads(all_files[core.RAIL_MAN])
    first_rc=json.loads(all_files[core.OLD])
    rail=json.loads(all_files[core.RAIL_RECEIPT])
    audit=json.loads(all_files[core.AUDIT])
    old_rail=rail["journey_digest"]
    # Only generic shared catalogs changed inside the nine-map opening. Its
    # starter, Weald and Wedgehurst bytes + all scenario IDs are untouched.
    for view in (opening,rail_candidate):
        for rel in m["changed"]:
            if rel in view["files"]:view["files"][rel]=sha(all_files[rel])
    all_files[core.OPEN]=enc(opening);all_files[core.RAIL_MAN]=enc(rail_candidate)
    rail["files"]={p:sha(all_files[p]) for p in rail["files"]}
    ck(rail["journey_digest"]==old_rail and all(
       sha(all_files[f"Data/Map{rec['id']}.rxdata"])==rec["sha256"] for rec in rail["maps"].values()),
       "role geometry and native railway digest must not change")
    all_files[core.RAIL_RECEIPT]=enc(rail)
    first_rc["manifest_candidate_sha256"]=sha(all_files[core.OPEN])
    all_files[core.OLD]=enc(first_rc)
    ck(audit["reviewed_maps"]==15 and audit["guarded_rail_transfers"]==6 and audit["guarded_south_transfers"]==6,
       "cannot rekey G02 audit without the earlier path proof")
    audit.update(reviewed_maps=18,guarded_motostoke_transfers=8,
      checked_transfer_commands=audit["checked_transfer_commands"]+8,
      opening_sha256=sha(all_files[core.OPEN]),rail_cohort_receipt_sha256=sha(all_files[core.RAIL_RECEIPT]))
    all_files[core.AUDIT]=enc(audit)
    stage=core.R+"GalarRailScratchBoot.rb"
    old=b'[15,6,true,false,false,false]'
    ck(all_files[stage].count(old)==1,"wrong scope guard on the composed host")
    all_files[stage]=all_files[stage].replace(old,b'[18,6,true,false,false,false]',1)
    all_files[core.R+"motostoke-world-delta.json"]=delta
    report={**w,"candidate_maps":18,"rekeyed_motostoke":True,"motostoke_source_armed":False,
      "motostoke_world_delta_sha256":sha(delta),"source_15_world_sha256":sha(before),
      "combined_audit_sha256":sha(all_files[core.AUDIT]),
      "nine_map_opening_sha256":sha(all_files[core.OPEN]),"rail_audit_opening_sha256":sha(all_files[core.OPEN]),
      "rail_hooks":{k:sha(all_files[core.R+k]) for k in w["rail_hooks"]},
      "files":{k:sha(v) for k,v in sorted(all_files.items())}}
    out.mkdir()
    for key,b in all_files.items():
        p=out/key;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
    (out/"receipt.json").write_bytes(enc(report))
    print("MAPID_GALAR_G02_MOTOSTOKE_REKEYED_WORLD_OK maps=18 opening_roles=9 rail_unchanged=true armed=false native=false")
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
