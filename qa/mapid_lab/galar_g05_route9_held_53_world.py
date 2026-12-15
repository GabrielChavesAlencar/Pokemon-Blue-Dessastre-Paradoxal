"""Combine authenticated Route 9 trainer/held hosts without mounting Route 9."""
from collections import deque
from hashlib import sha1,sha256
import json,os,re,sys
from pathlib import Path
import galar_postwick_pilot as native
from galar_g02_south_delta import load_checked
def ck(v,m):
    if not v:raise ValueError(m)
def sha(b):return sha256(b).hexdigest()
def enc(v):return(json.dumps(v,sort_keys=True,separators=(",",":"))+"\n").encode()
def reachable(mask,allow):
    q=deque([(19,1)]);d={(19,1)}
    while q:
        x,y=q.popleft()
        for p in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
            i,j=p
            if 0<=i<71 and 0<=j<81 and mask[j][i] in allow and p not in d:
                d.add(p);q.append(p)
    return d
def stage(world,typed,art,out):
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and all(q.resolve().parent==tmp and not q.is_symlink()
       for q in (world,typed,out)),"hosted detached source only")
    w0=(world/"receipt.json").read_bytes();c0=(typed/"receipt.json").read_bytes()
    w,c=map(json.loads,(w0,c0))
    ck(w["maps"]==53 and w["old_maps_unchanged"]==51 and w["eric_parties"]==3 and set(w["bound_regions"])=={"7018","7029"} and
       w["route9_tunnel_bay_outer_remain_unbound"] and c["predecessor"]==sha(w0) and c["assigned_map"] is None and
       c["active_battles"]==0 and not any(v[k] for v in (c,w) for k in ("native","installer","launch_permitted")),
       "route 9 predecessor or disabled scope changed")
    art_bytes=(art/"09-rota-09-v2.json").read_bytes()
    ck(sha1(f"blob {len(art_bytes)}\0".encode()+art_bytes).hexdigest()=="52289649f326a61be2c93086428408b07a3004ef",
       "not the exact approved source draft")
    art_png=(art/"09-rota-09-v2.png").read_bytes()
    ck(sha(art_png)=="aa1b3d94e8a65a502d4fcff31f040db7c062dc0a4a61b2fd74876a9495090c61","changed Route 9 source image")
    j=json.loads(art_bytes);mask=j["geometria"]["visual_mask_rows"]
    ends={(69,69),(69,77),(1,73)}
    dry=reachable(mask,"P");optimistic=reachable(mask,"PW")
    ck(j["dimensoes_grade"]==[71,81] and len(mask)==81 and all(len(r)==71 for r in mask) and
       len(dry)==146 and len(optimistic)==1553 and not optimistic&ends and
       all(mask[y][x]=="P" for x,y in ends),
       "don't invent a physical Route 9 path from the approved visual mask")
    catalog={k:load_checked(world,k,h) for k,h in w["files"].items()};outfiles=catalog.copy()
    blocked={7019,7030,7031,7032}
    ck(not blocked&native.loads(catalog["Data/MapInfos.rxdata"]).keys() and
       not any(blocked&{a[0],a[3]} for a in native.loads(catalog["Data/map_connections.dat"])) and
       c["teams"]["yell"]==[["LINOONE",39,1],["PANGORO",40,0]] and
       c["teams"]["marnie"]==[["LIEPARD",42,0],["TOXICROAK",43,0],["SCRAFTY",43,0],["MORPEKO",44,0]],
       "ground map or exact original typed parties differ")
    names={"trainers.dat","trainer_types.dat"}
    ck(c["catalog"].keys()==names,"unscoped trainer delta")
    for n,k in c["catalog"].items():
        path="Data/"+n
        ck(k["added"]==2 and k["before"]==sha(catalog[path]),"prior native table mismatch")
        outfiles[path]=load_checked(typed,n,k["after"])
    ck(sum(bool(re.fullmatch(r"Data/Map\d+\.rxdata",k)) for k in outfiles)==53 and
       {k for k,v in catalog.items() if outfiles[k]!=v}=={"Data/"+p for p in names},"unrelated native asset changed")
    p=Path(__file__).resolve().parents[2]/"scripts"/"regions"/"GalarRoute9HeldContacts.rb"
    gate=p.read_bytes()
    ck(gate.count(b"PINS={}.freeze")==1 and not any(k in gate for k in (b"pbTransferPlayer",b"pbSurf",b"pbReceiveItem")),
       "future local adapter tries to activate travel or duplicate a bike")
    report={"role":"route_09","requested_map":7019,"verified_map":None,"active":False,
       "contacts":["yell_win","doctor","marnie_win"],"must_reuse_same_owner_land_bike":True,
       "requires_circhester_badge":True,"visible_grass_only":sum(s.count("G") for s in mask),
       "dry_reachable":146,"optimistic_dry_and_water":1553,"service_targets_reached":0,
       "mount_pins":0,"geometric_host_unproved":True,"predecessor":sha(w0),"typed_receipt":sha(c0),
       "basis":sha(art_bytes),"action_adapter":sha(gate)}
    key="CandidateOnly/g05-route9-contacts-held.json"
    ck(key not in outfiles,"held source receipt already assigned")
    outfiles[key]=enc(report)
    out.mkdir()
    for n,b in outfiles.items():
        f=out/n;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(b)
    (out/"receipt.json").write_bytes(enc({**w,"repo_parent":sha(w0),"route9_party_count":2,"route9_held":report,
        "active_battles":0,"actual_transfers":0,"files":{k:sha(v) for k,v in sorted(outfiles.items())}}))
    print("MAPID_GALAR_G05_ROUTE9_STORY_TYPED_IN_53_MAP_SOURCE_OK maps_unchanged=53 original_battles=2 dry_water_targets=0 local_bike=true native=false")
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
