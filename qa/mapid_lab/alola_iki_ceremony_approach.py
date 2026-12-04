"""AL01h: validate the already-authored Iki approach without staging any map."""
import json
from pathlib import Path

from alola_iki_stage import DIRT, DIRT_LEFT, DIRT_RIGHT, PLANK, cells, need, plans, verify_walk

HERE=Path(__file__).resolve().parent
PLAN=HERE/"alola_iki_ceremony_approach.json"


def check_approach(plan,layout,terrain):
    expected_keys={"schema","map_id","owner","kind","source_area","closed_route_from",
                   "presentation_stop","presentation_facing","ceremonial_focus","route"}
    need(type(plan) is dict and plan.keys()==expected_keys and
         [plan[k] for k in ("schema","map_id","owner","kind","source_area","closed_route_from")] ==
         [1,6000,"alola:usum:iki_town","blue_authored_static_approach","ceremonial_platform","mahalo_trail_north_interior"] and
         layout["id"]==6000 and layout["key"]==plan["owner"] and
         layout["future_ports"]["north"]=="alola:usum:mahalo_trail",
         "unexpected scope: static approach for already-owned Iki only")
    w,h=layout["size"]
    layers,blocked=terrain
    ground,decoration,top=layers
    walkable={(x,y) for y in range(h) for x in range(w) if (x,y) not in blocked}
    verify_walk(layout,walkable)
    need(all(len(row)==w*h for row in layers),"unexpected authored tile count")
    rows=layout["platform_rows"]
    platform={(x,int(y)) for y,(left,right) in rows.items() for x in range(left,right+1)}
    painted={(x,y) for y in range(h) for x in range(w) if ground[y*w+x] in PLANK}
    need(painted==platform and len(platform)==24 and platform<=walkable,"inexact ceremonial wood footprint")
    need(all(not decoration[y*w+x] and not top[y*w+x] for x,y in platform),"decorated ceremony footprint")
    focus=tuple(layout["ceremonial_platform"])
    need(tuple(plan["ceremonial_focus"])==focus==(14,9) and focus in platform and plan["presentation_facing"]=="north",
         "ceremonial focal point has changed")
    need(type(plan["route"]) is list and all(type(row) is list and len(row)==2 and
         all(type(a) is int for a in row) for row in plan["route"]),"route must contain typed tile pairs")
    path=[tuple(step) for step in plan["route"]]
    stop=tuple(plan["presentation_stop"])
    need(len(path)>=3 and len(set(path))==len(path) and path[0]==tuple(layout["north"])==(14,1) and
         path[-2]==(focus[0],focus[1]+2) and path[-1]==stop==(focus[0],focus[1]+1),
         "wrong in-town return, side sweep or facing at presentation stop")
    need(all(abs(x-xx)+abs(y-yy)==1 for (x,y),(xx,yy) in zip(path,path[1:])),
         "non-cardinal step or teleport")
    dirt={DIRT_LEFT,DIRT,DIRT_RIGHT}
    need(all((x,y) in walkable and not decoration[y*w+x] and not top[y*w+x] and
          ground[y*w+x] in dirt for x,y in path[:-1]) and stop in platform,
         "must reach the front facing north via the dirt plaza, outside the wood before the last step")
    need(not (set(path) & {(x,0) for x in range(w)}) and focus not in path,
         "cannot cross the closed north rim or walk through the ceremonial center")
    return {"map_id":6000,"approach_steps":len(path)-1,"wood_cells":len(platform),
            "canonical_3d_coordinates":False,"event_positions":0,"opened_ports":0,
            "native":False,"installed":False}


def replay():
    layout,donor=plans()
    need(donor==276,"Kanto tileset role changed")
    plan=json.loads(PLAN.read_text(encoding="utf-8"))
    return check_approach(plan,layout,cells(layout))


if __name__=="__main__":
    print("MAPID_ALOLA_IKI_CEREMONIAL_APPROACH_STATIC_OK", json.dumps(replay(),sort_keys=True))
