"""Two-way in-memory RMXP Action transfer, for isolated Alola QA only."""
import json
from hashlib import sha256
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts/regions")]

from build_johto_events import EVENT_CLASSES, event_page, ruby
from stage import serialize
from server.ruby_marshal import loads
import alola_melemele_meadow as meadow
import alola_seaward_approach as cave
from galar_postwick_pilot import map_bytes as mkmap

MEADOW, CAVE = 6036, 6037
SPECS = {
    MEADOW: (901, (0, 16), (1, 16), 4, CAVE, (25, 1), 2),
    CAVE: (901, (25, 0), (25, 1), 8, MEADOW, (1, 16), 6),
}


def expect(ok, reason):
    if not ok:
        raise ValueError(reason)


def sealed_maps():
    plan=meadow.load_plan()
    layers,walls,stats=meadow.geometry(plan)
    mslot=1   # source-fixture slot; not a published palette ID
    expect((0,16) in walls and stats["opened_ports"]==0 and plan["anchors"]["seaward_approach"]==[1,16],
           "Meadow sealed approach changed")
    cdoc=cave.read("alola_seaward_approach_layout.json")
    roles=cave.read("galar_mine01_source_roles.json")
    cave.ownership(cave.read("extended_registry.json"), cave.read("alola_lab_candidate.json"))
    cstats=cave.stage_in_memory(cdoc,roles)
    w,h=cave.SIZE
    art=[cave.TILES[t] for row in cdoc["rows"] for t in row]+[0]*(2*w*h)
    cb=mkmap(w,h,art,6)
    expect(sha256(cb).hexdigest()==cstats["shape_sha256"] and cdoc["caps"]==cave.CAPS,
           "Cave QA shape or sealed approaches changed")
    return {MEADOW:meadow.map_bytes(plan,layers,mslot), CAVE:cb}


def build_overlay(initial):
    """Compute an exact two-record diff; reject the real game, occupied maps or other IDs."""
    baseline=sealed_maps()
    expect(set(initial)==set(baseline) and all(initial[mid]==blob for mid,blob in baseline.items()),
           "only the exact two sealed QA records may be overlaid")
    result={}
    for mid,(eid,edge,_,_,dest,arrival,face) in SPECS.items():
        map_obj=loads(initial[mid])
        before=map_obj.attrs
        expect(not before["@events"] and not before["@encounter_list"], "unexpected baseline gameplay")
        page=event_page(warp=(dest,*arrival),touch=False)
        page.attrs["@list"][0].attrs["@parameters"][4]=face
        x,y=edge
        before["@events"][eid]=ruby("RPG::Event",id=eid,name=b"ALOLA_SEAWARD_QA_ACTION_ONLY",
                                   x=x,y=y,pages=[page])
        result[mid]=serialize(map_obj,EVENT_CLASSES)
    verify_overlay(initial,result)
    return result


def verify_overlay(sealed, candidate):
    expect(set(sealed)==set(candidate)==set(SPECS),"wrong overlay map set")
    for mid,(eid,edge,origin,required_facing,dest,arrival,facing) in SPECS.items():
        expect(SPECS[dest][2]==arrival and SPECS[dest][4]==mid and SPECS[dest][5]==origin,
               "return does not use the same approaches")
        dx=0 if required_facing==8 else -1
        dy=-1 if required_facing==8 else 0
        expect((origin[0]+dx,origin[1]+dy)==edge,"player cannot face the intended mouth")
        old,new=loads(sealed[mid]),loads(candidate[mid])
        events=new.attrs.pop("@events")
        expect(old.attrs.pop("@events")=={} and old==new,"geometry, collision or base properties changed")
        expect(set(events)=={eid},"unexpected action on another boundary")
        actor=events[eid].attrs
        expect(actor["@id"]==eid and actor["@name"]==b"ALOLA_SEAWARD_QA_ACTION_ONLY" and
               (actor["@x"],actor["@y"])==edge and len(actor["@pages"])==1,"wrong opening witness")
        p=actor["@pages"][0].attrs
        expect(p["@trigger"]==0 and p["@through"] is False,"crossing must require Action")
        cmds=[(c.attrs["@code"],c.attrs["@indent"],c.attrs["@parameters"]) for c in p["@list"]]
        expect(cmds==[(201,0,[0,dest,*arrival,facing,0]),(0,0,[])],"non-reciprocal or extra transfer")
    return {"source_maps":[MEADOW,CAVE],"checked_actions":2,"lower_cave_open":False,
            "native":False,"integrated":False,"maps_written":0}


if __name__=="__main__":
    original=sealed_maps()
    print(json.dumps(verify_overlay(original,build_overlay(original)),sort_keys=True))
