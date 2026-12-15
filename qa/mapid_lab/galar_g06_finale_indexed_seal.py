"""Seal only the already indexed Wyndon Cup and Plant scene contacts."""
from hashlib import sha256
from pathlib import Path
import json,os,re,sys
from galar_g02_south_delta import load_checked
import galar_postwick_pilot as native
import galar_g06_finale_scene_contacts as original

MID={"wyndon_cup":7036,"plant_rose":7035}
TOP=Path(__file__).resolve().parents[2]
def sha(x):return sha256(x).hexdigest()
def ck(v,m):
    if not v:raise ValueError(m)
def enc(x):return(json.dumps(x,sort_keys=True,separators=(",",":"))+"\n").encode()
def stage(world,out):
    root=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and
       all(x.resolve().parent==root and not x.is_symlink() for x in (world,out)),"temporary authenticated source only")
    b=(world/"receipt.json").read_bytes();w=json.loads(b)
    ck(w["maps"]==w["unchanged_maps"]==46 and (w["cup_story_roles"],w["cup_story_parties"])==(10,14) and
       w["wyndon_arena_map"]==7036 and w["plant_map"]==7035 and w["rose_tower_native_stage_unassigned"] and
       not any(w[k] for k in ("native","active_bindings","runtime_dynamax","actual_transfers","launch_permitted")),
       "source was not the typed detached 46-map candidate")
    refs={}
    for rel in ("Data/trainer_types.dat","Data/trainers.dat"):
        d=w["files"][rel];load_checked(world,rel,d);refs[rel]=d
    catalog=sha(enc(refs));pins={}
    for key,mid in MID.items():
        _,eid,xy,stand,face,sprite,sequence=original.CONTACTS[key]
        p=f"Data/Map{mid}.rxdata";d=w["files"][p];b0=load_checked(world,p,d)
        scene=native.loads(b0).attrs
        e=scene["@events"][eid].attrs
        page=e["@pages"][0].attrs
        cmd=page["@list"]
        wanted=("BlueGalarFinaleContacts.offer(:"+key+",self) if defined?(BlueGalarFinaleContacts)").encode()
        ck(e["@name"]==("GALAR_G06_FINALE_"+key.upper()).encode() and (e["@x"],e["@y"])==xy and
           page["@trigger"]==0 and page["@graphic"].attrs["@character_name"]==sprite.encode() and
           [x.attrs["@code"] for x in cmd]==[355,0] and cmd[0].attrs["@parameters"]==[wanted],
           "indexed role lost the original physical actor or gained a warp")
        pins[key]={"face":face,"id":eid,"map":mid,"sha256":d,"sprite":sprite,"stand":stand,"xy":xy}
    entries=[",".join(map(str,[k,v["map"],v["id"],v["sprite"],*v["xy"],*v["stand"],v["face"],v["sha256"]]))
             for k,v in sorted(pins.items())]
    signing=sha("\n".join(["galar:g06:finale-indexed:v1",catalog,*entries]).encode())
    cohort=sha(b+enc(pins))
    code=(TOP/"scripts/regions/GalarFinaleContacts.rb").read_bytes()
    marker=b"  INDEXED_PINS={}.freeze"
    ck(code.count(marker)==1,"checked source may not carry active pins")
    formed=code.replace(marker,f'  INDEXED_PINS={{"{cohort}"=>"{signing}"}}.freeze'.encode(),1)
    out.mkdir();(out/"GalarFinaleContacts.indexed.rb").write_bytes(formed)
    (out/"receipt.json").write_bytes(enc({"cohort":cohort,"scope":pins,"catalog_sha":catalog,"receipt_sha256":signing,
       "candidate_module_sha256":sha(formed),"unassigned_roles":["rose_lift","oleana"],
       "gameplay":False,"active_battles":0,"native":False,"installer":False}))
    print("MAPID_GALAR_G06_FINALE_INDEXED_PAIR_SOURCE_OK roles=2 maps=7035,7036 tower_roles_withheld=2 native=false")
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
