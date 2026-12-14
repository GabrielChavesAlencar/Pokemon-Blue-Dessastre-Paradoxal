"""Compose the exact mapped corridor and typed assets as a non-bootable source tree."""
import json,os,sys
from pathlib import Path
from hashlib import sha256
from galar_g02_south_delta import load_checked
import galar_postwick_pilot as native
ROOT=Path(__file__).resolve().parents[2]
def sha(b):return sha256(b).hexdigest()
def enc(x):return(json.dumps(x,sort_keys=True,separators=(",",":"))+"\n").encode()
def ck(v,msg):
    if not v:raise ValueError(msg)
def stage(world,delta,art,cast,hop,travel,out):
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.environ.get("GITHUB_ACTIONS")=="true" and not out.exists() and all(
        p.resolve().parent==tmp and not p.is_symlink() for p in (world,delta,art,cast,hop,travel,out)),"isolated CI only")
    wr,dr,ar,cr,hr,tr=[(p/"receipt.json").read_bytes() for p in (world,delta,art,cast,hop,travel)]
    w,d,a,c,h,t=map(json.loads,(wr,dr,ar,cr,hr,tr))
    ck(w["candidate_maps"]==28 and d["map_count"]==30 and d["base"]==sha(wr)
       and a["corridor"]==c["corridor"]==t["revision"]==sha(dr) and h["base"]==sha(cr)
       and h["not_an_opponent"] and len(h["variants"])==3 and not w["expanded_boot_permitted"]
       and all(not p["native"] for p in (w,d,a,c,h,t)) and not any(p["armed"] for p in (d,a,t)),"bad source chain")
    original={k:load_checked(world,k,v) for k,v in w["files"].items()}
    files=original.copy()
    edits={"Data/Map7002.rxdata","Data/Map7004.rxdata","Data/MapInfos.rxdata","Data/Tilesets.rxdata"}
    extras={"Data/Map7027.rxdata","Data/Map7028.rxdata","Graphics/Tilesets/QA_Galar04_mine2.png","Graphics/Tilesets/QA_Galar04_MotostokeOutskirts.png"}
    ck(set(d["delta"])==edits|extras and not extras&set(original),"edits escaped the corridor")
    for k,entry in d["delta"].items():
        ck(entry["before"]==(sha(original[k]) if k in original else None),"wrong map/catalog preimage")
        files[k]=load_checked(delta/"delta",k,entry["after"])
    for k,entry in h["catalogs"].items():
        path="Data/"+k
        ck(k in ("trainers.dat","trainer_types.dat") and sha(original[path])==c["catalogs"][k]["before"]
            and c["catalogs"][k]["after"]==entry["before"],"wrong typed trainer chain")
        load_checked(cast,k,entry["before"])
        files[path]=load_checked(hop,k,entry["after"])
    for k,entry in a["files"].items():
        ck(k.startswith(("Graphics/Characters/BlueGalar","Graphics/Trainers/BLUE_GALAR_")) and k not in files,
            "unexpected or conflicting stock art")
        files[k]=load_checked(art,k,entry["sha256"])
    ids={int(p[8:-7]) for p in files if p.startswith("Data/Map") and p.endswith(".rxdata") and p[8:-7].isdigit()}
    table=native.loads(files["Data/MapInfos.rxdata"])
    ck(len(ids)==30 and ids<=set(table) and
        set(table)-set(native.loads(original["Data/MapInfos.rxdata"]))=={7027,7028},"map ID index changed beyond corridor")
    seats=d["mine_story_actions"];mine=files["Data/Map7027.rxdata"];map_pin=sha(mine)
    m=native.loads(mine).attrs
    for row in seats.values():
        name=row["sprite_role"]
        pg=m["@events"][row["id"]].attrs["@pages"][0].attrs
        ck(pg["@graphic"].attrs["@character_name"]==name.encode() and f"Graphics/Characters/{name}.png" in files,
           "signed Mine event lacks its art")
    lines=[",".join(map(str,[k,e["id"],*e["action"],*e["stand"],e["face"],e["sprite_role"]])) for k,e in sorted(seats.items())]
    key=sha(dr+ar+hr)
    pin=sha("\n".join(["galar:mine2:scenes:v1",map_pin,*lines]).encode())
    src=(ROOT/"scripts/regions/GalarMine2SceneBridge.rb").read_bytes()
    needle=b"  PINS={}.freeze"
    ck(src.count(needle)==1 and "CandidateOnly/GalarMine2SceneBridge.rb" not in files,"isolated unauthorised pin")
    files["CandidateOnly/GalarMine2SceneBridge.rb"]=src.replace(needle,f'  PINS={{"{key}"=>"{pin}"}}.freeze'.encode(),1)
    files["CandidateOnly/GalarMine2Travel.rb"]=load_checked(travel,"GalarMine2Travel.rb",t["script"])
    out.mkdir()
    for k,b in files.items():
        q=out/k;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(b)
    (out/"receipt.json").write_bytes(enc({"candidate_maps":30,"base":sha(wr),"corridor":sha(dr),"mine_revision":key,"mine_map_sha256":map_pin,
      "inactive_old_host_pins":[7002,7004],"active_bindings":False,"launch_permitted":False,"native":False,"installer":False,
      "files":{k:sha(b) for k,b in sorted(files.items())}}))
    print("MAPID_GALAR_G04_MINE2_QUARANTINED_WORLD_OK maps=30 doors=6 actors=6 launch=false native=false")
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
