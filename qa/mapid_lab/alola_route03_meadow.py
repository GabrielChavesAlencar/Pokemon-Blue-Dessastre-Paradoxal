"""Sealed 6012 plus an exact Action-only link to the tested Alola scratch pair."""
import json
from pathlib import Path
import sys
sys.path[:0] = [str(Path(__file__).resolve().parents[2])]

import alola_route03_north as north
import alola_melemele_meadow as meadow
from alola_meadow_seaward_overlay import CAVE, MEADOW, build_overlay, expect, sealed_maps
from build_johto_events import EVENT_CLASSES, event_page, ruby
from server.ruby_marshal import loads
from stage import serialize

ROUTE=6012
EVENT=902
# departure tile, wall event tile, facing, destination, arrival, arrival facing
LINKS={ROUTE:((35,1),(35,0),8,MEADOW,(40,14),4),
       MEADOW:((40,14),(41,14),6,ROUTE,(35,1),2)}


def seed():
    checked=sealed_maps()
    plan=north.load_plan()
    layers,walls,stats=north.geometry(plan)
    mplan=meadow.load_plan()
    _,mwalls,_=meadow.geometry(mplan)
    expect(plan["anchors"]["meadow_stop"]==[35,2] and
           mplan["anchors"]["route3_approach"]==[40,14] and
           (35,1) not in walls and {(0,14),(35,0),(35,28)}<=walls and
           (41,14) in mwalls and stats["opened_ports"]==0,"unexpected approach or open cap")
    return {ROUTE:north.map_bytes(plan,layers,1),**build_overlay(checked)}


def verify(before,after):
    expect(set(before)==set(after)=={ROUTE,MEADOW,CAVE} and after[CAVE]==before[CAVE],
           "Seaward map changed or extra map")
    for mid,(origin,edge,direction,dest,arrival,face) in LINKS.items():
        opposite=LINKS[dest]
        expect(opposite[0]==arrival and opposite[4]==origin and opposite[5]==10-direction,
               "wrong reciprocal landing")
        dx,dy={8:(0,-1),6:(1,0)}[direction]
        expect((origin[0]+dx,origin[1]+dy)==edge,"not a facing Action")
        old,new=loads(before[mid]),loads(after[mid])
        event=new.attrs["@events"].pop(EVENT,None)
        expect(event is not None and old==new,"baseline or extra event changed")
        q=event.attrs
        expect(q["@id"]==EVENT and (q["@x"],q["@y"])==edge and
               q["@name"]==b"ALOLA_ROUTE03_MEADOW_QA_ACTION_ONLY" and len(q["@pages"])==1,"wrong actor")
        page=q["@pages"][0].attrs
        expect(page["@trigger"]==0 and page["@through"] is False and
               [(c.attrs["@code"],c.attrs["@parameters"]) for c in page["@list"]]==
               [(201,[0,dest,*arrival,face,0]),(0,[])],"not an exact Action transfer")
    return {"maps":[ROUTE,MEADOW,CAVE],"additional_actions":2,"old_seaward_actions_unchanged":2,
            "outside_exits_opened":0,"native":False,"installed":False}


def compose(initial):
    baseline=seed()
    expect(initial==baseline,"not the exact isolated three-map source")
    after=dict(initial)
    for mid,(_,edge,_,dest,arrival,face) in LINKS.items():
        m=loads(initial[mid])
        expect(EVENT not in m.attrs["@events"],"event already occupied")
        page=event_page(warp=(dest,*arrival),touch=False)
        page.attrs["@list"][0].attrs["@parameters"][4]=face
        m.attrs["@events"][EVENT]=ruby("RPG::Event",id=EVENT,name=b"ALOLA_ROUTE03_MEADOW_QA_ACTION_ONLY",
                                        x=edge[0],y=edge[1],pages=[page])
        after[mid]=serialize(m,EVENT_CLASSES)
    verify(initial,after)
    return after


if __name__=="__main__":
    old=seed()
    print("MAPID_ALOLA_ROUTE03_MEADOW_ACTION_SOURCE_OK",json.dumps(verify(old,compose(old)),sort_keys=True))
