"""Rebind the detached G03 delta without changing the stock opening or main installer."""
from hashlib import sha256
from pathlib import Path
import os,json,sys
import galar_g02_full_r02_world as core
from galar_g02_south_delta import load_checked
from galar_g03_mine_world_port import ALIASES, PORTRAITS
import galar_postwick_pilot as native

IDS={7003,7013,7014,7026}
CHANGE={"Data/Map7002.rxdata","Data/MapInfos.rxdata","Data/Tilesets.rxdata","Data/trainers.dat","Data/trainer_types.dat","Data/items.dat"}
ADD={f"Data/Map{x}.rxdata" for x in IDS}|{
    f"Graphics/Tilesets/QA_Galar03_{key}.png" for key in ("r03","mine","r04","turffield")}
ADD|=set(ALIASES)|{"Graphics/Characters/BlueGalarRoute3HealerQA.png"}|{f"Graphics/Trainers/BLUE_GALAR_R03_{role}.png" for role in PORTRAITS}
POSSIBLE_STOCK={f"Graphics/Characters/trainer_{x}.png" for x in ("LASS","YOUNGSTER","GENTLEMAN")}
def sha(b):return sha256(b).hexdigest()
def enc(o):return (json.dumps(o,sort_keys=True,separators=(",",":"),ensure_ascii=False)+"\n").encode()
def ck(v,s):
    if not v:raise ValueError(s)
def stage(world,delta,out):
    root=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and all(
       p.resolve().parent==root and not p.is_symlink() for p in (world,delta,out)),"fresh hosted scratch only")
    wr=(world/"receipt.json").read_bytes();w=json.loads(wr)
    dr=(delta/"receipt.json").read_bytes();d=json.loads(dr)
    ck(w["candidate_maps"]==18 and w["rekeyed_motostoke"] and
       [w[k] for k in ("native","installer","mounted","launcher_linked","motostoke_source_armed")]==[False]*5 and
       d["source"]==sha(wr) and d["candidate_maps"]==22 and set(d["new_ids"])==IDS and d["guarded_actions"]==8 and
       [d[k] for k in ("native","installer","new_mounted","assigned_in_production")]==[False]*4 and
       set(d["delta"])==CHANGE|ADD|(POSSIBLE_STOCK-set(w["files"])),"unexpected Mine payload or already active world")
    stock=d["stock_untouched"]
    ck(stock["southern_ids_absent_in_stock"]==sorted(IDS),"original IDs overlap")
    written={k:load_checked(world,k,h) for k,h in w["files"].items()}
    city="Data/Map7002.rxdata";old_city=native.loads(written[city]).attrs
    for name,row in d["delta"].items():
        before=sha(written[name]) if name in written else None
        ck(row["before"]==before and (name in CHANGE)==(before is not None),"wrong preimage: "+name)
        written[name]=load_checked(delta/"delta",name,row["after"])
    actual=native.loads(written[city]).attrs
    ck(set(actual["@events"])==set(old_city["@events"])|{7360} and
       all(actual["@events"][k]==v for k,v in old_city["@events"].items()) and
       all(actual[k]==v for k,v in old_city.items() if k!="@events"),"Motostoke changed beyond west Action")
    rail=json.loads(written[core.RAIL_RECEIPT])
    rail_before=rail["journey_digest"]
    for rel in (core.OPEN,core.RAIL_MAN):
        obj=json.loads(written[rel])
        for key in CHANGE&obj["files"].keys():obj["files"][key]=sha(written[key])
        written[rel]=enc(obj)
    readback=json.loads(written[core.OLD]);readback["manifest_candidate_sha256"]=sha(written[core.OPEN])
    written[core.OLD]=enc(readback)
    rail["files"]={k:sha(written[k]) for k in rail["files"]}
    ck(rail["journey_digest"]==rail_before and all(
       sha(written[f"Data/Map{v['id']}.rxdata"])==v["sha256"] for v in rail["maps"].values()),
       "G03 must not edit or reissue a rail journey")
    written[core.RAIL_RECEIPT]=enc(rail)
    audit=json.loads(written[core.AUDIT])
    ck([audit[x] for x in ("reviewed_maps","guarded_rail_transfers","guarded_motostoke_transfers")]==[18,6,8],
       "previous union audit differs")
    audit.update(reviewed_maps=22,guarded_first_mine_transfers=8,
       checked_transfer_commands=audit["checked_transfer_commands"]+8,
       opening_sha256=sha(written[core.OPEN]),rail_cohort_receipt_sha256=sha(written[core.RAIL_RECEIPT]))
    written[core.AUDIT]=enc(audit)
    seal=core.R+"GalarRailScratchBoot.rb"
    old=b'[18,6,true,false,false,false]'
    ck(written[seal].count(old)==1,"candidate guard differs")
    written[seal]=written[seal].replace(old,b'[22,6,true,false,false,false]',1)
    written[core.R+"mine-world-delta.json"]=dr
    result={**w,"candidate_maps":22,"rekeyed_first_mine":True,"first_mine_source_armed":False,
      "mine_world_delta_sha256":sha(dr),"source_18_world_sha256":sha(wr),
      "combined_audit_sha256":sha(written[core.AUDIT]),
      "nine_map_opening_sha256":sha(written[core.OPEN]),"rail_audit_opening_sha256":sha(written[core.OPEN]),
      "rail_hooks":{k:sha(written[core.R+k]) for k in w["rail_hooks"]},
      "files":{k:sha(v) for k,v in sorted(written.items())}}
    out.mkdir()
    for key,b in written.items():
        path=out/key;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(b)
    (out/"receipt.json").write_bytes(enc(result))
    print("MAPID_GALAR_G03_MINE_WORLD_REKEY_OK maps=22 opening_roles=9 rail_unchanged=true armed=false native=false")
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
