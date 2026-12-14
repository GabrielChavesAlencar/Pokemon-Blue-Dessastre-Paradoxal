"""Propose four isolated Galar room IDs after stock / candidate use audit.

Never writes the central registry, activates a room, or authorizes a release.
"""
from hashlib import sha256
import json,os,re,sys
from pathlib import Path
import galar_postwick_pilot as native
from galar_g02_south_delta import audit_stock,load_checked
from registry import validate,BLOCKS

ROOT=Path(__file__).resolve().parents[2]
ROOMS=("lobby","mission","arena","captains_table")
QA_BAND=range(7940,7960)
def sha(raw):return sha256(raw).hexdigest()
def enc(o):return(json.dumps(o,sort_keys=True,separators=(",",":"),ensure_ascii=False)+"\n").encode()
def ck(v,m):
    if not v:raise ValueError(m)
def stage(world,stock,out):
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and all(p.resolve().parent==tmp and not p.is_symlink()
        for p in (world,out)) and not out.exists(),"require new QA candidate")
    wbytes=(world/"receipt.json").read_bytes();w=json.loads(wbytes)
    ck(w["candidate_maps"]==24 and w["rekeyed_hulbury"] and w["typed_route5_installed_in_candidate"] and
       not any(w[k] for k in ("native","mounted","installer","expanded_boot_permitted")),
       "wrong isolated MapID profile")
    f={k:load_checked(world,k,h) for k,h in w["files"].items()}
    def keys(rel):
        obj=native.loads(f[rel])
        ck(isinstance(obj,dict),"can't use unknown registry format: "+rel)
        return {k for k in obj if isinstance(k,int)}
    stock_before=json.loads(f["Runtime/rail-stock-audit.json"])
    idx=keys("Data/MapInfos.rxdata")
    metadata=keys("Data/map_metadata.dat") if "Data/map_metadata.dat" in f else set()
    connections={p for r in native.loads(f["Data/map_connections.dat"]) for p in (r[0],r[3])}
    mounted=set();targets=set();dynamic=0
    for path,body in f.items():
        m=re.fullmatch(r"Data/Map(\d+)\.rxdata",path)
        if not m:continue
        mid=int(m.group(1));mounted.add(mid)
        for e in native.loads(body).attrs["@events"].values():
            for page in e.attrs["@pages"]:
                for cmd in page.attrs["@list"]:
                    if cmd.attrs["@code"]!=201:continue
                    p=cmd.attrs["@parameters"]
                    ck(len(p)>=2,"invalid native transfer")
                    if p[0]==0:targets.add(p[1])
                    else:dynamic+=1
    ck(dynamic==0,"there are dynamic map destinations; cannot prove QA candidate IDs free")
    regpath=ROOT/"qa/mapid_lab/extended_registry.json"
    rb=regpath.read_bytes();reg=json.loads(rb);registered=set(validate(reg))
    occupied=idx|metadata|connections|mounted|targets|registered|{int(n) for n in reg["quarantine"]}
    lo,hi=BLOCKS["galar"]
    free=[n for n in QA_BAND if lo<=n<=hi and n not in occupied]
    ck(len(free)>=4 and {7003,7004,7015}<=mounted,"QA namespace exhausted")
    proposed=dict(zip(ROOMS,free))
    used=set(proposed.values())
    proof=audit_stock(stock,stock_before,watch=used)
    ck(proof["southern_ids_absent_in_stock"]==sorted(used) and not used&occupied,"native IDs already occupied")
    # audit_stock authenticates all of these stock bytes. Check the proposed
    # watch set against actual stock Command201 targets, not only the early
    # railway's older hard-coded peer set.
    late_stock=0
    for path in sorted((stock/"Data").glob("Map*.rxdata")):
        if not re.fullmatch(r"Map\d+\.rxdata",path.name):continue
        for e in native.loads(path.read_bytes()).attrs["@events"].values():
            for page in e.attrs["@pages"]:
                for cmd in page.attrs["@list"]:
                    if cmd.attrs["@code"]!=201:continue
                    args=cmd.attrs["@parameters"]
                    ck(len(args)>=2 and not(args[0]==0 and args[1] in used),"stock fixed transfer targets a proposed room")
                    late_stock+=1
    ck(late_stock==1123,"stock fixed target scan incomplete")
    out.mkdir()
    (out/"receipt.json").write_bytes(enc({"scope":"galar-hulbury-interior-id-proposal-v1","world":sha(wbytes),
       "registry":sha(rb),"proposal":proposed,"fixed_targets_checked":len(targets),
       "metadata_ids_checked":len(metadata),"stock_proof":proof,"production_reservation":False,
       "requires_active_overlay_audit_before_mount":True,"native":False,"installer":False}))
    print("MAPID_GALAR_G03_HULBURY_INTERIOR_ID_PROPOSALS_OK rooms=4 shared_registry_untouched=true native=false")
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
