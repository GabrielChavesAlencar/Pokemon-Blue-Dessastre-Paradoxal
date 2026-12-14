"""Sign only the hosted Mine 2 candidate and its exact gated Action bodies."""
import json,os,sys
from hashlib import sha256
from pathlib import Path
from galar_g02_south_delta import load_checked
from galar_g04_mine2_outskirts_30_delta import PAIR,OPP
import galar_postwick_pilot as native
ROOT=Path(__file__).resolve().parents[2]
def sha(b):return sha256(b).hexdigest()
def enc(o):return(json.dumps(o,sort_keys=True,separators=(",",":"))+"\n").encode()
def ck(v,m):
    if not v:raise ValueError(m)
def stage(d,out):
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and all(
        p.resolve().parent==tmp and not p.is_symlink() for p in (d,out)),"isolated hosted world only")
    raw=(d/"receipt.json").read_bytes()
    data=json.loads(raw); rows=data["guarded_ports"]
    ck(data["map_count"]==30 and data["new_ids"]==[7027,7028] and data["prior_cities_untouched_except_doors"] and
       not any(data[k] for k in ("native","armed","installer","encounters_armed")) and set(rows)==set(PAIR),"wrong corridor")
    pins={}
    for key,(_,mid,eid,cap,stand,face,reverse) in PAIR.items():
        _,dest,_,_,deststand,destface,_=PAIR[reverse]
        target=[dest,*deststand,OPP[destface]]
        name="GALAR_MINE2_ROUTE_"+key.upper()
        ck(rows[key]=={"map":mid,"id":eid,"cap":list(cap),"stand":list(stand),"face":face,
           "target":target,"event_name":name},"contact geometry changed")
        path=f"Data/Map{mid}.rxdata"
        b=load_checked(d/"delta",path,data["delta"][path]["after"])
        pins[mid]=sha(b)
        e=native.loads(b).attrs["@events"][eid].attrs
        pg=e["@pages"][0].attrs
        seq=pg["@list"]
        cond=f"defined?(BlueGalarMine2Travel) && BlueGalarMine2Travel.authorize!(:{key},self)"
        ck([e["@x"],e["@y"]]==list(cap) and e["@name"]==name.encode() and len(e["@pages"])==1 and
           pg["@trigger"]==0 and [i.attrs["@code"] for i in seq]==[111,201,0,412,0] and
           seq[0].attrs["@parameters"]==[12,cond.encode()] and
           seq[1].attrs["@parameters"]==[0,*target,0] and seq[1].attrs["@indent"]==1,"unsigned page or transfer")
    cohort=sha(raw+enc(pins))
    source=(ROOT/"scripts/regions/GalarMine2Travel.rb").read_bytes()
    for key,val in (("PINS",f'"{sha(raw)}"=>"{cohort}"'),
                    ("MAP_PINS",",".join(f'{k}=>"{v}".freeze' for k,v in sorted(pins.items())))):
        needle=f"  {key}={{}}.freeze".encode()
        ck(source.count(needle)==1,"repository must not publish an armed bridge")
        source=source.replace(needle,f"  {key}={{{val}}}.freeze".encode(),1)
    out.mkdir()
    (out/"GalarMine2Travel.rb").write_bytes(source)
    (out/"receipt.json").write_bytes(enc({"revision":sha(raw),"cohort":cohort,"script":sha(source),
       "map_pins":pins,"records":rows,"native":False,"armed":False}))
    print("MAPID_GALAR_G04_MINE2_TRAVEL_SEALS_OK maps=4 gated_actions=6 native=false")
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
