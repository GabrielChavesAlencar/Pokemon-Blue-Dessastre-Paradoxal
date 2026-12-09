"""Detached R03 south bridge-to-R01 boundary; never allocates or installs maps."""
import argparse
from collections import deque
import hashlib
import json
from pathlib import Path

import alola_route03_north as r3
from alola_route_outskirts_compose import compose, WIDTH, HEIGHT, school
from build_johto_events import EVENT_CLASSES, event_page, ruby
from registry import parse, validate
from server.ruby_marshal import loads
from stage import serialize

R03,R01=6012,6010
MERGE=(32,14)
IKI=(7,1)
R3_EDGE,R3_STAND=(35,28),(35,27)
# Authored landing on the high Route 1 ledge. Distinct from both existing
# gates. This is inspired by layout/role only, not cartridge coordinates.
R1_EDGE,R1_STAND=(16,0),(16,1)
DIRECTIONS={2:(0,1),4:(-1,0),6:(1,0),8:(0,-1)}
LIMITS={R03:(R3_STAND,R3_EDGE,2,R01,R1_STAND,2),
        R01:(R1_STAND,R1_EDGE,8,R03,R3_STAND,8)}
EVENT=996


def need(yes,message):
    if not yes:
        raise ValueError(message)


def read(root,file):
    return json.loads((root/file).read_text(encoding="utf8"))


def shortest(floor,origin,end):
    need(origin in floor and end in floor,"approach is not dry")
    q=deque([origin])
    previous={origin:None}
    while q and end not in previous:
        x,y=q.popleft()
        for direction,(dx,dy) in DIRECTIONS.items():
            p=(x+dx,y+dy)
            if p in floor and p not in previous:
                previous[p]=((x,y),direction)
                q.append(p)
    need(end in previous,"sealed corridor cannot reach its adjacent stand")
    out=[]
    while end!=origin:
        before,direction=previous[end]
        out.append((direction,*end))
        end=before
    return out[::-1]


def prepare(layout_ref,r03_ref,registry):
    reg=parse(registry.read_bytes())
    owns=validate(reg)
    expected={6000:"iki_town",6010:"route_01",6011:"route_02",6012:"route_03",6028:"mahalo_trail"}
    for mid,unit in expected.items():
        key="alola:usum:"+unit
        need(owns.get(mid)==key and reg["maps"][key]["owner"]=="alola" and
             reg["maps"][key]["state"]=="reserved","central owner or status changed")
    north=read(r03_ref,"alola_route03_north_layout.json")
    r3_layers,r3_walls,_=r3.geometry(north)
    first=read(layout_ref,"alola_route01_layout.json")
    outskirts=read(layout_ref,"alola_outskirts_school_approach_layout.json")
    yard=read(layout_ref,"alola_trainers_school_layout.json")
    r1_layers,r1_walls,r1_caps=compose(first,outskirts,yard)
    need(tuple(north["anchors"]["merge"])==MERGE and
         tuple(north["anchors"]["bridge_stop"])==R3_STAND and north["caps"]["bridge_south"] is False and
         tuple(first["anchors"]["iki_stairs"])==IKI,"existing approach names changed")
    need({R3_EDGE,(0,14),(35,0)}<=r3_walls and
         {R1_EDGE,(7,0),(33,24),(26,44),(0,48)}<=r1_walls and R1_EDGE not in r1_caps,
         "caps, old routes or distinct landing changed")
    r03_path=shortest(r3.ground_paths()-r3_walls,MERGE,R3_STAND)
    # The landing must reach Iki along the high ledge without crossing stairs,
    # water, grass encounters, or the old entrance from the outskirts.
    top={(x,1) for x in range(1,WIDTH-1)}-r1_walls
    r01_path=shortest(top,R1_STAND,IKI)
    need(len(r03_path)==16 and len(r01_path)==9,"approved witness geometry changed")
    payload={R03:r3.map_bytes(north,r3_layers,1),
             R01:school.map_bytes({"size":[WIDTH,HEIGHT]},r1_layers,1)}
    return payload,{R03:r03_path,R01:r01_path}


def overlay(old):
    need(set(old)==set(LIMITS),"invalid bridge QA map set")
    out={}
    for mid,(origin,wall,destination_facing,dest,arrival,arrive_facing) in LIMITS.items():
        dx,dy=DIRECTIONS[destination_facing]
        need((origin[0]+dx,origin[1]+dy)==wall and LIMITS[dest][0]==arrival,
             "not reciprocal or not adjacent")
        m=loads(old[mid])
        need(m.attrs["@events"]=={},"existing actors must not be replaced")
        page=event_page(warp=(dest,*arrival),touch=False)
        page.attrs["@list"][0].attrs["@parameters"][4]=arrive_facing
        m.attrs["@events"][EVENT]=ruby("RPG::Event",id=EVENT,x=wall[0],y=wall[1],
           name=b"ALOLA_QA_ROUTE3_SOUTH_ACTION_ONLY",pages=[page])
        out[mid]=serialize(m,EVENT_CLASSES)
    verify(old,out)
    return out


def verify(old,new):
    need(set(old)==set(new)==set(LIMITS),"bad bridge map set")
    for mid,(_,wall,_,dest,arrival,face) in LIMITS.items():
        native=loads(new[mid])
        events=native.attrs["@events"]
        need(set(events)=={EVENT},"wrong number of detached actions")
        event=events.pop(EVENT).attrs
        need(event["@id"]==EVENT and (event["@x"],event["@y"])==wall and
             len(event["@pages"])==1 and native==loads(old[mid]),
             "only the exact Action event may differ; tiles must remain closed")
        page=event["@pages"][0].attrs
        cmds=[(c.attrs["@code"],c.attrs["@indent"],c.attrs["@parameters"])
              for c in page["@list"]]
        need(page["@trigger"]==0 and page["@through"] is False and
             cmds==[(201,0,[0,dest,*arrival,face,0]),(0,0,[])],
             "nonreciprocal or non-Action transfer")
    return True


def main():
    parser=argparse.ArgumentParser()
    for flag in ("layout-ref","route03-ref","registry"):
        parser.add_argument("--"+flag,required=True,type=Path)
    args=parser.parse_args()
    old,steps=prepare(args.layout_ref,args.route03_ref,args.registry)
    after=overlay(old)
    for invalid in ({R03:old[R03]}, {R03:old[R03],R01:old[R03]}, after):
        try:
            if invalid is after:
                overlay(invalid)
            else:
                verify(old,invalid)
        except ValueError:
            pass
        else:
            raise ValueError("validator accepted an incomplete, mismatched or repeated bridge overlay")
    print("ALOLA_AL01BH_SOUTH_BRIDGE_SOURCE_OK",json.dumps({
        "refs":[R03,R01],"source_paths":{n:len(x) for n,x in steps.items()},
        "acts_in_detached_bytes":len(after),"digests":{n:hashlib.sha256(v).hexdigest() for n,v in after.items()},
        "terrain_caps_unchanged":True,"mahalo_plank_bridge_used":False,
        "iki_open":False,"map_ids_created":0,"native":False,"installed":False,
    },sort_keys=True))


if __name__=="__main__":
    main()
