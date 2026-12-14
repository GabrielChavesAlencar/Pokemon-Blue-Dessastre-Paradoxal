"""Re-seal the exact 15-map candidate, leaving southern story hooks inactive."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

import galar_g02_full_r02_world as r2
from galar_g02_rail_native_pack import RAIL_CONTACTS
from galar_g02_south_delta import load_checked

ROOT=Path(__file__).resolve().parents[2]
MAP="Data/Map7038.rxdata"
IDX="Data/MapInfos.rxdata"
TILES="Data/Tilesets.rxdata"
MODELS=("GalarSouthTrail.rb","GalarMeetupGift.rb","GalarNativeActionTransit.rb")

def sha(b):return sha256(b).hexdigest()
def ck(v,m):
    if not v:raise ValueError(m)
def enc(o):return(json.dumps(o,sort_keys=True,separators=(",",":"),ensure_ascii=False)+"\n").encode()
def swap(raw,old,new,label):
    ck(raw.count(old)==1,"scope anchor drift in "+label)
    return raw.replace(old,new,1)
def stage(world,delta,out):
    home=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.environ.get("GITHUB_ACTIONS")=="true" and all(p.resolve().parent==home and not p.is_symlink()
       for p in (world,delta,out)) and not out.exists(),"new hosted scratch only")
    original=(world/"receipt.json").read_bytes()
    first=json.loads(original)
    patch=(delta/"receipt.json").read_bytes();d=json.loads(patch)
    ck(d["schema"]=="galar-south-delta-v1" and d["base_world"]==sha(original) and
       d["map_count"]==15 and d["guarded_fixed_transfers"]==12 and
       d["stock_proof"]["southern_ids_absent_in_stock"]==[7002,7039,7042] and
       not any(d[k] for k in ("native","installer","gate_armed")) and not any(first[k] for k in ("native","mounted","installer","launcher_linked")),
       "not the verified unopened south delta")
    ck(set(d["changed"])=={MAP,IDX,TILES},"south delta tries to rewrite protected content")
    data={name:load_checked(world,name,pin) for name,pin in first["files"].items()}
    for name,row in d["changed"].items():
        ck(sha(data[name])==row["before"],"changed southern preimage")
        data[name]=load_checked(delta,name,row["after"])
    for name,h in d["added"].items():
        ck(name not in data and (name.startswith("Graphics/Tilesets/QA_Galar") or name in
          ("Data/Map7002.rxdata","Data/Map7039.rxdata","Data/Map7042.rxdata")),"unexpected southern overlay")
        data[name]=load_checked(delta,name,h)
    rail=json.loads(data[r2.RAIL_RECEIPT]); original_rail=rail["journey_digest"]
    rail["maps"]["meetup"]["sha256"]=sha(data[MAP])
    rows=[[k,v["id"],*v["size"],v["sha256"]] for k,v in sorted(rail["maps"].items())]
    edges=[[key,event,src,dst,*xy,*stand,face,other] for key,(src,dst,event,xy,stand,face,other) in sorted(RAIL_CONTACTS.items())]
    rail["journey_digest"]=sha(("galar:first-rail:v1\n"+"\n".join(",".join(map(str,row)) for row in rows+edges)).encode())
    ck(rail["journey_digest"]!=original_rail,"rail revision unchanged despite different Meetup pages")
    old_open=json.loads(data[r2.OPEN]); boot=json.loads(data[r2.OLD])
    old_rail_manifest=json.loads(data[r2.RAIL_MAN]); audit=json.loads(data[r2.AUDIT])
    old_open["files"].update({k:sha(data[k]) for k in (TILES,IDX)})
    old_rail_manifest["files"].update({k:sha(data[k]) for k in (TILES,IDX,MAP)})
    prior_meetup=old_rail_manifest["maps"]["7038"]
    ck(prior_meetup==[7305] and "7038" not in old_open["maps"] and len(old_open["maps"])==9,
       "opening role must not silently expand")
    old_rail_manifest["maps"]["7038"]=[7305,7330,7331]
    data[r2.RAIL_MAN]=enc(old_rail_manifest)
    data[r2.OPEN]=enc(old_open)
    # Preserve every original rail role/donor; only rotate pinned asset bytes.
    rail["files"]={path:sha(data[path]) for path in rail["files"]}
    data[r2.RAIL_RECEIPT]=enc(rail)
    ck(audit["reviewed_maps"]==12 and audit["guarded_rail_transfers"]==6 and
       audit["rail_journey_digest"]==original_rail,"wrong existing audit phase")
    audit.update(reviewed_maps=15,guarded_south_transfers=6,checked_transfer_commands=audit["checked_transfer_commands"]+6,
      opening_sha256=sha(data[r2.OPEN]),rail_cohort_receipt_sha256=sha(data[r2.RAIL_RECEIPT]),rail_journey_digest=rail["journey_digest"])
    data[r2.AUDIT]=enc(audit)
    bewit=r2.R+"GalarRailCohortWitness.rb"
    reboot=r2.R+"GalarRailScratchBoot.rb"
    data[bewit]=swap(data[bewit],b"meetup:[7305]",b"meetup:[7305,7330,7331]",bewit)
    data[reboot]=swap(data[reboot],b'[12,6,true,false,false,false]',b'[15,6,true,false,false,false]',reboot)
    boot["manifest_candidate_sha256"]=sha(data[r2.OPEN])
    data[r2.OLD]=enc(boot)
    for name in MODELS:
        content=(ROOT/"scripts/regions"/name).read_bytes()
        ck(len(content)<70000 and b'require ' not in content,"unexpected embedded southern source")
        data[r2.R+name]=content
    data[r2.R+"signed-south-delta.json"]=patch
    report={**first,"nine_map_opening_sha256":sha(data[r2.OPEN]),"south_delta_sha256":sha(patch),
       "combined_audit_sha256":sha(data[r2.AUDIT]),"rail_audit_opening_sha256":sha(data[r2.OPEN]),
       "rail_hooks":{k:sha(data[r2.R+k]) for k in first["rail_hooks"]},
       "candidate_maps":15,"rekeyed_south":True,"south_source_armed":False,
       "outer_before_south":sha(original),"files":{k:sha(v) for k,v in sorted(data.items())}}
    out.mkdir()
    for name,raw in data.items():
        dst=out/name;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(raw)
    (out/"receipt.json").write_bytes(enc(report))
    print("MAPID_GALAR_G02_SOUTH_REKEYED_WORLD_OK maps=15 new_rail_digest=true opening_roles=9 armed=false native=false")

if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
