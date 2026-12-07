"""In-memory acceptance specimen for the public Wyndon Stadium front door.

First-party gameplay frames (seen from the two documented spaces):
https://cdn.mos.cms.futurecdn.net/VgPXZBnU7tYoAMY8tSm9wQ.png
https://www.supersoluce.com/sites/default/files/node/2802345/soluce-pokemon-epee-bouclier-winscor-015.jpg
Public entry is before desk enrollment, corroborated by the capture-backed guide:
https://www.gamerguides.com/pokemon-sword-and-shield/guide/story-walkthrough/the-champion-cup/wyndon-stadium-semifinals

These are coordinates in our own Kanto-tile adaptation, not the cartridge.
Return through the front threshold is a Blue safety contract, not evidence of
the original event bytecode. No Finals tunnel, elevator, Hop, Cup or real IDs.
"""
import hashlib
import json
import unittest

import galar_b08c_wyndon_stadium_forecourt as outside
import galar_b08f_wyndon_stadium_reception as reception
import galar_b08r_wyndon_league_public_seam as street
import galar_b07a_spikemuth_dry_alley as model
from galar_b05a_route06_terraces import walk
from galar_postwick_pilot import check, loads, map_bytes, obj, serialize, table_values
from galar_route05 import read

# Not valid MapID registry allocations: constant fake namespace used only on
# these two byte arrays; not a template that accepts live IDs as arguments.
FAKE = (940001,940002)
ENDOORS = (outside.CAP["stadium"], reception.CAP["forecourt"])
LAND = (outside.MARK["stadium"], reception.MARK["forecourt"])
FACING = (2,8)
PALETTES = (outside.ROLES, reception.indoor.ROLE)
SLOTS = (1,3)
FLOOR_ROLE = ("P",".")
MAPS = (outside.SIZE,reception.SIZE)
SIDE_LOCKS = ((outside.CAP["north_center"], outside.CAP["city_boulevard"]),
              (reception.CAP["west_gate"], reception.CAP["east_gate"],reception.CAP["reception_desk"]))


EVENT_CLASSES = {"RPG::Event", "RPG::Event::Page", "RPG::Event::Page::Condition",
                 "RPG::Event::Page::Graphic", "RPG::MoveRoute", "RPG::MoveCommand", "RPG::EventCommand"}


def event_bytes(value):
    # The shared geometry serializer intentionally excludes events unless a
    # specific detached caller provides an exact local allowlist.
    return serialize(value, extra_classes=EVENT_CLASSES)


def command(code,parameters):
    return obj("RPG::EventCommand",code=code,indent=0,parameters=parameters)


def anonymous_touch(cap, destination):
    x,y=cap
    condition=obj("RPG::Event::Page::Condition",switch1_valid=False,switch2_valid=False,
                  variable_valid=False,self_switch_valid=False,switch1_id=1,switch2_id=1,
                  variable_id=1,variable_value=0,self_switch_ch=b"A")
    graphic=obj("RPG::Event::Page::Graphic",tile_id=0,character_name=b"",
                character_hue=0,direction=2,pattern=0,opacity=255,blend_type=0)
    route=obj("RPG::MoveRoute",repeat=True,skippable=False,list=[obj("RPG::MoveCommand",code=0,parameters=[])])
    page=obj("RPG::Event::Page",condition=condition,graphic=graphic,move_type=0,
             move_speed=3,move_frequency=3,move_route=route,walk_anime=True,step_anime=False,
             direction_fix=False,through=False,always_on_top=False,trigger=1,
             list=[command(201,[0,FAKE[destination],*LAND[destination],FACING[destination],0]),command(0,[])])
    return obj("RPG::Event",id=1,name=b"Galar_B08s_Synthetic_Public_Threshold",x=x,y=y,pages=[page])


def make_candidate(rows,size,side):
    roles,slot=PALETTES[side],SLOTS[side]
    cap=ENDOORS[side]
    w,h=size
    fields,dry,digest=model.render(rows,size,roles,slot)
    background=[roles[fields[x,y]][0] for y in range(h) for x in range(w)]+[0]*(2*w*h)
    before=map_bytes(w,h,background,slot)
    check(hashlib.sha256(before).hexdigest()==digest and cap not in dry and LAND[side] in dry,
          "source door or landing changed")
    background[cap[1]*w+cap[0]]=roles[FLOOR_ROLE[side]][0]
    new=loads(map_bytes(w,h,background,slot))
    new.attrs["@events"]={1:anonymous_touch(cap,1-side)}
    return before,event_bytes(new),dry|{cap}


def move_model(position,move,floors,specs):
    case,x,y=position
    tx,ty=x+move[0],y+move[1]
    if (tx,ty) not in floors[case]:
        return position
    if (tx,ty)!=ENDOORS[case]:
        return case,tx,ty
    decoded=specs[case]
    index=FAKE.index(decoded[1])
    return (index,decoded[2],decoded[3])


