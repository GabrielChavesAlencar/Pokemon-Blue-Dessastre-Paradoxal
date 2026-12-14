"""Assemble a sealed 28-map world and bind signed interior-source packets.

No boot file, personal profile, native battle or installer is opened.
"""
from hashlib import sha256
from pathlib import Path
import json,os,sys
import galar_postwick_pilot as native
import galar_g02_full_r02_world as core
from galar_g02_south_delta import load_checked

ROOT=Path(__file__).resolve().parents[2]
REPLACED={"Data/Map7004.rxdata","Data/MapInfos.rxdata","Data/Tilesets.rxdata"}
TABLES={"Data/items.dat","Data/trainers.dat","Data/trainer_types.dat"}
def sha(x):return sha256(x).hexdigest()
def enc(x):return(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False)+"\n").encode()
def ck(v,m):
    if not v:raise ValueError(m)
def stage(world,delta,travel,catalog,old_packet,out,packet):
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and not packet.exists() and all(
       p.resolve().parent==tmp and not p.is_symlink() for p in (world,delta,travel,catalog,old_packet,out,packet)),"fresh hosted scratch only")
    wr,dr,tr,cr,hr=[(p/"receipt.json").read_bytes() for p in (world,delta,travel,catalog,old_packet)]
    w,d,t,c,h=map(json.loads,(wr,dr,tr,cr,hr))
    mids=d["qa_roles"]
    ck(w["candidate_maps"]==24 and w["typed_route5_installed_in_candidate"] and
       [d["map_count"],d["source"],t["source"],c["world"],h["world"]]==[28,sha(wr),sha(dr),sha(wr),sha(wr)] and
       all(not r["native"] for r in (w,d,t,c,h)) and not (d["armed"] or t["armed"] or w["expanded_boot_permitted"] or
       d["reservation_in_production"] or h["restaurant_open"] or c["mounted"]) and
       set(c["files"])==TABLES and set(t["roles"])==set(mids)|{"city"},"mismatched exact geometry / typed recipe")
    files={k:load_checked(world,k,v) for k,v in w["files"].items()}
    old=files.copy()
    ck(set(d["delta"])&set(old)==REPLACED and set(d["delta"])-REPLACED==
       {f"Data/Map{x}.rxdata" for x in mids.values()}|{f"Graphics/Tilesets/QA_Galar_Hulbury_{k}.png" for k in mids},
       "28-map geometry unexpectedly touched old data")
    for rel,item in d["delta"].items():
        prior=sha(old[rel]) if rel in old else None
        ck(prior==item["before"],"old data did not grant edit authority: "+rel)
        files[rel]=load_checked(delta/"delta",rel,item["after"])
    for rel,item in c["files"].items():
        ck(item["before"]==sha(old[rel]),"catalog does not belong to this world")
        files[rel]=load_checked(catalog,Path(rel).name,item["after"])
    travel_bank={str(x):sha(files[f"Data/Map{x}.rxdata"]) for x in t["roles"].values()}
    ck(travel_bank==t["map_pins"] and all(files[k]==v for k,v in old.items() if k not in REPLACED|TABLES),
       "changed non-Hulbury maps or asset")
    # New world seed rekeys only manifest file digests. The original trains,
    # starter, and identity certificate cannot be changed by these rooms.
    for key in (core.OPEN,core.RAIL_MAN):
        data=json.loads(files[key])
        for rel in (REPLACED|TABLES)&data["files"].keys():
            data["files"][rel]=sha(files[rel])
        files[key]=enc(data)
    op=sha(files[core.OPEN]);old_scoped=json.loads(files[core.OLD]);old_scoped["manifest_candidate_sha256"]=op
    files[core.OLD]=enc(old_scoped)
    rail=json.loads(files[core.RAIL_RECEIPT])
    ck(all(sha(files[f"Data/Map{r['id']}.rxdata"])==r["sha256"] for r in rail["maps"].values()),"first railway changed")
    rail["files"]={k:sha(files[k]) for k in rail["files"]}
    files[core.RAIL_RECEIPT]=enc(rail)
    audit=json.loads(files[core.AUDIT])
    ck(audit["reviewed_maps"]==24 and audit["guarded_hulbury_transfers"]==4,"unexpected prior transfer audit")
    audit.update(reviewed_maps=28,guarded_hulbury_interior_transfers=8,
       checked_transfer_commands=audit["checked_transfer_commands"]+8,opening_sha256=op,
       rail_cohort_receipt_sha256=sha(files[core.RAIL_RECEIPT]))
    files[core.AUDIT]=enc(audit)
    files[core.R+"hulbury-interiors-world-delta.json"]=dr
    w2={**w,"candidate_maps":28,"rekeyed_hulbury_interiors":True,"typed_first_three_and_lunch":True,
        "source_24_typed_world_sha256":sha(wr),"hulbury_interiors_delta_sha256":sha(dr),
        "nine_map_opening_sha256":op,"rail_audit_opening_sha256":op,"combined_audit_sha256":sha(files[core.AUDIT]),
        "files":{k:sha(v) for k,v in sorted(files.items())}}
    data=enc(w2)
    out.mkdir()
    for rel,b in files.items():
        f=out/rel;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(b)
    (out/"receipt.json").write_bytes(data)
    out_assets={k:load_checked(old_packet,k,pin) for k,pin in h["files"].items()}
    contacts=json.loads(out_assets["hulbury-contacts.json"])
    cast=json.loads(out_assets["hulbury-cast.json"])
    ck(contacts["map_sha256"]==cast["candidate_map_sha256"]==w["files"]["Data/Map7004.rxdata"],"bad old cast preimage")
    hc=travel_bank["7004"]
    contacts["map_sha256"]=hc
    out_assets["hulbury-contacts.json"]=enc(contacts)
    cast.update(candidate_map_sha256=hc,story_contact_candidate_sha256=sha(out_assets["hulbury-contacts.json"]))
    out_assets["hulbury-cast.json"]=enc(cast)
    out_assets["GalarHulburyInteriorTravel.rb"]=load_checked(travel,"GalarHulburyInteriorTravel.rb",t["script"])
    out_assets["doors-receipt.json"]=tr
    rows=d["interior_actors"]
    signing=[]
    for role,actors in sorted(rows.items()):
        for who,row in sorted(actors.items()):
            signing.append(",".join(map(str,[role,mids[role],who,row["event"],*row["tile"],*row["stand"],row["face"],row["name"]])))
    digest=sha(("galar:hulbury:interior:v1\n"+"\n".join(signing)).encode())
    cohort=sha(dr+enc(travel_bank))
    gate=(ROOT/"scripts/regions/GalarHulburyInteriorActions.rb").read_bytes()
    needle=b"  PINS={}.freeze"
    ck(gate.count(needle)==1,"no production interior pins allowed")
    out_assets["GalarHulburyInteriorActions.rb"]=gate.replace(needle,f'  PINS={{"{cohort}"=>"{digest}"}}.freeze'.encode(),1)
    out_assets["interior-actions-receipt.json"]=enc({"world":sha(data),"cohort":cohort,
      "rooms":mids,"actors":rows,"map_pins":travel_bank,"travel":sha(tr),"native":False,"armed":False})
    packet.mkdir()
    for key,b in out_assets.items():(packet/key).write_bytes(b)
    (packet/"receipt.json").write_bytes(enc({"scope":"galar-hulbury-28-authored-program-v1","world":sha(data),
      "maps":travel_bank,"files":{k:sha(b) for k,b in sorted(out_assets.items())},"water_runtime":False,"gym_battles_runtime":False,
      "launch_permitted":False,"native":False,"installer":False,"armed":False}))
    print("MAPID_GALAR_G03_HULBURY_28_TYPED_WORLD_PACKET_OK maps=28 portals=8 actors=11 leaders=3 scoped_tms=4 launch=false native=false")
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
