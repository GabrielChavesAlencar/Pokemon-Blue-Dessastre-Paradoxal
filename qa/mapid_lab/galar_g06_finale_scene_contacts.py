"""Stage four exact late Galar scene contacts without opening an exit or a battle."""
from collections import deque
from hashlib import sha256
import json,os,sys
from pathlib import Path
import galar_g06_wyndon_tower_plant_rooms as rooms
import galar_g02_south_land_seam_audit as dry
import galar_g02_sonia_native_pages as pages

CONTACTS={
 "wyndon_cup":("24-wyndon-estadio-arena-v1",7650,(24,14),(24,15),8,"BlueGalarWyndonRefereeQA",
   ["semifinal_marnie","semifinal_hop","finals_bede","finals_nessa","finals_variant","finals_raihan","broadcast","champion_leon"]),
 "rose_lift":("27-rose-tower-elevador-v1",7651,(15,8),(15,9),8,"BlueGalarRoseLiftHostQA",["tower_elevator"]),
 "oleana":("27-rose-tower-oleana-v1",7652,(17,9),(17,10),8,"BlueGalarOleanaQA",["oleana","leon_reunited"]),
 "plant_rose":("28-hammerlocke-usina-rose-v1",7653,(18,9),(18,10),8,"BlueGalarRoseQA",["chairman_rose"]),
}

def sha(raw):return sha256(raw).hexdigest()
def ck(v,m):
    if not v:raise ValueError(m)
def stage(base,out):
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and out.parent.resolve()==tmp and base.parent.resolve()==tmp and not out.exists()
       and not base.is_symlink(),"fresh hosted scratch only")
    before=(base/"receipt.json").read_bytes()
    r=json.loads(before)
    ck(not any(r[k] for k in ("installer","native","hall_room_added")) and r["lift_rooms"]==1,
       "unexpected active facilities")
    out.mkdir(); shared={}
    for role,(slug,eid,at,stand,face,sprite,sequence) in CONTACTS.items():
        t=r["rooms"][slug]
        body=(base/(slug+".rxdata")).read_bytes()
        ck(t["mapid"] is None and t["portals"]==t["events"]==0 and sha(body)==t["candidate_map_sha256"],
           "physical scene requires exact approved isolated source: "+role)
        plane=dry.Plane(base,slug,slug+".rxdata",0,sha(body))
        floor,required=rooms.authored(rooms.PINS[slug][0])
        proof=plane.seat(stand,at)
        ck(proof and proof["face"]==face and at in floor and stand in floor and at not in required,
           "scene overlaps a walkable door or stage contact")
        path=plane.distances(required[0],(at,))
        ck(set(required+[stand])<=path.keys(),"actor blocks approved corridor: "+role)
        cmd=("BlueGalarFinaleContacts.offer(:"+role+",self) if defined?(BlueGalarFinaleContacts)").encode()
        event=pages.action(eid,*at,"GALAR_G06_FINALE_"+role.upper(),[pages.cmd(355,0,cmd),pages.cmd(0,0)],sprite)
        placed=pages.mount_only_pages(body,{eid:event})
        native=dry.GO.loads(placed).attrs
        previous=dry.GO.loads(body).attrs
        ck(set(native["@events"])=={eid} and all(v==native[k] for k,v in previous.items() if k!="@events") and
           [a.attrs["@code"] for a in native["@events"][eid].attrs["@pages"][0].attrs["@list"]]==[355,0],
           "late contact changed non-scene data")
        (out/(role+".candidate.rxdata")).write_bytes(placed)
        shared[role]={"board":slug,"event":eid,"xy":at,"stand":stand,"face":face,"sprite":sprite,
          "scene_keys":sequence,"distance":path[stand],"map_before":sha(body),"map_after":sha(placed)}
    (out/"receipt.json").write_text(json.dumps({"source":sha(before),"contacts":shared,
      "hall_reserved_only":True,"eternatus_unmounted":True,"roles_assigned":0,"new_transfers":0,
      "armed":False,"native":False,"installer":False},sort_keys=True)+"\n",encoding="utf8")
    print("MAPID_GALAR_G06_FINALE_SCENE_CONTACTS_STAGED rooms=4 actors=4 no_warps=true native=false")
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
