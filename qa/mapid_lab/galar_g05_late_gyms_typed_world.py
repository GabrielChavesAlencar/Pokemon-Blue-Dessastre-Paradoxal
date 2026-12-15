"""Fingerprint/bind late gym catalogs against exact 46 source while leaving rewards inactive."""
from hashlib import sha256
from pathlib import Path
import json,os,re,sys
from galar_g02_south_delta import load_checked
T={"trainers.dat","trainer_types.dat","items.dat"}
def ck(v,m):
    if not v:raise ValueError(m)
def sha(v):return sha256(v).hexdigest()
def enc(v):return(json.dumps(v,sort_keys=True,separators=(",",":"))+"\n").encode()
def stage(world,compiled,out):
    t=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and all(
       p.resolve().parent==t and not p.is_symlink() for p in (world,compiled,out)),"hosted source only")
    wb=(world/"receipt.json").read_bytes();rb=(compiled/"receipt.json").read_bytes()
    w,r=map(json.loads,(wb,rb))
    ck(w["maps"]==46 and w["cup_story_parties"]==14 and r["predecessor_sha256"]==sha(wb) and
       r["active_battles"]==r["awarded_items"]==0 and set(r["catalog"])==T and not any(
       v["native"] or v["installer"] or v["launch_permitted"] for v in (w,r)),
       "incorrect source materialization")
    ck(r["roles"]["gordie"]["edition"]=="sword" and r["roles"]["melony"]["edition"]=="shield" and
       r["piers_no_dynamax_requires_host"] and r["raihan_doubles_requires_host"],"lost original variant or permission gate")
    assets={p:load_checked(world,p,h) for p,h in w["files"].items()}
    counts=sum(bool(re.fullmatch(r"Data/Map[0-9]+\.rxdata",k)) for k in assets)
    ck(counts==46,"campaign gained an unapproved map")
    for name,v in r["catalog"].items():
        f="Data/"+name
        ck(sha(assets[f])==v["before"] and v["appended"]==4,"late gym overwrite or missing definition")
        assets[f]=load_checked(compiled,name,v["after"])
    ck({k for k,b in assets.items() if sha(b)!=w["files"][k]}=={"Data/"+p for p in T},
       "unauthorized alteration outside three typed tables")
    out.mkdir()
    for name,raw in assets.items():
        p=out/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
    (out/"receipt.json").write_bytes(enc({"maps":46,"same_map_bytes":46,"prior_cup_parties":14,"gym_leader_additions":4,
     "dormant_tm_definitions":4,"late_gyms_source":sha(rb),"base_source":sha(wb),"active_bindings":False,
     "active_battles":0,"awarded_items":0,"native":False,"installer":False,"launch_permitted":False,
     "blocked_viaduct_maps":w["blocked_viaduct_maps"],"files":{p:sha(b) for p,b in sorted(assets.items())}}))
    print("MAPID_GALAR_G05_LATE_GYMS_IN_46_MAP_SOURCE_OK unchanged_maps=46 gym_teams=4 tm_definitions=4 native=false")
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
