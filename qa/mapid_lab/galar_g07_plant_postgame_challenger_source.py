"""Add the distinct postgame Plant challenger to the same approved Rose platform."""
from hashlib import sha256
from pathlib import Path
import io,json,os,sys
from PIL import Image
import galar_g02_wedgehurst_lab_stage as lab
import galar_g02_sonia_native_pages as pages
import galar_g05_axewell_riverbank_pair as tiles
import galar_g06_energy_plant_approach_source as plant
import galar_g06_wyndon_tower_plant_rooms as rooms
from galar_g02_south_delta import load_checked

ID=7683
AT=(20,10)
STAND=(20,11)
FACE=8
NAME="GALAR_G07_PLANT_CHALLENGER"
SOURCE_MAP_ROLE="energy_plant_rose"
def ck(v,m):
    if not v:raise ValueError(m)
def sha(v):return sha256(v).hexdigest()
def stage(art,seed,out):
    root=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and out.resolve().parent==root and seed.resolve().parent==root
       and not out.exists() and not out.is_symlink(),"source scratch only")
    prior=root/"postgame-plant-held-preimage"
    plant.stage(art,seed,prior)
    r=json.loads((prior/"receipt.json").read_bytes())
    ck(not r["native"] and not r["installer"] and not r["actual_transfers"] and
       not r["summit_transfer_armed"] and r["rose_actor_preserved"]==7653,"previous story or transfer changed")
    body=load_checked(prior,"platform.candidate.rxdata",r["roles"]["platform"]["after"])
    p=plant.PLATFORM
    role=lab.gon.loads((root/"energy-plant-prior-rooms"/(p+"-role.rxdata")).read_bytes())[1]
    pin=rooms.PINS[p][2]
    pic=(art/(p+".png")).read_bytes()
    ck(lab.blob(pic)==pin,"source platform art changed")
    im=Image.open(io.BytesIO(pic)).convert("RGB")
    ck(all(im.getpixel((x*32+16,y*32+16))==(169,77,97) for x,y in (AT,STAND)),"challenger impinges on dark machinery")
    f,s=tiles.plane(body,role,AT),tiles.plane(body,role,STAND)
    ck(f and s and all(not p[0]&1 and p[2]!=10 for p in f) and all(not p[0]&8 and p[2]!=10 for p in s),
       "not a reciprocal dry facing")
    before=lab.gon.loads(body).attrs
    old=before["@events"]
    floor,_=rooms.authored(rooms.PINS[p][0])
    start=(18,22);rose=(18,10)
    reach_orig=lab.distances(start,floor-{(18,9)})
    reach=lab.distances(start,floor-{(18,9),AT})
    ck(set(old)=={7653,7682} and not before["@encounter_list"] and r["roles"]["platform"]["map_id"] is None and
       (reach_orig.keys()-reach.keys())=={AT} and rose in reach and STAND in reach and
       reach[rose]==reach_orig[rose],"challenger blocks Rose or the signed return lane")
    script=b"BlueGalarPlantPostgame.offer(self) if defined?(BlueGalarPlantPostgame)"
    e=pages.action(ID,*AT,NAME,[pages.cmd(355,0,script),pages.cmd(0,0)])
    raw=pages.mount_only_pages(body,{ID:e})
    after=lab.gon.loads(raw).attrs
    ck(after["@events"]=={**old,ID:e} and all(v==after[k] for k,v in before.items() if k!="@events"),
       "candidate changed pre-champion Rose or return Action")
    out.mkdir()
    (out/"plant-postgame.candidate.rxdata").write_bytes(raw)
    (out/"receipt.json").write_text(json.dumps({"native":False,"installer":False,"map_id":None,
        "role":SOURCE_MAP_ROLE,"art":pin,"before":sha(body),"output":sha(raw),"event":ID,"event_name":NAME,
        "at":AT,"stand":STAND,"face":FACE,"events_preserved":sorted(old),"authorized_live_transfers":0,
        "actor_policy":{"sword":"shielbert_plant","shield":"sordward_plant"}},sort_keys=True)+"\n")
    print("MAPID_GALAR_G07_PLANT_POSTGAME_CHALLENGER_SOURCE_OK rooms=1 postgame_actions=1 previous_actions=2 native=false")
if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
