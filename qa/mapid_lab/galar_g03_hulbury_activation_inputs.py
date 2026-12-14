"""Seal the 24-map sandbox data world after merging exact Route 5 trainer data.

All general boot recipes and Game.exe remain untouched.
"""
from hashlib import sha256
import json,os,sys
from pathlib import Path
import galar_g02_full_r02_world as core
from galar_g02_south_delta import load_checked

BASE=Path(__file__).resolve().parents[2]
TRAINERS={"trainer_types.dat":2,"trainers.dat":5}
ROLES={7003,7004,7015}
LIB=["GalarRoute5Story.rb","GalarRoute5NativePages.rb","GalarHulburyStory.rb",
      "GalarHulburyArrival.rb","GalarHulburyNativeContacts.rb","GalarHulburyScratchHost.rb"]
def sha(v):return sha256(v).hexdigest()
def enc(v):return(json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n").encode()
def ck(v,m):
    if not v:raise ValueError(m)
def join(world,typed,story,out,packet):
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and all(x.resolve().parent==tmp and not x.is_symlink()
      for x in (world,typed,story,out,packet)) and not out.exists() and not packet.exists(),"fresh CI scratch")
    packed=(world/"receipt.json").read_bytes();w=json.loads(packed)
    t=json.loads((typed/"receipt.json").read_bytes());s=json.loads((story/"receipt.json").read_bytes())
    ck(w["candidate_maps"]==s["world_count"]==24 and w["rekeyed_hulbury"] and t["source"]==s["world"]==sha(packed) and
       not any(w[k] for k in ("native","installer","mounted","launcher_linked","hulbury_source_armed","expanded_boot_permitted")) and
       not any(t[k] for k in ("armed","native","installer","mounted")) and
       not any(s[k] for k in ("restaurant_open","scopes_published","native","installer")) and
       set(t["files"])==set(TRAINERS) and set(map(int,s["map_pins"]))==ROLES,"mismatched or already active candidate")
    f={key:load_checked(world,key,h) for key,h in w["files"].items()}
    pins={str(mid):sha(f[f"Data/Map{mid}.rxdata"]) for mid in ROLES}
    ck(s["map_pins"]==pins,"story pins and map files disagree")
    for filename,n in TRAINERS.items():
        path="Data/"+filename;old=f[path];row=t["files"][filename]
        ck(row["before"]==sha(old) and row["inserted"]==n,"stock trainer closure changed")
        f[path]=load_checked(typed,filename,row["after"])
    # The opening/rail manifest may list trainers for the title and starter.
    # Regenerate file hashes but do not issue a different railway journey.
    for rel in (core.OPEN,core.RAIL_MAN):
        m=json.loads(f[rel])
        for name in TRAINERS:
            k="Data/"+name
            if k in m["files"]:m["files"][k]=sha(f[k])
        f[rel]=enc(m)
    op=sha(f[core.OPEN]);prev=json.loads(f[core.OLD]);prev["manifest_candidate_sha256"]=op
    f[core.OLD]=enc(prev)
    rail=json.loads(f[core.RAIL_RECEIPT])
    ck(all(sha(f[f"Data/Map{r['id']}.rxdata"])==r["sha256"] for r in rail["maps"].values()),"rail geometry changed")
    rail["files"]={k:sha(f[k]) for k in rail["files"]}
    f[core.RAIL_RECEIPT]=enc(rail)
    audit=json.loads(f[core.AUDIT])
    ck(audit["reviewed_maps"]==24 and audit["guarded_hulbury_transfers"]==4,"world census changed")
    audit.update(opening_sha256=op,rail_cohort_receipt_sha256=sha(f[core.RAIL_RECEIPT]))
    f[core.AUDIT]=enc(audit)
    result={**w,"typed_route5_installed_in_candidate":True,
      "source_24_world_sha256":sha(packed),"nine_map_opening_sha256":op,"rail_audit_opening_sha256":op,
      "combined_audit_sha256":sha(f[core.AUDIT]),"files":{k:sha(v) for k,v in sorted(f.items())}}
    out.mkdir()
    for path,b in f.items():
        dest=out/path;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(b)
    raw=enc(result);(out/"receipt.json").write_bytes(raw)
    files={rel:load_checked(story,rel,h) for rel,h in s["files"].items()}
    for name in LIB:files[name]=(BASE/"scripts/regions"/name).read_bytes()
    host=(BASE/"scripts/regions/GalarHulburyActivation.rb").read_bytes()
    packet.mkdir()
    for k,b in files.items():(packet/k).write_bytes(b)
    (packet/"GalarHulburyActivation.rb").write_bytes(host)
    (packet/"receipt.json").write_bytes(enc({"schema":"galar-g03-hulbury-windows-activation-v1",
      "world":sha(raw),"map_pins":pins,"cohort":s["cohort"],"files":{k:sha(v) for k,v in files.items()},
      "restaurant_open":False,"native":False,"installer":False,"active":False}))
    (packet/"host-source.json").write_bytes(enc({"host":sha(host),"loader":"GalarHulburyActivation.rb",
      "packet":sha((packet/"receipt.json").read_bytes()),"launch_permitted":False}))
    print("MAPID_GALAR_G03_HULBURY_ACTIVATION_INPUTS_OK maps=24 trainers=5 sources=7 launch=false native=false")
if __name__=="__main__":join(*map(Path,sys.argv[1:]))
