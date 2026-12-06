"""Read-only audit of four already-authored Galar maps. No door, graph, event, save or map is written."""
from hashlib import sha256
import json

import galar_route03 as r3
import galar_mine01 as mine
import galar_route04 as r4
import galar_turffield as turf
from galar_postwick_pilot import HERE, check, dry_cells, loads, reachable
from galar_rolling_fields import road_distance

MARKER = "MAPID_GALAR_B03_SEALED_TOPOLOGY_SOURCE_OK"
PLAN = json.loads("{\"schema\":\"blue-mapid-galar-b03-detached-topology-audit-v1\",\"diagnostic_only\":true,\"production_edges\":0,\"allocated_ids\":0,\"maps\":[{\"id\":7013,\"slot\":1,\"sha\":\"e68b36d9451a30fffe6211906054e76cc9135891c50adc0ddd17188e40b82977\",\"run\":47490353171},{\"id\":7026,\"slot\":6,\"sha\":\"928e2108a2c315d27126041067ea5e8a7e2691bcaac89a5d9eaa75b4d035bfb5\",\"run\":47491088630},{\"id\":7014,\"slot\":1,\"sha\":\"811be58d9ca19620260fc21be7f13d2968a368f77fe754f87db4c0b63cf094c1\",\"run\":47491470341},{\"id\":7003,\"slot\":1,\"sha\":\"7976c21222b86e7aae98f6daf57f03cc8fbb56c18ee50501a001b8efb81bd048\",\"run\":47491990160}],\"interfaces\":[{\"label\":\"r03_mine_main\",\"kind\":\"sealed_cave_transition\",\"endpoints\":[{\"map\":7013,\"stand\":[19,1],\"cap\":[19,0],\"face\":\"north\",\"name\":\"mine\"},{\"map\":7026,\"stand\":[37,40],\"cap\":[37,41],\"face\":\"south\",\"name\":\"route_3\"}]},{\"label\":\"mine_r04\",\"kind\":\"sealed_cave_transition\",\"endpoints\":[{\"map\":7026,\"stand\":[37,1],\"cap\":[37,0],\"face\":\"north\",\"name\":\"route_4\"},{\"map\":7014,\"stand\":[35,34],\"cap\":[35,35],\"face\":\"south\",\"name\":\"mine\"}]},{\"label\":\"r04_turffield\",\"kind\":\"sealed_outside_boundary\",\"endpoints\":[{\"map\":7014,\"stand\":[25,1],\"cap\":[25,0],\"face\":\"north\",\"name\":\"turffield\"},{\"map\":7003,\"stand\":[36,42],\"cap\":[36,43],\"face\":\"south\",\"name\":\"route_4\"}]},{\"label\":\"mine_r03_cliff\",\"kind\":\"sealed_cave_auxiliary_transition\",\"endpoints\":[{\"map\":7026,\"stand\":[10,40],\"cap\":[10,41],\"face\":\"south\",\"name\":\"route_3_cliff\"},{\"map\":7013,\"stand\":[8,10],\"cap\":[8,9],\"face\":\"north\",\"name\":\"cliff\"}]}],\"guards\":{\"R03_from_Motostoke\":[\"B02_local_opening_ceremony\",\"Hop_victory_at_Motostoke_west_gate\"],\"Mine_to_R04\":[\"local_Bede_victory_not_proximity\",\"return_to_mine_without_repeat_after_valid_receipt\"],\"R04_to_Turffield\":[\"owned_Milo_Wooloo_arrival_sequence\",\"Hop_greeting_after_entering_Turffield\"],\"Turffield_stadium\":[\"local_Sonia_Yamper_hilltop_story_receipt\",\"separately_reserved_authentic_interior\"],\"Turffield_to_R05\":[\"local_Milo_defeat_and_Gym_story_completion\"],\"R03_cliff\":[\"only_via_first_mine_side_mouth\",\"no_path_to_route_main_or_plant\",\"no_reward_added_here\"]}}")
MODULES = {m.MID:m for m in (r3,mine,r4,turf)}
FILES = {
    7013:("galar_route03_layout.json","galar_route02_source_roles.json"),
    7026:("galar_mine01_layout.json","galar_mine01_source_roles.json"),
    7014:("galar_route04_layout.json","galar_route02_source_roles.json"),
    7003:("galar_turffield_layout.json","galar_turffield_source_roles.json"),
}
FACING = {"north":(0,-1),"south":(0,1)}


def read(name):
    return json.loads((HERE/name).read_bytes())


def read_candidates():
    return {i:(read(paths[0]),read(paths[1])["roles"]) for i,paths in FILES.items()}


def roles_for(cells,roles):
    used=set(cells)-{0}
    check(all(str(tile) in roles for tile in used),"missing authenticated Kanto source tile role")
    p,pri,tags=([0]*(max(used)+1) for _ in range(3))
    for tile in used:
        p[tile],pri[tile],tags[tile]=roles[str(tile)]
    return p,pri,tags


