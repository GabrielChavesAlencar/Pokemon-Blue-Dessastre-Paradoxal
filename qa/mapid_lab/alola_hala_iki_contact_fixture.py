"""AL01af: disposable silent Hala contact marker, never emit or install a map."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from alola_hala_grand_trial_contract import ACTOR,load_plan as source_hala
from alola_iki_stage import HERE, cells, need, plans, read
from alola_trainers_school import audit_palette,map_bytes,reach,rectangle
from scripts.regions.stage import serialize
from server.ruby_marshal import RubyObject,loads

ID=6000
FIXTURE_ID=1  # Total event namespace of this in-memory, freshly built map; must not collide.
ACTOR_XY=(15,15)
STOP=(14,15)
START=(14,25)
OUTER=((14,0),(14,26))
STAIR_APPROACH=(14,13)
CLASSES=frozenset(("RPG::Event","RPG::Event::Page","RPG::Event::Page::Condition",
                   "RPG::Event::Page::Graphic","RPG::MoveRoute","RPG::MoveCommand",
                   "RPG::EventCommand"))


def ruby(kind,**atts):
    return RubyObject(kind,{"@"+k:v for k,v in atts.items()})


def silent_actor():
    condition=ruby("RPG::Event::Page::Condition",switch1_valid=False,switch2_valid=False,
                   variable_valid=False,self_switch_valid=False,switch1_id=1,switch2_id=1,
                   variable_id=1,variable_value=0,self_switch_ch=b"A")
    graphic=ruby("RPG::Event::Page::Graphic",tile_id=0,character_name=ACTOR["name"].encode("ascii"),
                 character_hue=0,direction=4,pattern=0,opacity=255,blend_type=0)
    route=ruby("RPG::MoveRoute",repeat=True,skippable=False,
               list=[ruby("RPG::MoveCommand",code=0,parameters=[])])
    page=ruby("RPG::Event::Page",condition=condition,graphic=graphic,move_type=0,
              move_speed=3,move_frequency=3,move_route=route,walk_anime=True,
              step_anime=False,direction_fix=True,through=False,always_on_top=False,trigger=0,
              list=[ruby("RPG::EventCommand",code=0,indent=0,parameters=[])])
    return ruby("RPG::Event",id=FIXTURE_ID,name=b"QA Hala contact - explicit Kanto fallback",
                x=ACTOR_XY[0],y=ACTOR_XY[1],pages=[page])


def inspect_fixture(original,fixture):
    need(original.name==fixture.name=="RPG::Map" and original.attrs["@events"]=={} and
         set(fixture.attrs["@events"])=={FIXTURE_ID},"must start from a new empty in-memory Iki map")
    need(fixture.attrs["@events"][FIXTURE_ID]==silent_actor(),
         "graphic, actor, trigger, route or any event command differs")
    need({k:v for k,v in fixture.attrs.items() if k!="@events"}==
         {k:v for k,v in original.attrs.items() if k!="@events"},
         "terrain, encounter table, audio or map metadata changed")


def build(frlg=None):
    src=source_hala()
    d,role=plans()
    need(role==276 and d["id"]==ID and src["venue_reference"]==ID,"existing Iki ownership changed")
    layers,blocked=cells(d)
    floor=rectangle((0,0,d["size"][0]-1,d["size"][1]-1))-blocked
    path={(14,y) for y in range(STOP[1],START[1]+1)}
    need(d["south"]==list(START) and d["central_stair_approach"]==list(STAIR_APPROACH) and
         path<=floor and ACTOR_XY in floor and set(OUTER)<=blocked and
         (ACTOR_XY[0]-STOP[0],ACTOR_XY[1]-STOP[1])==(1,0),
         "unreviewed ownership or contact, return or caps")
    need(STAIR_APPROACH in reach(STOP,floor-{ACTOR_XY}) and
         reach(START,path)==path and reach(STOP,path)==path,
         "actor blocks original stair progression or return path")
    need(ACTOR_XY not in path and ACTOR_XY!=tuple(d["ceremonial_platform"]),
         "do not conflate Hala's stairs contact with the earlier ceremony")
    slot=1
    palette=None
    if frlg is not None:
        r=frlg.resolve(strict=True)
        infos=loads(read(r,"Data/MapInfos.rxdata"))
        need(5 in infos and ID not in infos,"unexpected source membership")
        slot=loads(read(r,"Data/Map005.rxdata")).attrs["@tileset_id"]
        palette=audit_palette(r,loads(read(r,"Data/Tilesets.rxdata")),slot,d,layers,blocked)
    base_bytes=map_bytes(d,layers,slot)
    base=loads(base_bytes)
    out=ruby("RPG::Map")
    out.attrs={**base.attrs,"@events":{FIXTURE_ID:silent_actor()}}
    fixture_bytes=serialize(out,extra_classes=CLASSES)
    inspect_fixture(base,loads(fixture_bytes))
    need(map_bytes(d,layers,slot)==base_bytes,"base authored Iki mutated")
    return (base_bytes,fixture_bytes,{"map_id":ID,"checked_original_palette":palette,"fixture_only":True,
        "fallback_label":ACTOR["label"],"actor_xy":list(ACTOR_XY),"player_xy":list(STOP),
        "dry_approach_steps":len(path)-1,"dry_return_steps":len(path)-1,"no_op_event_slots":1,
        "sha256_in_memory":sha256(fixture_bytes).hexdigest(),"trigger_nonzero_commands":0,"warps":0,
        "installed":False,"native":False,"saves_touched":False})


if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("--frlg",type=Path)
    options=a.parse_args()
    print("MAPID_ALOLA_AL01AF_HALA_DISPOSABLE_CONTACT_FIXTURE_OK",
          json.dumps(build(options.frlg)[2],sort_keys=True))
