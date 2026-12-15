"""Stage distinct public, registration, locker and arena contacts, with no live transfer."""
from hashlib import sha256
from pathlib import Path
import io,json,os,sys
from PIL import Image
import galar_postwick_pilot as native
import galar_g02_sonia_native_pages as pages
import galar_g02_wedgehurst_lab_stage as lab
import galar_g06_wyndon_public_venues as public
import galar_g06_wyndon_tower_plant_rooms as rooms
import galar_g06_finale_scene_contacts as finale
from galar_g02_south_delta import load_checked
from galar_g02_six_map_bundle import check_cell
from galar_g06_wyndon_held_portals import inward

SLUG={
    "stadium_lobby":"24-wyndon-estadio-saguao-v1",
    "stadium_locker":"24-wyndon-estadio-vestiario-v1",
    "stadium_arena":"24-wyndon-estadio-arena-v1",
}
# The approved boards show an adapted routing, not an exact retail warp.
# Registration remains a narrative interaction distinct from public entry.
CONTACTS={
    "register":("stadium_lobby",7676,(18,13),(18,14),8,2,(18,15)),
    "locker_to_lobby":("stadium_locker",7677,(13,17),(13,16),2,8,(13,15)),
    "locker_to_arena":("stadium_locker",7678,(13,6),(13,7),8,2,(13,8)),
    "arena_to_locker":("stadium_arena",7679,(9,15),(10,15),4,6,(11,15)),
}
SYMBOLIC={
   "register":("locker_to_lobby","same_owner_cup_admission"),
   "locker_to_lobby":("register","authorized_locker_return"),
   "locker_to_arena":("arena_to_locker","current_champion_cup_round"),
   "arena_to_locker":("locker_to_arena","authorized_arena_return"),
}
RGB={
   "register":((38,49,66),(74,73,95),(85,84,106)),
   "locker_to_lobby":((27,36,46),(166,171,180),(156,161,170)),
   "locker_to_arena":((207,211,215),(162,167,176),(172,177,186)),
   "arena_to_locker":((48,69,88),(96,119,75),(224,216,173)),
}
READBACK={
    "stadium_lobby":[("Registro da Copa / acesso de roteiro ao vestiário",[50,57,"transferência de roteiro sem localização exata conhecida"])],
    "stadium_locker":[("Porta dupla para a arena",[50,35,"visual_only"]),("Acesso lógico do saguão",[51,93,"limiar de entrada adaptado"])],
    "stadium_arena":[("Acesso lógico do vestiário",[10,50,"entrada ilustrativa"])],
}
def sha(v):return sha256(v).hexdigest()
def ck(v,m):
    if not v:raise ValueError(m)