def audited_map(mid,pin,doc,roles):
    mod=MODULES[mid]
    cells,by=mod.geometry(doc)
    p,pri,tags=roles_for(cells,roles)
    if mid==7013:
        mod.actual_passage(cells,by,p,pri,tags)
        raw=mod.wrap_map(cells,pin["slot"])
    else:
        if mid==7026:
            mod.verify_roles(cells,by,p,pri,tags)
        elif mid==7014:
            mod.passage(cells,by,p,pri,tags)
        else:
            mod.verify_palette(cells,by,p,pri,tags)
        raw=mod.serialize(cells,pin["slot"])
    check(sha256(raw).hexdigest()==pin["sha"],f"serialized source no longer equals green candidate {mid}")
    runtime=loads(raw)
    check(runtime.attrs["@events"]=={} and runtime.attrs["@encounter_list"]==[],
          f"candidate unexpectedly has executable events or encounters {mid}")
    return set(dry_cells(*mod.SIZE,cells,p)),by


def verify_interface(item,walk):
    a,b=item["endpoints"]
    check(a["map"]!=b["map"] and {a["face"],b["face"]}==set(FACING),"door sides must oppose each other")
    if item["kind"]=="sealed_outside_boundary":
        check(a["map"]!=7026 and b["map"]!=7026,"Caves cannot be a regular outside seam")
    else:
        check(7026 in (a["map"],b["map"]),"cave transition lacks actual cave side")
    for side in a,b:
        mid=side["map"]
        x,y=side["stand"]
        dx,dy=FACING[side["face"]]
        cap=(x+dx,y+dy)
        retreat=(x-dx,y-dy)
        dry=walk[mid]
        w,h=MODULES[mid].SIZE
        check(tuple(side["cap"])==tuple(MODULES[mid].SEALED[side["name"]])==cap and
              0<=cap[0]<w and 0<=cap[1]<h and (x,y) in dry and retreat in dry and cap not in dry,
              f"unsealed, reversed, or occupied threshold: {mid} {side['name']}")


def report(plan,fixture,registry,candidate):
    check(plan==PLAN,"scope, source pin, activation or guard contract differs")
    check(set(fixture)==set(MODULES),"wrong candidate set")
    r3.validate_ids(registry,candidate)
    mine.validate_ids(registry,candidate)
    r4.validate_ids(registry,candidate)
    turf.validate_ids(registry,candidate)
    walk,by={},{}
    for p in plan["maps"]:
        mid=p["id"]
        walk[mid],by[mid]=audited_map(mid,p,*fixture[mid])
    used_stands=set()
    for item in plan["interfaces"]:
        verify_interface(item,walk)
        for side in item["endpoints"]:
            pose=(side["map"],*side["stand"])
            check(pose not in used_stands,"one stand was assigned to multiple mouths")
            used_stands.add(pose)

    public=r3.MARKS["motostoke"]
    r3_n=tuple(r3.MARKS["mine"])
    cliff=reachable((8,10),walk[7013])
    check(len(cliff)==43 and not cliff & reachable(tuple(public),walk[7013]) and
          (8,13) in cliff and not (8,9) in walk[7013],"R03 cliff was fused with its main entrance")
    m_s,m_n,m_cliff=(tuple(mine.MARKS[s]) for s in ("route_3","route_4","route_3_cliff"))
    r4_s,r4_n=(tuple(r4.MARKS[s]) for s in ("mine","turffield"))
    t_s,t_view,t_gym=(tuple(turf.MARKS[s]) for s in ("route_4","western_viewpoint","stadium"))
    m_bede=tuple(mine.MARKS["north_battle_approach"])
    r4_milo=tuple(r4.MARKS["milo_wooloo_approach"])
    lengths={
        "R03_road":road_distance(tuple(public),r3_n,by[7013]["P"]|by[7013]["Q"]),
        "Mine_main":road_distance(m_s,m_n,walk[7026]),
        "Mine_cliff_branch":road_distance(m_s,m_cliff,walk[7026]),
        "R04_road":road_distance(r4_s,r4_n,by[7014]["P"]),
        "Turffield_west_view":road_distance(t_s,t_view,by[7003]["P"]|by[7003]["X"]),
        "Turffield_stadium_plaza":road_distance(t_s,t_gym,by[7003]["P"]|by[7003]["X"]),
    }
    gaps={
        "Mine_north_avoiding_one_Bede_tile":road_distance(m_s,m_n,walk[7026]-{m_bede}),
        "R04_north_avoiding_one_Milo_tile":road_distance(r4_s,r4_n,by[7014]["P"]-{r4_milo}),
        "Turffield_plaza_avoiding_Sonia_view":road_distance(t_s,t_gym,(by[7003]["P"]|by[7003]["X"])-{t_view}),
    }
    check(lengths=={"R03_road":64,"Mine_main":47,"Mine_cliff_branch":41,
                    "R04_road":43,"Turffield_west_view":49,"Turffield_stadium_plaza":28},
          "an authored route distance changed")
    return {"marker":MARKER,"audited_maps":list(walk),"paired_interfaces":len(plan["interfaces"]),
            "sealed_sides":len(used_stands),"isolated_cliff_cells":len(cliff),
            "contiguous_internals_only":lengths,"narrative_guards_required_by_bypass":gaps,
            "production_links":0,"game_files_written":0,"native":False,"integrated":False,
            "guards_implemented":False,"new_reservations":0}


if __name__=="__main__":
    print(json.dumps(report(read("galar_b03_sealed_topology.json"),read_candidates(),
                            read("extended_registry.json"),read("galar_lab_candidate.json")),indent=2))
