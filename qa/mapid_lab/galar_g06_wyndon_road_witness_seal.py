"""Emit held Wyndon witness proof from the exact produced 44-map source world."""
import hashlib,json,os,sys
from pathlib import Path
import galar_postwick_pilot as native
from galar_g02_south_delta import load_checked
from galar_g06_44_map_wyndon_world import CONTACTS

TOP=Path(__file__).resolve().parents[2]
def sha(data):return hashlib.sha256(data).hexdigest()
def ck(v,message):
    if not v:raise ValueError(message)
def encode(d):return (json.dumps(d,sort_keys=True,separators=(",",":"))+"\n").encode()

def seal(previous,current,out):
    root=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and
       all(x.resolve().parent==root and not x.is_symlink() for x in (previous,current,out)),
       "fresh hosted source only")
    p=(previous/"receipt.json").read_bytes();c=(current/"receipt.json").read_bytes()
    before,now=map(json.loads,(p,c))
    ck(before["maps"]==43 and now["maps"]==44 and now["prior_43"]==sha(p) and
       not any(now[k] for k in ("active_bindings","launch_permitted","native","installer","active_transfers","direct_wyndon_train")) and
       now["upper_role_unnumbered"] and now["old_white_hill_guard_needs_7020_rekey"] and
       now["next_train_unlock_needs_real_arrival"],"wrong detached Wyndon world and discovery policy")
    old_station="Data/Map7033.rxdata"
    s1=load_checked(previous,old_station,before["files"][old_station])
    s2=load_checked(current,old_station,now["files"][old_station])
    ck(s1==s2,"original White Hill station has changed")
    old_road="Data/Map7020.rxdata"
    road_pre=native.loads(load_checked(previous,old_road,before["files"][old_road])).attrs
    pins={}; ev={}
    for key,(mid,n,cap,stand,face,arrival) in CONTACTS.items():
        rel=f"Data/Map{mid}.rxdata"; pin=now["files"][rel]
        scene=native.loads(load_checked(current,rel,pin)).attrs
        event=scene["@events"][n].attrs
        commands=event["@pages"][0].attrs["@list"]
        assertion=now["held_contacts"][key]
        ck(assertion==[mid,n,list(cap),list(stand),face,list(arrival)] and
           now["map_evidence"][str(mid)]["after"]==pin and
           (event["@x"],event["@y"])==cap and
           event["@name"]==("GALAR_WYNDON_ROAD_"+key.upper()).encode() and
           [v.attrs["@code"] for v in commands]==[355,0] and
           commands[0].attrs["@parameters"]==[
               f"BlueGalarWyndonRoadWitness.offer(:{key},self) if defined?(BlueGalarWyndonRoadWitness)".encode()],
           "exact authenticated native-format Action changed or gained a transfer")
        if mid==7020:
            stand_events=scene["@events"].copy();stand_events.pop(n)
            ck(stand_events==road_pre["@events"] and all(v==scene[k] for k,v in road_pre.items() if k!="@events"),
               "road boundary changed White Hill return or signed terrain")
        pins[mid]=pin;ev[key]={"origin":mid,"id":n,"arrival_intent":arrival}
    cohort=sha(c+encode(pins))
    ruby=(TOP/"scripts/regions/GalarWyndonRoadWitness.rb").read_bytes()
    marker=b"  PINS={}.freeze"
    ck(ruby.count(marker)==1,"shared witness already gained live pins")
    # The generated file stays scratch-only, never on the checked-in game load path.
    values=",".join(f'{key}=>"{value}".freeze' for key,value in sorted(pins.items()))
    sealed=ruby.replace(marker,f'  PINS={{"{cohort}"=>{{{values}}}.freeze}}.freeze'.encode(),1)
    out.mkdir();(out/"GalarWyndonRoadWitness.held.rb").write_bytes(sealed)
    (out/"receipt.json").write_bytes(encode({"cohort":cohort,"witness":sha(sealed),"maps":pins,"intents":ev,
       "white_hill_station_sha256":sha(s1),"white_hill_original_action_kept":7371,
       "required_host_witness":["same_owner_and_starter","first_white_hill_arrival","physical_action","actual_wyndon_walk"],
       "no_save_access":True,"train_unlock_changes":0,"active_transfers":0,"native":False,"installer":False}))
    print("MAPID_GALAR_G06_WYNDON_ROAD_44_SOURCE_SEAL_OK maps=2 held_intents=2 train_unlocks=0 native=false")
if __name__=="__main__":seal(*map(Path,sys.argv[1:]))
