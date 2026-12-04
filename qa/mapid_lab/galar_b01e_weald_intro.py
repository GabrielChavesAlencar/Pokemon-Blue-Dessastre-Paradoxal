"""Only replay typed source observations in synthetic tests; never mounts a map."""
import json
from pathlib import Path
import galar_b01d_terrain as owned

HERE = Path(__file__).resolve().parent
SPEC_PATH = HERE/"galar_b01e_weald_intro.json"
PREFIX = ("starter_received_once","hop_first_battle_resolved","wooloo_gate_story_seen")
BEATS = (
    ("entry_at_east",7022,None),("grass_initial",7022,("SKWOVET",2)),
    ("cross_bridge",7022,None),("grass_past_bridge",7022,("ROOKIDEE",2)),
    ("first_cry",7022,None),("grass_later",7022,("SKWOVET",3)),
    ("second_cry",7022,None),("fog_apparition",7022,None),
    ("leon_rescue",7022,None),("postwick_return",7000,None),
)
APPROACH = {"east_entry":[33,17],"bridge":[19,16],"west_bank":[17,16],
            "north_bend":[8,11],"fog_boundary":[7,1],"sealed_depth":[7,0]}
NEXT = "b01e_intro_complete_source_fixture_only"


def spec():
    return json.loads(SPEC_PATH.read_bytes())


def read_only_check(doc):
    expect = {
        "schema":"blue-mapid-galar-b01e-weald-intro-v1","local_only":True,
        "active_events":0,"active_warps":0,"ids":{"postwick":7000,"weald":7022},
        "gates":{"choreography_pending":True,"altar_open":False,"capturable_hero":False},
        "preconditions":list(PREFIX),"verified_approaches":APPROACH,
        "encounters":[dict(key=k,species=s,level=l) for k,_,e in BEATS
                      if e is not None for s,l in [e]],
        "phases":[k for k,_,_ in BEATS],
        "fog":{"visual":"unassigned","outcome":"story_only","source_turns":3,
               "reward":False,"binds_variant":False},
        "leave":{"dest":"postwick","needs_leon_rescue":True,"opens_route_2":False},
    }
    if doc != expect or type(doc["active_events"]) is not int or type(doc["active_warps"]) is not int:
        raise ValueError("unsigned intro state, rewritten route or an event was activated")
    owned.validate_ids(owned.read_doc("extended_registry.json"),owned.read_doc("galar_lab_candidate.json"))
    shapes = owned.geometry(owned.read_doc("galar_b01d_terrain_layouts.json"))
    _,_,_,trail,_,walls = shapes["weald"]
    depth = tuple(APPROACH["sealed_depth"])
    approaches = {tuple(xy) for name,xy in APPROACH.items() if name != "sealed_depth"}
    if not approaches <= trail or depth not in walls:
        raise ValueError("source proposal moved off the authenticated terrain")
    return len(BEATS)


def fixture_trace(requirements,observed):
    """All rows are synthetic witnesses, not native event IDs or accepted real receipts."""
    if tuple(requirements) != PREFIX or len(observed) != len(BEATS):
        return None
    for item,(beat,mid,encounter) in zip(observed,BEATS,strict=True):
        expected = {"beat":beat,"map_id":mid,"source":"test_fixture"}
        if encounter:
            expected.update(species=encounter[0],level=encounter[1])
        if beat == "fog_apparition":
            expected.update(turns=3, reward=False, successful_capture=False, discharged_by="fog")
        if item != expected:
            return None
    return NEXT
