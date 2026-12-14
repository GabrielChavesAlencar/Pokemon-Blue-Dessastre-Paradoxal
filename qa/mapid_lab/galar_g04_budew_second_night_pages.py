"""Only replace two physical actions on signed Budew; keep first-night branches sealed."""
from pathlib import Path
from hashlib import sha256
import json,os,sys
import galar_postwick_pilot as native
import galar_g02_sonia_native_pages as pages
from galar_g02_south_delta import load_checked
from galar_budew_native_blueprint import HOTEL
ROOT=Path(__file__).resolve().parents[2]
MID=7102
REL=f"Data/Map{MID}.rxdata"
def sha(b):return sha256(b).hexdigest()
def enc(o):return(json.dumps(o,sort_keys=True,separators=(",",":"))+"\n").encode()
def ck(v,m):
    if not v:raise ValueError(m)
def stage(world,host,out):
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and all(p.resolve().parent==tmp and not p.is_symlink()
        for p in (world,host,out)),"source candidate only")
    wr=(world/"receipt.json").read_bytes();hr=(host/"receipt.json").read_bytes()
    w,h=json.loads(wr),json.loads(hr)
    ck(w["candidate_maps"]==30 and h["world"]==sha(wr) and all(not m["native"] and not m["launch_permitted"]
         and not m["installer"] for m in (w,h)),"Budew needs the exact non-bootable host cohort")
    before=load_checked(world,REL,w["files"][REL])
    locked=load_checked(host,"host-packet.json",h["payload"])
    ck(json.loads(locked)["maps"][str(MID)]==sha(before),"first-night packet changed")
    raw=native.loads(before)
    original=native.loads(before).attrs
    seats={}
    for key in ("marnie","desk"):
        eid,cap,stand,face,name=HOTEL[key]
        events=raw.attrs["@events"]
        e=events[eid].attrs
        pg=e["@pages"][0].attrs
        seq=pg["@list"]
        old=f"BlueGalarBudewFirstNight.active&.interact(:{key},self)"
        cc=lambda s: s.decode() if isinstance(s,bytes) else str(s)
        ck(len(e["@pages"])==1 and [e["@x"],e["@y"]]==list(cap) and pg["@trigger"]==0 and
           cc(e["@name"])=="GALAR_BUDEW_"+key.upper() and cc(pg["@graphic"].attrs["@character_name"])==name and
           [q.attrs["@code"] for q in seq]==[355,0] and len(seq[0].attrs["@parameters"])==1 and
           cc(seq[0].attrs["@parameters"][0])==old,"existing first visit Action changed")
        dispatch=f"defined?(BlueGalarBudewSecondNight) ? BlueGalarBudewSecondNight.interact(:{key},self) : ({old})"
        seq[0].attrs["@parameters"]=[dispatch.encode()]
        seats[key]={"event":eid,"cap":cap,"stand":stand,"facing":face}
    candidate=native.serialize(raw,extra_classes=pages.RULES)
    b=native.loads(candidate).attrs
    ck(all(v==b[k] for k,v in original.items() if k!="@events") and
       set(b["@events"])==set(original["@events"]) and not b["@encounter_list"],"changed hotel floor or events")
    orig_events=original["@events"]
    for eid,v in b["@events"].items():
        if eid not in {r["event"] for r in seats.values()}:
            ck(v==orig_events[eid],"damaged unrelated first visit actor or exit")
    key=sha(wr+hr+enc(seats));pin=sha(candidate)
    script=(ROOT/"scripts/regions/GalarBudewSecondNight.rb").read_bytes()
    needle=b"  PINS={}.freeze";ck(script.count(needle)==1,"ambient room activation forbidden")
    signed=script.replace(needle,f'  PINS={{"{key}"=>"{pin}"}}.freeze'.encode(),1)
    out.mkdir()
    (out/"Map7102.rxdata").write_bytes(candidate)
    (out/"GalarBudewSecondNight.rb").write_bytes(signed)
    (out/"receipt.json").write_bytes(enc({"source_host":sha(hr),"before":sha(before),"map":MID,
        "revision":key,"candidate":pin,"script":sha(signed),"seats":seats,
        "old_host_rekey_required":True,"mounted":False,"native":False,"installer":False}))
    print("MAPID_GALAR_G04_BUDEW_SECOND_NIGHT_PAGES_OK map=7102 actions=2 first_visit_fallback=true native=false")
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
