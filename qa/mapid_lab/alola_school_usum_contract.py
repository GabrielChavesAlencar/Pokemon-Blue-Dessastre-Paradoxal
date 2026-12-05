"""An isolated AL01ac source contract: no hooks, transitions or live battles."""
import json
from pathlib import Path

from alola_iki_stage import HERE,need
from registry import parse,validate

EARLY=frozenset(("hiromi","joey","mia"))
REQUIRED=EARLY|{"joseph"}
COUNTER={"ROWLET":"LITTEN","LITTEN":"POPPLIO","POPPLIO":"ROWLET"}
USUM_ROSTERS={
    "hiromi":("outer_walk","BONSLY",0,7,None),
    "joey":("fenced_lawn","GRIMER",1,7,None),
    "mia":("west_classroom_1f","METAPOD",0,7,"ORANBERRY"),
    "joseph":("outdoor_court","EKANS",0,8,None),
}
COLUMNS=("loc","species","form","level","item")


def read_plan():
    doc=json.loads((HERE/"alola_school_usum_contract.json").read_text(encoding="utf8"))
    reg=parse((HERE/"extended_registry.json").read_bytes())
    school=json.loads((HERE/"alola_trainers_school_layout.json").read_text(encoding="utf8"))
    need(validate(reg)[6030]=="alola:usum:trainers_school" and school["enabled_events"]==0 and
         school["ports"]["school_door"]=={"key":"internal:pending_trainers_school","enabled":False},
         "exterior ownership or existing seal changed")
    return validate_plan(doc)


def validate_plan(doc):
    need(type(doc) is dict and set(doc)==
         {"schema","edition","school_exterior_id","interior_id","integration","required_pre_joseph",
          "students","teacher","door_roles","rewards_enabled"} and
         (doc["schema"],doc["edition"],doc["school_exterior_id"],doc["interior_id"])==(1,"USUM",6030,None)
         and doc["integration"] is False and doc["rewards_enabled"] is False,
         "USUM outside-only identity; no map or runtime activation")
    need(type(doc["required_pre_joseph"]) is list and set(doc["required_pre_joseph"])==EARLY and
         len(doc["required_pre_joseph"])==3 and set(doc["students"])==REQUIRED,
         "exactly three predecessors before Joseph")
    for k,roster in USUM_ROSTERS.items():
        found=doc["students"][k]
        need(set(found)==set(COLUMNS) and tuple(found[x] for x in COLUMNS)==roster,
             "wrong USUM roster, location or held item: "+k)
    need(doc["teacher"]=={"loc":"stairs_2f","level":10,"local_starter_counter":COUNTER},
         "Emily must select the original counter, not Sun/Moon's fixed team")
    need(doc["door_roles"]=={"side":"initial_classroom_path","front":"after_all_four_to_2f"},
         "front, side and classroom approaches are distinct")
    return doc


def preview(doc,local_owned,original_starter,wins):
    """Reference-only eligibility; never infers identity from party, current type or Dex."""
    validate_plan(doc)
    none={"joseph":False,"emily":None}
    if local_owned is not True or type(original_starter) is not str or original_starter not in COUNTER or not isinstance(wins,frozenset):
        return none
    if not wins<=REQUIRED or ("joseph" in wins and not EARLY<=wins):
        return none
    if wins==REQUIRED:
        return {"joseph":False,"emily":(doc["teacher"]["local_starter_counter"][original_starter],10)}
    return {"joseph":EARLY<=wins,"emily":None}


if __name__=="__main__":
    doc=read_plan()
    print("MAPID_ALOLA_AL01AC_SCHOOL_USUM_SOURCE_CONTRACT_OK",
          json.dumps({"four_student_rosters":len(doc["students"]),"emily_counter_variants":len(COUNTER),
                      "live_events":False,"front_door_open":False,"interior_id":None},sort_keys=True))
