"""Stage two public Wyndon venue pairs, separating stadium registration."""
from hashlib import sha256
from pathlib import Path
import json,os,sys
import galar_postwick_pilot as native
import galar_g02_sonia_native_pages as pages
import galar_g06_wyndon_held_portals as previous
import galar_g06_wyndon_facilities_source as facilities
import galar_g06_wyndon_tower_plant_rooms as venues
from galar_g02_south_delta import load_checked
from galar_g02_six_map_bundle import check_cell

STADIUM="24-wyndon-estadio-saguao-v1"
ROWS={
 "city_to_hotel":("wyndon_upper",7668,(17,26),(17,27),8,"hotel_to_city",2),
 "hotel_to_city":("wyndon_hotel",7669,(17,22),(17,21),2,"city_to_hotel",8),
 "city_to_stadium_lobby":("wyndon_upper",7670,(52,13),(52,14),8,"stadium_lobby_to_city",2),
 "stadium_lobby_to_city":("stadium_lobby",7671,(18,23),(18,22),2,"city_to_stadium_lobby",8)
}
def sha(v):return sha256(v).hexdigest()
def enc(v):return (json.dumps(v,sort_keys=True,separators=(",",":"))+"\n").encode()
def ck(v,m):
    if not v:raise ValueError(m)
def stage(faces,inside,seed,pin,out):
    t=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and out.resolve().parent==t and
       seed.resolve().parent==t and not out.is_symlink(),"fresh runner-only stage")
    old=t/"wyndon-public-held-prior"
    interior=t/"wyndon-public-facilities"
    stadium=t/"wyndon-public-arena-source"
    previous.stage(faces,inside,seed,pin,old)
    facilities.stage(inside,seed,interior)
    venues.stage(inside,seed,stadium)
    old_r,i_r,s_r=[json.loads((x/"receipt.json").read_bytes()) for x in (old,interior,stadium)]
    oldmap=old_r["maps"]["wyndon_upper"]
    room=i_r["rooms"]["wyndon_hotel"]
    lobby=s_r["rooms"][STADIUM]
    ck(old_r["actual_transfers"]==0 and oldmap["candidate_events"]==[7661,7663] and oldmap["live_map_id"] is None and
       room["caps"]["street"]==[[17,22],[17,21],2] and lobby["stands"][0]==[[18,22],0] and
       not any(r["native"] or r["installer"] for r in (old_r,i_r,s_r)) and not lobby["events"] and not lobby["portals"],
       "expected only the prior unmounted public rooms")
    staged={
      "wyndon_upper":load_checked(old,"wyndon_upper.candidate.rxdata",oldmap["after"]),
      "wyndon_hotel":load_checked(interior,"wyndon_hotel.rxdata",room["files"]["wyndon_hotel.rxdata"]),
      "stadium_lobby":load_checked(stadium,STADIUM+".rxdata",lobby["candidate_map_sha256"])
    }
    roles={
      "wyndon_upper":native.loads((t/"wyndon-held-portal-preimage/street/wyndon_upper-role.rxdata").read_bytes())[1],
      "wyndon_hotel":native.loads(load_checked(interior,"wyndon_hotel-role.rxdata",room["files"]["wyndon_hotel-role.rxdata"]))[1],
      "stadium_lobby":native.loads((stadium/(STADIUM+"-role.rxdata")).read_bytes())[1]
    }
    meta=json.loads((inside/(STADIUM+".json")).read_bytes())
    ck(any(x["label"]=="Entrada pela cidade" and x["proposed_extent_pct"]==[50,96,"visual_only"] for x in meta["geometry"]) and
       any("sem localização exata" in x["proposed_extent_pct"][-1] for x in meta["geometry"]
             if x["label"]=="Registro da Copa / acesso de roteiro ao vestiário"),
       "stadium registration must remain distinct from public travel")
    r={};out.mkdir()
    for key,(m,eid,cap,stance,face,rev,want) in ROWS.items():
        target=ROWS[rev]
        ck(target[5]==key and target[0]!=m,"did not preserve reciprocal pair")
        check_cell(staged[m],roles[m],cap,stance,face)
        actual,step=previous.inward(staged[target[0]],roles[target[0]],target[3],want)
        r[key]={"source_role":m,"event":eid,"cap":cap,"stand":stance,"face":face,
            "into_role":target[0],"into_stand":target[3],"into_direction":actual,"verified_step":step}
    maps={}
    for m,body in staged.items():
        original=native.loads(body).attrs
        old_events=dict(original["@events"]);changes={}
        ck(set(old_events)==({7661,7663} if m=="wyndon_upper" else set()) and not original["@encounter_list"],
           "one of the existing public lane Actions changed")
        scopes=[(k,v) for k,v in r.items() if v["source_role"]==m]
        new_caps={c["cap"] for _,c in scopes}
        ck(all((e.attrs["@x"],e.attrs["@y"]) not in new_caps for e in old_events.values()) and
           all(x["verified_step"] not in new_caps for x in r.values() if x["into_role"]==m),
           "venue contact overlaps an existing or new arrival")
        for k,c in scopes:
            cmd=f"BlueGalarPublicWyndon.offer(:{k},self) if defined?(BlueGalarPublicWyndon)".encode("ascii")
            eid=c["event"]
            changes[eid]=pages.action(eid,*c["cap"],"GALAR_PUBLIC_WYNDON_"+k.upper(),[
                pages.cmd(355,0,cmd),pages.cmd(0,0)])
        raw=pages.mount_only_pages(body,changes)
        got=native.loads(raw).attrs
        ck(got["@events"]=={**old_events,**changes} and all(v==got[f] for f,v in original.items() if f!="@events"),
           "public role lost original passage masks or earlier events")
        (out/(m+".candidate.rxdata")).write_bytes(raw)
        maps[m]={"source":sha(body),"output":sha(raw),"old_local_events":sorted(old_events),
                 "new_local_events":sorted(changes),"map_id":None}
    proof={"maps":maps,"pairs":r,"role_pairs":2,"actual_transfers":0,"stadium_registration_untouched":True,
        "private_hotel_unchanged":True,"train_and_rose_unaffected":True,"native":False,"installer":False}
    (out/"receipt.json").write_bytes(enc(proof))
    print("MAPID_GALAR_G06_WYNDON_PUBLIC_VENUES_HELD_SOURCE_OK groups=2 local_actions=4 previous_actions=2 active_transfers=0 native=false")
if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
