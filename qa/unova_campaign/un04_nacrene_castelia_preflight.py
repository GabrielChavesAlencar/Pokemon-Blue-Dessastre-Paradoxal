"""UN04 independent source preflight. Reservations and route proposal; no mount or unlock."""
from collections import deque
import json

from source_inventory import ROOT, REGISTRY, require, source_json

IDS={
    "striaton":("striaton_city",4066),
    "route3":("route_03",4048),
    "wellspring":("wellspring_cave",4076),
    "nacrene":("nacrene_city",4035),
    "museum":("nacrene_museum",4037),
    "gym2":("nacrene_gym",4036),
    "pinwheel":("pinwheel_forest",4044),
    "skyarrow":("skyarrow_bridge",4065),
    "castelia":("castelia_city",4010),
    "gym3":("castelia_gym",4011),
}
# Walking layout is a proposal, not sourced geometries or gates.
# The museum and gym are linked spaces of one story building.
SPINE=("striaton","route3","nacrene","pinwheel","skyarrow","castelia")
BRANCHES=(("route3","wellspring"),("nacrene","museum"),("museum","gym2"),("castelia","gym3"))
ROLE={"museum":"Lenora's story and museum service","gym2":"BASIC challenge","gym3":"INSECT challenge"}
EVENT_PINS={
    "UNOVA_G033_CH02_CHEREN":("UNOVA_CH02_STRIATON","UNOVA_ROUTE_03"),
    "UNOVA_G033_CH03_PLASMA_GRUNT":("UNOVA_CH03_NACRENE","UNOVA_PINWHEEL_FOREST"),
    "UNOVA_G033_CH04_PLASMA_GRUNT":("UNOVA_CH04_CASTELIA","UNOVA_CASTELIA_CITY"),
}
GYM_PINS={
    "UNOVA_G02_GYM_02":("BASIC","UNOVA_NACRENE_CITY","UNOVA_NACRENE_GYM"),
    "UNOVA_G02_GYM_03":("INSECT","UNOVA_CASTELIA_CITY","UNOVA_CASTELIA_GYM"),
}


def read(path):
    return source_json((ROOT/path).read_bytes())


def prove():
    index=read(REGISTRY)["maps"]
    used={n for _,n in IDS.values()}
    require(len(used)==len(IDS) and 4040 not in used and 4078 not in used,"reserved or QA-only ID reused")
    for key,n in IDS.values():
        row=index["unova:bw:"+key]
        require(row["id"]==n and row["owner"]=="unova" and row["state"]=="reserved"
                and sum(v["id"]==n for v in index.values())==1,"UN04 existing reservation differs")
    require(index["unova:bw:ns_castle"]["id"]==4040 and index["unova:bw:ns_castle"]["state"]=="reserved",
            "Castle moved during UN04 preflight")
    base="data/regions/unova-"
    contexts={key:read(base+name+".json") for key,name in
              (("g01","g01-chapter-transitions"),("g02","g02-gym-story-contracts"),("g03","g03-rivals-plasma-story-contracts"))}
    require(all(x["region"]=="UNOVA" and x["campaign"]=="WHITE_BW" for x in contexts.values()),
            "must not use BW2 or another region")
    events={x["id"]:x for x in contexts["g03"]["encounters"]}
    for eid, (chapter,area) in EVENT_PINS.items():
        row=events[eid]
        require((row["chapter_key"],row["reference_area_key"])==(chapter,area) and
                row["trainer_pbs_id"] is None and row["native_event_id"] is None and row["native_map_id"] is None,
                "a symbolic encounter changed location or was mounted")
    gyms={g["id"]:g for g in contexts["g02"]["gyms"]}
    for key, want in GYM_PINS.items():
        g=gyms[key]
        require((g["badge"],g["city_area_key"],g["gym_area_key"])==want,"Lenora/Burgh local badge mismatch")
    transitions={g["id"]:g for g in contexts["g01"]["transitions"]}
    for key,src,dst,mission in (
      ("UNOVA_G01_ADVANCE_CH03","UNOVA_CH02_STRIATON","UNOVA_CH03_NACRENE","UNOVA_MISSION_CH02_FIRST_GYM"),
      ("UNOVA_G01_ADVANCE_CH04","UNOVA_CH03_NACRENE","UNOVA_CH04_CASTELIA","UNOVA_MISSION_CH03_SECOND_GYM")):
        step=transitions[key]
        require((step["from"],step["to"],step["required_mission_key"])==(src,dst,mission)
                and not step["required_u07_flags"],"UN04 must not modify the shared chapter gate")
    edges=tuple(zip(SPINE,SPINE[1:]))+BRANCHES
    ports={item:set() for item in IDS}
    for a,b in edges:
        require(a!=b and b not in ports[a],"duplicate or self-linked route")
        ports[a].add(b)
        ports[b].add(a)
    def reachable(start):
        q=deque([start])
        seen={start}
        while q:
            for nxt in ports[q.popleft()]:
                if nxt not in seen:
                    seen.add(nxt)
                    q.append(nxt)
        return seen
    require(all(reachable(a)==set(IDS) for a in IDS),"route plan lacks a return")
    require(len(edges)==len(IDS)-1 and all(n in ROLE for n in ("museum","gym2","gym3")),
            "proposal introduced an unaccounted shortcut or interior")
    return {"reserved_read_only":{k:n for k,(_,n) in IDS.items()},
            "proposed_links_in_both_directions":edges,"contract_events":EVENT_PINS,
            "gym_sources_to_find":["Lenora: BW1","Burgh: BW1"],
            "route3_plasma_chapter_order_needs_source":True,
            "new_map_ids":0,"mounted_maps":0,"native_tested":False,"can_start_campaign_phase":False}


if __name__=="__main__":
    print("UNOVA_UN04_RESERVED_TOPOLOGY_PREFLIGHT_ONLY",json.dumps(prove(),sort_keys=True))
