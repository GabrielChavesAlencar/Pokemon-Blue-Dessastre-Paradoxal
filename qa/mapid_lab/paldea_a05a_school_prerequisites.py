"""A05a research enumerator. No game-state API, map output, or progression effects."""
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
REFERENCE="paldea_a05a_school_prerequisites.json"
ROOMS={"city_south_gate","city_stair_foot","entrance_hall","homeroom_1a","staff_room",
       "cafeteria","director_office","player_dorm","schoolyard","academy_front"}
IDS={"city_south_gate":8002,"city_stair_foot":8002,"entrance_hall":8031,"academy_front":8002}
MISSING={"clavell","jacq","arven","penny","team_star_two_grunts"}
VARIANTS={"scarlet":{"professor":"sada","partner":"koraidon"},
          "violet":{"professor":"turo","partner":"miraidon"}}
EARLY=("mesagoza_south_arrival","penny_approach","first_grunt_resolved","tera_orb_once",
       "second_grunt_resolved","entrance_greeting","first_homeroom")
LATE=("director_video","dorm_rest","clavell_yard_announcement","academy_front_return",
      "academy_front_briefing","starfall_call_late","ride_intro")
BRIEFINGS=("victory_briefing","legends_briefing","starfall_call_early")
BRIEFING_ORDERS=(BRIEFINGS,BRIEFINGS[1:]+BRIEFINGS[:1])


def need(value,message):
    if not value:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def validate_sources(spec,catalog,engine):
    need(spec["schema"]=="paldea-a05a-school-requirements-v1" and spec["mode"]=="reference_only"
         and not spec["writes_game_state"] and not spec["contents_installed"],"school must remain source-only")
    need(set(spec["rooms"])==ROOMS and all(
         row=={"reserved_map_id":IDS.get(room),"physical_school_binding":False}
         for room,row in spec["rooms"].items()),"unbound school room gained a map ID or physical binding")
    seen={r["id"]:(r["key"],r["state"]) for r in catalog["maps"]}
    need(catalog["owner"]=="paldea" and len(seen)==len(catalog["maps"])==88 and
         seen.get(8002)==("paldea:sv:mesagoza","reference_only") and
         seen.get(8031)==("paldea:sv:academy","reference_only"),"unreviewed Paldea map reservation")
    need(spec["variants"]==VARIANTS,"professor video and partner must match the chosen variant")
    need(engine["regions"]["PALDEA"]["status"]=="planned","source-only inventory must be re-reviewed before promotion")
    roles=spec["roles"]
    need(all(k in roles and "candidate" not in roles[k] and "not_bound" in roles[k]["status"]
             for k in MISSING),"missing exact role was given an unreviewed actor")
    need(roles.get("cassiopeia")=={"status":"remote_anonymous_no_actor_sprite_required"},
         "early anonymous caller cannot be exposed or made a field actor")
    need(spec["local_room_selector_not_fly"] is True and spec["portals"]==
         {"north_school_link_only_a04ab_scratch":True,"east_8014_active":False,"west_8013_active":False},
         "source room readiness cannot activate Fly or an external gate")
    graph=spec["graph"]
    labels=EARLY+BRIEFINGS+LATE
    need(set(graph)==set(labels) and all(
        v["at"] in ROOMS and set(v["after"])<set(labels) and key not in v["after"]
        and all(a in roles or a in ("chosen_variant_professor","chosen_variant_partner") for a in v["roles"])
        for key,v in graph.items()),"invalid school scene graph")
    locations=("city_south_gate",)+("city_stair_foot",)*4+("entrance_hall","homeroom_1a",
                "staff_room","cafeteria","cafeteria","director_office","player_dorm","schoolyard")+("academy_front",)*4
    need(all(graph[key]["at"]==room for key,room in zip(labels,locations)) and len(labels)==len(locations),
         "scene was moved to the wrong school room or city side")
    required={EARLY[0]:set(),**{key:{prior} for prior,key in zip(EARLY,EARLY[1:])},
              "victory_briefing":{EARLY[-1]},"legends_briefing":{EARLY[-1]},
              "starfall_call_early":{"legends_briefing"},
              "director_video":set(BRIEFINGS),
              **{key:{prior} for prior,key in zip(LATE,LATE[1:])}}
    required["starfall_call_late"].add("starfall_call_early")
    need(all(set(graph[k]["after"])==v for k,v in required.items()),
         "school scene prerequisite was removed or replaced")
    locked_roles={"first_homeroom":["jacq","nemona"],"victory_briefing":["nemona","geeta"],
                  "legends_briefing":["arven"],"starfall_call_early":["cassiopeia"],
                  "director_video":["clavell","chosen_variant_professor"],
                  "clavell_yard_announcement":["clavell"],"starfall_call_late":["cassiopeia"]}
    need(all(graph[k]["roles"]==v for k,v in locked_roles.items()),"scene owner changed")
    # Both legal briefing orders must topologically complete the exact
    # sequence; this is reference validation, never a player-state updater.
    need(all(complete_order(EARLY+b+LATE,graph) for b in BRIEFING_ORDERS),
         "the reference graph cannot represent both original briefing orders")


def complete_order(sequence,graph):
    """True only for complete research traces. Does not open gates or grant anything."""
    order=tuple(sequence)
    if order not in tuple(EARLY+briefing+LATE for briefing in BRIEFING_ORDERS):
        return False
    seen=set()
    for step in order:
        if not set(graph[step]["after"])<=seen:
            return False
        seen.add(step)
    return True
