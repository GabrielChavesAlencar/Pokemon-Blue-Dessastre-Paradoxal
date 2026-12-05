"""A03r · Cold text-only equipment desk Action and exact reverse stair return."""
from hashlib import sha256

import paldea_a03q_clavell_living_stage as prior
from build_johto_events import EVENT_CLASSES

house,cabo,path,intro=prior.house,prior.cabo,prior.path,prior.intro
ROOM=prior.ROOM
DESK=453
MARKER="MAPID_PALDEA_A03R_EQUIPMENT_DESK_COLD_SOURCE_OK"
PREDECESSOR={"run":47524670032,"job":145688370431,"head":"d4605e17f3c612eb8f799abb4aa7eaaa93d45f04",
             "marker":"MAPID_PALDEA_A03Q_MOM_THEN_CLAVELL_NATIVE_NO_WRITE_OK","artifact":15934976864,
             "sha256":"9eaa87ee290725bf5c64df8bb3dbc643caccf2da44f3bbaeabfde9f9f09022cd"}


def return_route(inside,outside,exterior):
    ip,pr,op=path.exact_pass(inside,outside)
    terrain=house.home.geometry()
    proof=intro.topology(exterior,terrain,cabo.layout(exterior),ip,pr,op)
    cabo.need(proof["steps"]==106,"unverified house terrain")
    row=intro.ROLES[2]
    mid=8027
    cabo.need(row==(DESK,mid,(9,5),(9,6,8),b"",526,"equipment_desk"),"wrong equipment desk Action")
    i=9+5*house.home.W
    cabo.need(terrain[1][i]==526 and ip[526]&15==15 and pr[526]==0 and
              path.walk.closed(terrain,house.home.W,house.home.H,ip,(9,5)),
              "desk prop must stay solid and use the original interior palette")
    detour=path.path(*prior.ROUTE_CORNERS)
    ordinary=path.plans()
    down=ordinary["down"][1][:10]
    up=ordinary["up"][1]
    cold=path.PORTS["downstairs_stair"]
    cabo.need(detour[0]==down[-1] and detour[-1]==(22,17) and down[0]==cold[1]==(26,4) and
              cold==(mid,(26,4),8,(26,3),(mid,16,19,4)) and up[-1]==(16,19) and up[0]==(9,6),
              "stairs must be the original opposite-direction Player Touch; no direct warp to bedroom")
    def wire(points):
        keys=path.walk.leg(terrain,house.home.W,house.home.H,ip,points)
        return [[d,*xy,True] for d,xy in zip(keys,points[1:])]
    lower=wire(detour[::-1]+down[-2::-1])
    upper=wire(up[::-1])
    cabo.need(len(lower)==23 and len(upper)==20 and lower[-1][1:3]==[26,4] and upper[-1][1:3]==[9,6],
              "replay of the lower and upper detours is not exact")
    return {"downstairs_reverse":lower,"upstairs_reverse":upper,"qa_native_reverse_cap":402,
            "native_stairs_proven_here":0,"moves":len(lower)+len(upper)}


def prepare(read,files,inside,outside,exterior):
    movement=return_route(inside,outside,exterior)
    rooms,qproof=prior.prepare(read,files,inside,outside,exterior)
    obj=cabo.loads(rooms[ROOM])
    baseline=dict(obj.attrs)
    cabo.need(set(baseline["@events"])=={401,402,403,451,452} and qproof["ordinary_steps_from_mom"]==14,
              "prior Mom and Clavell must retain their existing exact isolated pages")
    obj.attrs["@events"]={**baseline["@events"],DESK:intro.make_event(intro.ROLES[2])}
    changed=cabo.serialize(obj,EVENT_CLASSES)
    after=cabo.loads(changed).attrs
    cabo.need(after["@events"]==obj.attrs["@events"] and
              all(after[k]==v for k,v in baseline.items() if k!="@events"),
              "desk stage changed corridor, tile, Actor, or stair")
    return {**rooms,ROOM:changed},{
        "marker":MARKER,"predecessor":PREDECESSOR,"map_id":8027,"map_sha256":sha256(changed).hexdigest(),
        "movement":movement,"action":453,"effect":"text_only","desk_tile":526,"starter":False,"equipment_granted":False,
        "title_owner_or_checkpoint_changed":False,"save_writes":0,"installed":False,"new_ids":0,"native_verified":False}
