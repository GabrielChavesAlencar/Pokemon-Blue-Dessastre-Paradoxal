"""Compose authenticated 30+5 source map tree without installing or activating it."""
from hashlib import sha256
import json,os,re,sys
from pathlib import Path
import galar_postwick_pilot as native
import galar_g04_five_map_catalog_bind as binding
from galar_g02_south_delta import load_checked

ROOT=Path(__file__).resolve().parents[2]
KEYS=set(binding.SPEC)
IDX,TILE=binding.INDEX,binding.TILES
def sha(b):return sha256(b).hexdigest()
def enc(d):return(json.dumps(d,sort_keys=True,separators=(",",":"))+"\n").encode()
def ck(v,m):
    if not v:raise ValueError(m)
def read(p):return p.read_bytes()
def source_ids(paths):
    return {int(m[1]) for p in paths if (m:=re.fullmatch(r"Data/Map([0-9]+)\.rxdata",p))}
def row(key,p):
    return ",".join(map(str,[key,p["map"],p["id"],*p["cap"],*p["stand"],p["face"],*p["target"]]))

def stage(world,five,final,north,out):
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and all(
        p.resolve().parent==tmp and not p.is_symlink() for p in (world,five,final,north,out)),"fresh hosted assembly only")
    raw=[read(x/"receipt.json") for x in (world,five,final,north)]
    w,f,j,n=map(json.loads,raw)
    old=len(w["files"])
    ck(w["candidate_maps"]==30 and not (w["active_bindings"] or w["launch_permitted"]) and
       f["stock_rows_retained"] and f["shared_world_30_merge_required"] and f["source_cohort"]==j["cohort"] and
       set(f["maps"])==set(j["final_maps"])=={str(k) for k in KEYS} and
       not (j["armed"] or n["armed"]) and not any(i["native"] for i in (w,f,j,n)),"incompatible source preimages")
    ids=source_ids(w["files"])
    ck(len(ids)==30 and not KEYS&ids,"predecessor already owns a new map")
    old_data={p:load_checked(world,p,h) for p,h in sorted(w["files"].items())}
    ck(not any(Path(x).name.lower() in {"game.exe","game.ini","game.rxproj"} for x in old_data),"predecessor acquired launcher")
    map_infos=native.loads(old_data[IDX])
    ck(ids<=map_infos.keys() and not KEYS&map_infos.keys(),"catalog already reserved by another world")
    con=native.loads(old_data["Data/map_connections.dat"])
    ck(all(not KEYS&{x[0],x[3]} for x in con),"original continuous link collides with new map")
    for mid in ids:
        for actor in native.loads(old_data[f"Data/Map{mid}.rxdata"]).attrs["@events"].values():
            for page in actor.attrs["@pages"]:
                for c in page.attrs["@list"]:
                    z=c.attrs
                    if z["@code"]==201:
                        p=z["@parameters"]
                        ck(p[0]!=0 or p[1] not in KEYS,"original module already transfers to one of the new map IDs")

    slots=native.loads(read(five/TILE))
    candidates={}
    for mid in sorted(KEYS):
        q=f["maps"][str(mid)]
        raw_map=load_checked(final,f"Map{mid}.candidate.rxdata",q["source"])
        ck(q["source"]==j["final_maps"][str(mid)],"exact map source mismatch")
        signed=load_checked(five,f"Data/Map{mid}.rxdata",q["bound"])
        m,ss=map(native.loads,(raw_map,signed))
        tile=slots[q["tileset_slot"]]
        key=tile.attrs["@tileset_name"].decode()
        ck(re.fullmatch(r"QA_Galar[A-Za-z0-9_-]+",key) and
           ss.attrs["@tileset_id"]==q["tileset_slot"]==tile.attrs["@id"] and
           all(ss.attrs[k]==v for k,v in m.attrs.items() if k!="@tileset_id"),"standalone role altered the authored map")
        rel=f"Graphics/Tilesets/{key}.png"
        ck(rel not in old_data,"overlapping atlas path")
        atlas=load_checked(five,rel,q["atlas"])
        tile.attrs["@id"]=1
        candidates[mid]=(raw_map,native.serialize([None,tile]),atlas)
    out.mkdir()
    for name,data in old_data.items():
        p=out/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
    post=binding.bind(old_data[IDX],old_data[TILE],out,candidates)
    pins={k:v["bound"] for k,v in post.items()}
    cohort=sha(b"".join(raw)+enc(pins))
    v=json.loads(read(final/"vault-receipt.json"))
    # Kept as unmounted source postimages. No predecessor activation file is rewritten.
    roads=sha(("galar:g04:hammerlocke-roads:v1\n"+"\n".join(row(k,p)+","+pins[str(p["map"])]
                  for k,p in sorted(j["positions"].items()))).encode())
    nlines=[row(k,p) for k,p in sorted(n["rows"].items())]
    northgate=sha("\n".join(["galar:hammerlocke:north:v1",*nlines,*[f"{k},{pins[k]}" for k in ("7005","7055")]]).encode())
    vl=[]
    for k in ("enter","leave","raihan"):
        x=v[k]
        vl.append(",".join(map(str,[k,7034 if k=="leave" else 7005,x["id"],*x["xy"],*x["stand"],x["face"],*x.get("destination",[])])))
    vault=sha("\n".join(["galar:hammerlocke:vault:v1",pins["7005"],pins["7034"],*vl]).encode())
    held={"GalarHammerlockeRoadGate.rb":roads,"GalarNorthCityGate.rb":northgate,"GalarVaultEntrance.rb":vault}
    for name,pin in held.items():
        old_rb=read(ROOT/"scripts"/"regions"/name)
        path=out/"CandidateOnly"/name
        mark=b"  PINS={}.freeze"
        ck(old_rb.count(mark)==1 and not path.exists(),"gate source acquired live authority or filename was reused")
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(old_rb.replace(mark,f'  PINS={{"{cohort}"=>"{pin}"}}.freeze'.encode(),1))
    # An exact installed Route 6 hash cannot be substituted by the pre-catalog hash.
    land=json.loads(read(final/"land-receipt.json"))
    ck(land["bands"]["1"]["candidate_sha256"]==j["final_maps"]["7016"] and not land["encounters_mounted"],
       "invalid original grass evidence")
    land["bands"]["1"]["pre_catalog_map_sha256"]=land["bands"]["1"]["candidate_sha256"]
    land["bands"]["1"]["candidate_sha256"]=pins["7016"]
    land["bands"]["1"]["catalog_slot_bound"]=post["7016"]["tileset_slot"]
    land["requires_real_host"]=True
    landp=out/"CandidateOnly"/"g04-route6-catalog-land.json"
    ck(not landp.exists(),"grass report already exists")
    landp.write_bytes(enc(land))
    final_files={p.relative_to(out).as_posix():sha(p.read_bytes()) for p in out.rglob("*") if p.is_file()}
    ck(len(source_ids(final_files))==35 and source_ids(final_files)==ids|KEYS and
       all(final_files[k]==w["files"][k] for k in w["files"] if k not in {IDX,TILE}) and
       len(final_files)==old+14,"unrelated older map or asset was changed")
    (out/"receipt.json").write_bytes(enc({"candidate_maps":35,"untouched_prior_maps":30,"catalog_additions":post,
      "previous_receipts":[sha(x) for x in raw],"cohort":cohort,"held_gate_hashes":held,"active_bindings":False,
      "launch_permitted":False,"native":False,"installer":False,"files":final_files}))
    print("MAPID_GALAR_G04_30_PLUS_5_SOURCE_WORLD_OK maps=35 earlier_maps_unchanged=30 held_rekeyed_gates=3 native=false")
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
