"""Pair the four approved Hammerlocke road endpoints with guarded native Actions."""
from hashlib import sha256
import json,os,sys
from pathlib import Path
import galar_g02_south_land_seam_audit as dry
import galar_g02_sonia_native_pages as pages
from galar_g02_six_map_bundle import check_cell

ROOT=Path(__file__).resolve().parents[2]
ROLES={"city_west":(7005,7550,"route6_east"),"route6_east":(7016,7555,"city_west"),
       "city_east":(7005,7552,"route7_west"),"route7_west":(7017,7553,"city_east")}
OPP={4:6,6:4}
def sha(r):return sha256(r).hexdigest()
def enc(x):return(json.dumps(x,sort_keys=True,separators=(",",":"))+"\n").encode()
def ck(v,m):
    if not v:raise ValueError(m)
def stage(exteriors,roads,edge,vault,bands,out):
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and all(
       p.resolve().parent==tmp and not p.is_symlink() for p in (exteriors,roads,edge,vault,bands,out)),
       "fresh hosted scratch only")
    er=edge.read_bytes();e=json.loads(er);vr=(vault/"receipt.json").read_bytes();v=json.loads(vr)
    band=json.loads(bands.read_bytes())
    ck(band["source_vault"]==sha(vr) and not band["missing_required"] and band["assigned_map_ids"]==0 and
      not e["active_doors"] and not e["extra_band_ids_assigned"] and not v["mounted"] and v["road_seats_preserved"] and
      v["source_road_seats"]==sha(er),"unrelated or already active road geometry")
    ck(set(e["endpoints"])==set(ROLES) and not any(band["reviewed"][key] for key in
       ("hammerlocke","06-rota-06-v2","07-rota-07-v2")),"cannot treat multiple bands as one stable MapID")
    bodies={};staged={};pos={}
    for key,(mid,eid,peer) in ROLES.items():
        data=e["endpoints"][key];neighbor=e["endpoints"][peer]
        ck((data["region_role_reservation"],data["band"],data["band_map_id"],data["peer"])==(mid,0,None,peer) and
           neighbor["peer"]==key and mid!=neighbor["region_role_reservation"],"wrong stable road role")
        folder=exteriors if mid==7005 else roads
        stem={7005:"hammerlocke-0",7016:"06-rota-06-v2-band-1",7017:"07-rota-07-v2-band-1"}[mid]
        raw=(folder/(stem+".rxdata")).read_bytes();role=(folder/(stem+"-role.rxdata")).read_bytes()
        ck(sha(raw)==data["map_sha256"] and sha(role)==data["role_sha256"],"compiled door face changed")
        if mid==7005:
            ck(v["candidate_band"]==0 and v["city_before"]==sha(raw),"Vault and road must use the same approved city board")
            raw=(vault/"HammerlockeVaultBand.candidate.rxdata").read_bytes()
            ck(sha(raw)==v["city_after"],"wrong stable city with side actors")
        if mid not in bodies:bodies[mid]=raw;staged[mid]={}
        else:ck(raw==bodies[mid],"mismatched city doors")
        x,y=data["exact_cap"]; cap=(x,y-data["rows"][0]);stand=data["local_stand"]; put=data["facing"]
        check_cell(raw,dry.GO.loads(role)[1],cap,stand,put)
        land=[neighbor["region_role_reservation"],*neighbor["local_stand"],OPP[neighbor["facing"]]]
        py=('defined?(BlueGalarHammerlockeRoadGate) && BlueGalarHammerlockeRoadGate.active && '+
            f'BlueGalarHammerlockeRoadGate.active.authorize!(:{key},self)').encode()
        ev=pages.action(eid,*cap,"GALAR_HAMMERLOCKE_ROADS_"+key.upper(),[
              pages.cmd(111,0,12,py),pages.cmd(201,1,0,*land,0),pages.cmd(0,1),pages.cmd(412,0),pages.cmd(0,0)])
        ck(eid not in dry.GO.loads(raw).attrs["@events"] and eid not in staged[mid],"old NPC event id at road cap")
        staged[mid][eid]=ev
        pos[key]=dict(map=mid,id=eid,cap=cap,stand=stand,face=put,target=land)
    out.mkdir();details={}
    for mid,raw in bodies.items():
        before=dry.GO.loads(raw).attrs
        after=pages.mount_only_pages(raw,staged[mid]);changed=dry.GO.loads(after).attrs
        ck(all(changed["@events"][i]==item for i,item in before["@events"].items()) and
           set(changed["@events"])==set(before["@events"])|set(staged[mid]) and
           all(changed[key]==item for key,item in before.items() if key!="@events"),
           "native road Action changed existing scene or collision")
        details[str(mid)]={"before":sha(raw),"after":sha(after),"old_events":sorted(before["@events"])}
        (out/f"Map{mid}.candidate.rxdata").write_bytes(after)
    lines=[",".join(map(str,[key,p["map"],p["id"],*p["cap"],*p["stand"],p["face"],*p["target"],
            details[str(p["map"])]["after"]])) for key,p in sorted(pos.items())]
    digest=sha(("galar:g04:hammerlocke-roads:v1\n"+"\n".join(lines)).encode())
    cohort=sha(er+vr+enc(details))
    source=(ROOT/"scripts/regions/GalarHammerlockeRoadGate.rb").read_bytes()
    needle=b"  PINS={}.freeze"
    ck(source.count(needle)==1,"active source pin is forbidden in repository")
    raw=source.replace(needle,f'  PINS={{"{cohort}"=>"{digest}"}}.freeze'.encode(),1)
    (out/"GalarHammerlockeRoadGate.rb").write_bytes(raw)
    (out/"receipt.json").write_bytes(enc({"cohort":cohort,"map_hashes":details,"positions":pos,
      "source_sha256":sha(raw),"guarded_doors":4,"route6_existing_cast_mounted":False,"armed":False,"native":False,
      "production_ids_assigned":False,"installer":False}))
    print("MAPID_GALAR_G04_HAMMERLOCKE_ROADS_ACTIONS_STAGED maps=3 reciprocal=2 vault_preserved=true native=false")
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
