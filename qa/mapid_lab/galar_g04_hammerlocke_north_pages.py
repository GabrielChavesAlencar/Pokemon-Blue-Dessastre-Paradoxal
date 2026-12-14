"""Add two authored south/north door Actions without replacing any city content."""
import json,os,sys
from pathlib import Path
from hashlib import sha256
import galar_postwick_pilot as native
import galar_g02_sonia_native_pages as pages
from galar_g02_south_delta import load_checked
from galar_g02_six_map_bundle import check_cell
ROOT=Path(__file__).resolve().parents[2]
def sha(b):return sha256(b).hexdigest()
def js(d):return(json.dumps(d,sort_keys=True,separators=(",",":"))+"\n").encode()
def ck(v,m):
    if not v:raise ValueError(m)
def stage(hills,city,joined,out):
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and all(
       p.resolve().parent==tmp and not p.is_symlink() for p in (hills,city,joined,out)),"fresh isolated rooms only")
    hr=(hills/"receipt.json").read_bytes();cr=(city/"receipt.json").read_bytes();jr=(joined/"receipt.json").read_bytes()
    h,c,j=map(json.loads,(hr,cr,jr))
    ck(h["map"]==7055 and h["north"]==[[28,2],[28,3],8] and h["southwest_sealed"] and
       h["active_transfers"]==0 and not h["encounters"] and all(not r["native"] for r in (h,c,j)) and
       not j["armed"] and not j["production_ids_assigned"],"wrong quarantined stage")
    title=c["boards"]["16-hammerlocke-v1"]
    bands=title["bands"]
    ck(title["stand_candidates"]["south"]==[47,39] and len(bands)==1 and bands[0]["rows"][0]==0,
       "the approved city south door is not on its sole signed role")
    bodies={7055:load_checked(hills,"Map7055.rxdata",h["map_sha256"]),
       7005:load_checked(joined,"Map7005.candidate.rxdata",j["map_hashes"]["7005"]["after"])}
    role7055=native.loads(load_checked(hills,"role.rxdata",h["role_sha256"]))[1]
    city_role=(city/"hammerlocke-0-role.rxdata").read_bytes()
    role7005=native.loads(city_role)[1]
    ck((city/"hammerlocke-0.rxdata").is_file() and sha((city/"hammerlocke-0.rxdata").read_bytes())==bands[0]["sha256"],
       "changed city collision source")
    roles={7055:role7055,7005:role7005}
    rows={"north_city_gate":{"map":7055,"id":7557,"cap":[28,2],"stand":[28,3],"face":8,"target":[7005,47,39,8]},
          "city_to_hills":{"map":7005,"id":7558,"cap":[47,40],"stand":[47,39],"face":2,"target":[7055,28,3,2]}}
    out.mkdir();hashes={}
    for k,row in rows.items():
        mid=row["map"];eid=row["id"];cap=tuple(row["cap"]);stand=tuple(row["stand"]);face=row["face"]
        raw=bodies[mid]
        check_cell(raw,roles[mid],cap,stand,face)
        before=native.loads(raw).attrs
        ck(eid not in before["@events"] and all((e.attrs["@x"],e.attrs["@y"]) not in (cap,stand) for e in before["@events"].values()),
           "approved threshold is already occupied")
        if mid==7005:
            ck({7550,7552}<=set(before["@events"]) and len(before["@events"])>2,"left/right and vault doors must be preserved")
        code=f"defined?(BlueGalarNorthCityGate) && BlueGalarNorthCityGate.authorize!(:{k},self)".encode()
        event=pages.action(eid,*cap,"GALAR_HAMMERLOCKE_NORTH_"+k.upper(),[
          pages.cmd(111,0,12,code),pages.cmd(201,1,0,*row["target"],0),pages.cmd(0,1),pages.cmd(412,0),pages.cmd(0,0)])
        out_raw=pages.mount_only_pages(raw,{eid:event})
        after=native.loads(out_raw).attrs
        bk=after["@events"].copy()
        ck(bk.pop(eid)==event and bk==before["@events"] and all(after[q]==v for q,v in before.items() if q!="@events"),
           "changed prior town or hills content")
        hashes[mid]=sha(out_raw)
        (out/f"Map{mid}.candidate.rxdata").write_bytes(out_raw)
    signature=sha(("\n".join(["galar:hammerlocke:north:v1",*[
         ",".join(map(str,[k,r["map"],r["id"],*r["cap"],*r["stand"],r["face"],*r["target"]])) for k,r in sorted(rows.items())],
         *[f"{mid},{pin}" for mid,pin in sorted(hashes.items())]])).encode())
    cohort=sha(hr+cr+jr+js(hashes))
    src=(ROOT/"scripts/regions/GalarNorthCityGate.rb").read_bytes()
    needle=b"  PINS={}.freeze"
    ck(src.count(needle)==1,"no live city pins in shared source")
    signed=src.replace(needle,f'  PINS={{"{cohort}"=>"{signature}"}}.freeze'.encode(),1)
    (out/"GalarNorthCityGate.rb").write_bytes(signed)
    (out/"receipt.json").write_bytes(js({"cohort":cohort,"maps":hashes,"rows":rows,"script":sha(signed),
        "prior_vault_and_roads_retained":True,"city_receipt_rekey_required":True,"armed":False,"native":False}))
    print("MAPID_GALAR_G04_HAMMERLOCKE_NORTH_PORTAL_PAGES_OK paired=2 vault_roads_preserved=true native=false")
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
