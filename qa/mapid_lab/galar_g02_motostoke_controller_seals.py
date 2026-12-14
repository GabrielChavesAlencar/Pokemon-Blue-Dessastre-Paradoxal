"""Generate only signed controller sources for the 18-map Motostoke cohort."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

from galar_g02_ceremony_room_pages import ACTORS as CEREMONY
from galar_budew_native_blueprint import HOTEL
from galar_g02_south_delta import load_checked
import galar_postwick_pilot as marshal
ROOT=Path(__file__).resolve().parents[2]
SRCS={
 "GalarMotostokeCityBridge.rb":"motostoke",
 "GalarMotostokeFirstVisit.rb":"motostoke",
 "GalarMotostokeLift.rb":"lift",
 "GalarMotostokeEntry.rb":"entries",
 "GalarBudewFirstNight.rb":"hotel",
 "GalarMotostokeCeremony.rb":"ceremony"
}
UNPINNED=("GalarMotostokeArenaGate.rb","GalarCeremonyTransitBinding.rb","GalarSouthernCampaignBinding.rb","GalarMotostokeHopOpponent.rb")
def sha(b):return sha256(b).hexdigest()
def enc(x):return(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False)+"\n").encode()
def ck(v,m):
    if not v:raise ValueError(m)
def signed_sig(lines):return sha("\n".join(lines).encode())
def line(v):return ",".join(map(str,v))

def stage(world,south,city,motostoke,out):
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and all(p.resolve().parent==tmp and not p.is_symlink()
       for p in (world,south,city,motostoke,out)) and not out.exists(),"fresh CI scratch output only")
    raw=(world/"receipt.json").read_bytes()
    w=json.loads(raw); revision=sha(raw)
    south_p=(south/"receipt.json").read_bytes()
    a=json.loads(south_p)
    cv=json.loads((city/"receipt.json").read_bytes())
    mot=(motostoke/"receipt.json").read_bytes(); v=json.loads(mot)
    delta=json.loads(load_checked(world,"Runtime/motostoke-world-delta.json",w["files"]["Runtime/motostoke-world-delta.json"]))
    ck((w["candidate_maps"]==18 or w["candidate_maps"]==22 and w.get("rekeyed_first_mine") or
        w["candidate_maps"]==24 and w.get("rekeyed_first_mine") and w.get("rekeyed_hulbury") and
        w.get("typed_route5_installed_in_candidate") and not w.get("expanded_boot_permitted")) and w["rekeyed_motostoke"] and not w["motostoke_source_armed"] and
       delta["motostoke_doors"]==sha(mot) and a["world_sha256"]==revision and
       [a[k] for k in ("native","installer","armed")]==[False,False,False],
       "must use exact re-signed augmented world and original Motostoke casts")
    maps={i:w["files"][f"Data/Map{i}.rxdata"] for i in (7002,7038,7039,7042,7101,7102,7103)}
    bodies={i:marshal.loads(load_checked(world,f"Data/Map{i}.rxdata",p)).attrs["@events"] for i,p in maps.items()}
    def event(id,mapid,xy,expected):
        e=bodies[mapid][id]
        x=e.attrs
        ck((x["@x"],x["@y"])==tuple(xy) and len(x["@pages"])==1 and
           x["@pages"][0].attrs["@trigger"]==0 and x["@name"]==expected.encode(),"actor pin drift")
        page=x["@pages"][0].attrs
        return page["@graphic"].attrs["@character_name"].decode()
    city_rows={}
    for label,q in cv["contacts"].items():
        mid=7002 if q["role"]=="city" else 7101
        sprite=event(q["id"],mid,q["action"],"GALAR_MOTOSTOKE_FIRST_"+label.upper())
        ck(sprite==q["sprite"],"first city contact sprite changed")
        city_rows[label]={"map":mid,"id":q["id"],"sprite":sprite,"face":q["face"],"action":q["action"],"stand":q["stand"],"sha256":maps[mid]}
    entry_rows={k:{**r,"sha256":maps[r["map"]]} for k,r in v["city_entry_seats"].items()}
    for k,r in entry_rows.items():
        event(r["id"],r["map"],r["action"],"GALAR_MOTOSTOKE_ENTRY_"+k.upper())
    def cast(source,mid,prefix):
        out={}
        for k,(i,xy,seat,face,sprite) in source.items():
            name=prefix+k.upper()
            ck(event(i,mid,xy,name)==sprite,"wrong Motostoke battle or ceremony sprite")
            out[k]=dict(id=i,map=mid,xy=xy,stand=seat,face=face,sprite=sprite,sha256=maps[mid],name=name)
        return out
    hotel=cast(HOTEL,7102,"GALAR_BUDEW_")
    ceremony=cast(CEREMONY,7103,"GALAR_CEREMONY_")
    rival=delta["r03_hop"]
    ck(rival["id"]==7344 and rival["map"]==7002 and
       event(rival["id"],7002,rival["xy"],rival["name"])==rival["sprite"],"wrong signed west rival")
    ceremony["r03_hop"]={**rival,"sha256":maps[7002]}
    cs=signed_sig(["galar:motostoke:first-visit:v1",maps[7002],*[
       line([k,r["map"],r["id"],r["sprite"],*r["action"],*r["stand"],r["face"],r["sha256"]])
       for k,r in sorted(city_rows.items())]])
    ds=signed_sig(["galar:motostoke:entries:v1",*[
       line([k,r["map"],r["id"],r["reverse"],*r["action"],*r["stand"],r["face"],*r["target"],r["sha256"]])
       for k,r in sorted(entry_rows.items())]])
    controller_pins={"motostoke":cs,"lift":maps[7002],"entries":ds,"hotel":maps[7102],"ceremony":maps[7103]}
    out.mkdir()
    source_pins={}
    for filename,kind in {**SRCS,**{p:None for p in UNPINNED}}.items():
        source=(ROOT/"scripts/regions"/filename).read_bytes()
        ck(len(source)<100000 and b'require "' not in source,"unexpected embedded dependency")
        if kind:
            anchor=b"  PINS={}.freeze"
            ck(source.count(anchor)==1,"already armed production controller")
            source=source.replace(anchor,f'  PINS={{"{revision}"=>"{controller_pins[kind]}"}}.freeze'.encode(),1)
        (out/filename).write_bytes(source)
        source_pins[filename]=sha(source)
    obj={"schema":"galar-g02-southern-campaign-integrated-source-v1","revision":revision,
         "scope_revisions":{k:revision for k in ("south","motostoke","entries","hotel","ceremony")},
         "maps":maps,"signed_source_pins":source_pins,"south_source_manifest_sha256":sha(south_p),
         "south_actions":a["seats"],"meetup_gift":a["gift_contact"],"city_contacts":city_rows,
         "entries":entry_rows,"budew_cast":hotel,"ceremony_actors":ceremony,
         "r03_post_ceremony_hop_contact_staged":True,"r03_post_ceremony_hop_active":False,"actual_execution":False,"native":False,"installed":False,"installer":False}
    (out/"receipt.json").write_bytes(enc(obj))
    print("MAPID_GALAR_G02_MOTOSTOKE_CONTROLLER_SEALS_OK city_actors=3 doors=4 hotel=6 ceremony=2 post_ceremony_hop=1 native=false armed=false")
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
