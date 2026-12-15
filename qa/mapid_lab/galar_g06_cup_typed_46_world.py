"""Install only authenticated Cup catalog rows in a non-playable 46-map candidate."""
import hashlib,json,os,re,sys
from pathlib import Path
from galar_g02_south_delta import load_checked
import galar_postwick_pilot as native
TYPES="Data/trainer_types.dat"; TRAINERS="Data/trainers.dat"; TARGETS={TYPES,TRAINERS}
def ck(v,m):
    if not v:raise ValueError(m)
def sha(a):return hashlib.sha256(a).hexdigest()
def enc(a):return(json.dumps(a,sort_keys=True,separators=(",",":"))+"\n").encode()
def isolated(*p):
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and all(x.resolve().parent==tmp and not x.is_symlink() for x in p),
       "requires generated hosted scratch")
def authentic(world):
    b=(world/"receipt.json").read_bytes()
    w=json.loads(b)
    ck(w["maps"]==46 and w["unchanged_old_maps"]==45 and w["stadium"]==7036 and w["stadium_actions"]==[7650,7679] and
       w["lobby_and_locker_unassigned"] and not any(w[k] for k in ("native","installer","active_bindings","launch_permitted","actual_transfers")) and
       TARGETS<=w["files"].keys() and w["blocked_viaduct_maps"]==[7048,7049,7050],
       "the exact 46-map Cup arena source is incomplete or mounted")
    return b,w

def pre(world,out):
    isolated(world,out)
    old,w=authentic(world)
    ck(not out.exists(),"compiler inputs already exist")
    out.mkdir();(out/"Data").mkdir()
    proof={}
    for p in sorted(TARGETS):
        h=w["files"][p]
        (out/p).write_bytes(load_checked(world,p,h))
        proof[p]=h
    (out/"receipt.json").write_bytes(enc({"schema":"galar-cup-catalog-input-46-v1","base":sha(old),"files":proof,
      "native":False,"mounted":False,"installer":False}))

def compose(world,freeze,typed,out):
    isolated(world,freeze,typed,out)
    old,w=authentic(world)
    m=(freeze/"receipt.json").read_bytes()
    frm=json.loads(m);p=json.loads((typed/"receipt.json").read_bytes())
    ck(not out.exists() and frm["base"]==sha(old) and p["source"]==sha(m) and
       not any(p[k] for k in ("armed","runtime_weather_executed","runtime_dynamax","native","installer","mounted")) and
       p["raihan_opening"]["species"]=="TORKOAL" and p["raihan_opening"]["ability"]=="DROUGHT" and
       p["raihan_opening"]["format"]=="single","compiled parties not based on the exact held source")
    files={rel:load_checked(world,rel,h) for rel,h in w["files"].items()}
    ck(set(p["files"])=={"trainer_types.dat","trainers.dat"},"trainer stage tried to change unrelated catalogs")
    ck(len([k for k in files if re.fullmatch(r"Data/Map[0-9]+\.rxdata",k)])==46,"changed physical campaign")
    # The compiler used Essentials constructors and compared Marshal bytes for each
    # existing typed trainer. Here require both before/after digests exactly.
    for rel,want in ((TYPES,10),(TRAINERS,14)):
        f=Path(rel).name;x=p["files"][f]
        ck(x["new"]==want and x["before"]==sha(files[rel])==frm["files"][rel] and
           x["after"]!=x["before"],"the authored role is incomplete")
        load_checked(freeze,rel,x["before"])
        files[rel]=load_checked(typed,f,x["after"])
    for mid in (7035,7036):
        rel=f"Data/Map{mid}.rxdata"
        ck(sha(files[rel])==w["files"][rel],"existing Cup actor changed")
        mp=native.loads(files[rel]).attrs
        expected={7653,7682,7683} if mid==7035 else {7650,7679}
        ck(set(mp["@events"])==expected and not mp["@encounter_list"],
           "unverified actors or native encounters on held authored stage")
    ck({name for name,raw in files.items() if sha(raw)!=w["files"][name]}==TARGETS,"changed anything beyond two scoped typed catalogs")
    out.mkdir()
    for p0,v in files.items():
        path=out/p0;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(v)
    proof={"maps":46,"unchanged_maps":46,"cup_story_roles":10,"cup_story_parties":14,"typed_catalogs":p["files"],
      "starter_specific_hop_and_leon":True,"edition_split_bea_allister":True,"raihan_opening":p["raihan_opening"],
      "source_world_sha256":sha(old),"compiler_receipt_sha256":sha((typed/"receipt.json").read_bytes()),
      "wyndon_arena_map":7036,"plant_map":7035,"rose_tower_native_stage_unassigned":True,
      "blocked_viaduct_maps":w["blocked_viaduct_maps"],"native":False,"installer":False,"launch_permitted":False,
      "active_bindings":False,"actual_transfers":0,"runtime_dynamax":False,"files":{k:sha(v) for k,v in sorted(files.items())}}
    (out/"receipt.json").write_bytes(enc(proof))
    print("MAPID_GALAR_G06_CUP_ROSTERS_IN_46_MAP_SOURCE_OK maps_unchanged=46 roles=10 parties=14 active_battles=0 native=false")
if __name__=="__main__":
    verb=sys.argv[1];ck(verb in ("pre","compose"),"unknown step")
    (pre if verb=="pre" else compose)(*map(Path,sys.argv[2:]))