def signed_data(before,after,side,floor):
    w,h=MAPS[side]
    cap,own_landing=ENDOORS[side],LAND[side]
    baseline,changed=(loads(x).attrs for x in (before,after))
    # One ground cell and one event are the entire difference. Falling through
    # the unrelated entrances, on top of the event on arrival, or to a false
    # nearby reserved ID all fail.
    check(not baseline["@events"] and set(changed["@events"])=={1} and
          all(changed[k]==v for k,v in baseline.items() if k not in ("@events","@data")),
          "only one public threshold event belongs here")
    old,new=(table_values(a["@data"])[1] for a in (baseline,changed))
    check({i for i,(a,b) in enumerate(zip(old,new,strict=True)) if a!=b}=={cap[1]*w+cap[0]} and
          new[cap[1]*w+cap[0]]==PALETTES[side][FLOOR_ROLE[side]][0],"only exact door ground may change")
    check(cap in floor and own_landing in floor and not (set(SIDE_LOCKS[side])&floor),
          "adjacent destination not safe or unrelated gate opened")
    event=changed["@events"][1]
    check(event==anonymous_touch(cap,1-side),"public door event differs: touch, destination, position or script")
    page=event.attrs["@pages"][0].attrs
    ops=[(u.attrs["@code"],u.attrs["@parameters"]) for u in page["@list"]]
    check(len(ops)==2 and ops[0][0]==201 and ops[1]==(0,[]) and page["@trigger"]==1,
          "only Player Touch transfer and termination may be modeled")
    return ops[0][1]


def proof():
    p=read("galar_route05_source_roles.json")
    a=street.certify(read("galar_b08r_wyndon_league_public_seam.json"),p)
    rec=reception.compile_reception(reception.layout(),reception.indoor.role_observation(),*reception.prior())
    variants=[make_candidate(rows,size,i) for i,(rows,size) in enumerate(zip(
        (outside.layout(),reception.layout()),MAPS,strict=True))]
    before=tuple(hashlib.sha256(x[0]).hexdigest() for x in variants)
    check(before[0]==a["sealed_original_sha256"][1] and before[1]==rec["map_sha256"],
          "released geometry receipts or prior street proof no longer exact")
    floors=[v[2] for v in variants]
    specs=[signed_data(*variants[i][:2],i,floors[i]) for i in range(2)]
    at=(0,*LAND[0])
    arrival=move_model(at,(0,-1),floors,specs)
    check(arrival==(1,*LAND[1]) and move_model(arrival,(0,-1),floors,specs)==(1,30,36) and
          move_model(arrival,(0,1),floors,specs)==at and move_model(at,(0,1),floors,specs)==(0,36,6),
          "public threshold must be reversible with no bounce on landing")
    stairs=walk(outside.MARK["stairs_base"],floors[0])
    hall=walk(LAND[1],floors[1])
    check(stairs[LAND[0]]>0 and hall[reception.MARK["reception_desk"]]>0 and
          reception.CAP["reception_desk"] not in hall,"travel to public floor must not enroll the player")
    return {"marker":"MAPID_GALAR_B08S_PUBLIC_FOYER_DOOR_MARSHAL_OK",
            "sealed_geometry_sha256":before,
            "stairs_to_outside_landing_steps":stairs[LAND[0]],
            "inside_landing_to_desk_stance_steps":hall[reception.MARK["reception_desk"]],
            "candidate_ground_deltas":[1,1],"synthetic_events_roundtripped":2,
            "reciprocal_and_no_landing_retrigger":True,"desk_and_cup_unchanged":True,
            "mapinfo_entries":0,"actual_ids":None,"active_transfers":0,"files_written":0,
            "installed":False,"native":False}


class Checks(unittest.TestCase):
    def test_exact_maps_and_action(self):
        result=proof()
        self.assertEqual((result["synthetic_events_roundtripped"],result["active_transfers"]),(2,0))
        self.assertIsNone(result["actual_ids"])

    def test_wrong_target_wrong_facing_and_landing_bounce_refused(self):
        b,c,d=make_candidate(outside.layout(),outside.SIZE,0)
        for slot,value in ((1,7036),(1,FAKE[0]),(2,ENDOORS[1][0]+1),(3,ENDOORS[1][1]),(4,2)):
            a=loads(c)
            a.attrs["@events"][1].attrs["@pages"][0].attrs["@list"][0].attrs["@parameters"][slot]=value
            with self.subTest(slot=slot,value=value),self.assertRaisesRegex(ValueError,"public door event differs"):
                signed_data(b,event_bytes(a),0,d)

    def test_non_door_gate_and_non_touch_refused(self):
        b,c,d=make_candidate(reception.layout(),reception.SIZE,1)
        for key,value in (("@trigger",0),("@through",True)):
            a=loads(c)
            a.attrs["@events"][1].attrs["@pages"][0].attrs[key]=value
            with self.assertRaisesRegex(ValueError,"public door event differs"):
                signed_data(b,event_bytes(a),1,d)
        with self.assertRaisesRegex(ValueError,"unrelated gate"):
            signed_data(b,c,1,d|{reception.CAP["west_gate"]})


if __name__=="__main__":
    print(json.dumps(proof(),sort_keys=True))
    unittest.main(verbosity=2)