def stage(faces,inside,seed,pin,out):
    root=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and out.resolve().parent==root and seed.resolve().parent==root
       and not out.exists() and not out.is_symlink(),"fresh runner-only source materialization")
    upstream=root/"cup-public-base"
    public.stage(faces,inside,seed,pin,upstream)
    base=root/"wyndon-public-arena-source"
    actors=root/"cup-finale-actors"
    finale.stage(base,actors)
    pub,r,story=[json.loads((p/"receipt.json").read_bytes()) for p in (upstream,base,actors)]
    actor=story["contacts"]["wyndon_cup"]
    ck(not any(p["native"] or p["installer"] for p in (pub,r,story)) and
       pub["stadium_registration_untouched"] and pub["actual_transfers"]==0 and
       not story["armed"] and story["new_transfers"]==0 and actor["event"]==7650 and
       actor["xy"]==[24,14] and actor["stand"]==[24,15] and
       actor["scene_keys"]==["semifinal_marnie","semifinal_hop","finals_bede","finals_nessa",
                             "finals_variant","finals_raihan","broadcast","champion_leon"],
       "must preserve city entrance and authored finale ownership")
    lobby=pub["maps"]["stadium_lobby"]
    ck(lobby["new_local_events"]==[7671] and lobby["map_id"] is None and
       pub["pairs"]["stadium_lobby_to_city"]["cap"]==[18,23],"public exit is separate from registration")
    bodies={
       "stadium_lobby":load_checked(upstream,"stadium_lobby.candidate.rxdata",lobby["output"]),
       "stadium_locker":load_checked(base,SLUG["stadium_locker"]+".rxdata",
                                  r["rooms"][SLUG["stadium_locker"]]["candidate_map_sha256"]),
       "stadium_arena":load_checked(actors,"wyndon_cup.candidate.rxdata",actor["map_after"]),
    }
    roles={};images={};maps={};arrivals={}
    for role,slug in SLUG.items():
        p=(inside/(slug+".png")).read_bytes()
        m=json.loads((inside/(slug+".json")).read_bytes())
        ck(m["map_id"] is None and not m["warps"] and lab.blob(p)==r["rooms"][slug]["approved_png_git_blob"] and
           all(any(g["label"]==label and g["proposed_extent_pct"]==loc for g in m["geometry"])
               for label,loc in READBACK[role]),"signed Cup surface or designation mismatch: "+role)
        roles[role]=native.loads((base/(slug+"-role.rxdata")).read_bytes())[1]
        images[role]=Image.open(io.BytesIO(p)).convert("RGB")
    for key,(role,eid,cap,stand,face,away,step) in CONTACTS.items():
        ck(tuple(images[role].getpixel((x*32+16,y*32+16)) for x,y in (cap,stand,step))==RGB[key],
           "approved floor swatch mismatch: "+key)
        check_cell(bodies[role],roles[role],cap,stand,face)
        ck(inward(bodies[role],roles[role],stand,away)==(away,step),"no reciprocal exact dry landing: "+key)
        arrivals[key]={"role":role,"stand":stand,"direction":away,"next_tile":step}
    out.mkdir()
    for role,body in bodies.items():
        before=native.loads(body).attrs
        previous=before["@events"]
        expected={"stadium_lobby":{7671},"stadium_locker":set(),"stadium_arena":{7650}}[role]
        ck(set(previous)==expected and not before["@encounter_list"],"preceding actors changed: "+role)
        edits={}
        for key,(m,eid,cap,stand,face,away,step) in CONTACTS.items():
            if m!=role:continue
            ck(all((e.attrs["@x"],e.attrs["@y"]) not in (cap,stand,step) for e in previous.values()),
               "a new contact impinges on the city exit or referee")
            cmd=f"BlueGalarCupFacilities.offer(:{key},self) if defined?(BlueGalarCupFacilities)".encode("ascii")
            edits[eid]=pages.action(eid,*cap,"GALAR_HELD_CUP_"+key.upper(),[pages.cmd(355,0,cmd),pages.cmd(0,0)])
        raw=pages.mount_only_pages(body,edits)
        got=native.loads(raw).attrs
        ck(got["@events"]=={**previous,**edits} and all(v==got[k] for k,v in before.items() if k!="@events"),
           "new pages changed approved passage geometry or an existing actor")
        for id in edits:
            page=got["@events"][id].attrs["@pages"][0].attrs
            ck(page["@trigger"]==0 and [c.attrs["@code"] for c in page["@list"]]==[355,0],
               "detached Action unexpectedly gets an automatic start or transfer")
        (out/(role+".candidate.rxdata")).write_bytes(raw)
        maps[role]={"input":sha(body),"output":sha(raw),"preserved_events":sorted(expected),
                    "new_events":sorted(edits),"live_map_id":None}
    (out/"receipt.json").write_text(json.dumps({
        "rooms":maps,"contacts":CONTACTS,"staged_role_links":SYMBOLIC,"landings":arrivals,
        "actual_transfers":0,"retail_warp_claim":False,"city_door_preserved":True,
        "progress_unmodified":True,"native":False,"installer":False,
    },sort_keys=True)+"\n",encoding="utf-8")
    print("MAPID_GALAR_G06_CUP_REGISTRATION_LOCKER_ARENA_HELD_SOURCE_OK rooms=3 contacts=4 preserved_actions=2 symbolic_links=4 active_transfers=0 native=false")
if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
