"""Isolated original Verdant Cavern data; no encounter or runtime binding."""
import json

from alola_iki_stage import HERE,need
from registry import parse,validate

TRACE=("den_first","den_second","team_skull","den_final","totem")
ENTRIES={
    "ULTRA_SUN":(("YUNGOOS",0,11),("YUNGOOS",0,11),("GUMSHOOS",0,11),("GUMSHOOS",0,12),("YUNGOOS",0,10)),
    "ULTRA_MOON":(("RATTATA",1,11),("RATTATA",1,11),("RATICATE",1,11),("RATICATE",1,12),("RATTATA",1,10)),
}
KEYS=("den_first","den_second","den_final","totem","ally")


def read_plan():
    reg=parse((HERE/"extended_registry.json").read_bytes())
    rows=json.loads((HERE/"alola_lab_candidate.json").read_text(encoding="utf-8"))["maps"]
    key="alola:usum:verdant_cavern"
    ref,=(r for r in rows if r["id"]==6032 or r["key"]==key)
    need(validate(reg)[6032]==key and reg["maps"][key]["state"]=="reserved" and
         (ref["id"],ref["key"],ref["state"])==(6032,key,"reference_only"),"Verdant reservation changed")
    return check(json.loads((HERE/"alola_verdant_trial_source_contract.json").read_text(encoding="utf-8")))


def check(p):
    need(type(p) is dict and set(p)==
         {"schema","reference_id","candidate_only","staged","active","trace","team_skull","variants",
          "reward_after_win","patch_scope"} and (p["schema"],p["reference_id"],p["patch_scope"])==
         (1,6032,"reference_only") and p["candidate_only"] is True and p["staged"] is False and p["active"] is False,
         "no numeric allocation or trial activation")
    need(tuple(p["trace"])==TRACE and p["team_skull"]==["DROWZEE",0,11] and p["reward_after_win"]=="NORMALIUMZ",
         "trial order, grunt or source reward changed")
    need(set(p["variants"])==set(ENTRIES),"only the two Ultra edition references")
    for version,want in ENTRIES.items():
        actual=p["variants"][version]
        need(set(actual)==set(KEYS) and tuple(tuple(actual[k]) for k in KEYS)==want,
             "version-form, den, ally or totem roster changed")
    return p


def next_reference(p,edition,wins,local_story):
    """Pure plan query, not an eligibility or item routine for the game."""
    check(p)
    if local_story is not True or type(edition) is not str or edition not in ENTRIES or type(wins) is not tuple:
        return None
    if len(wins)>len(TRACE) or wins!=TRACE[:len(wins)]:
        return None
    return TRACE[len(wins)] if len(wins)<len(TRACE) else "normalium_z_source_milestone"


if __name__=="__main__":
    p=read_plan()
    print("MAPID_ALOLA_AL01AD_VERDANT_USUM_SOURCE_CONTRACT_OK",
          json.dumps({"edition_variants":len(p["variants"]),"ordered_wins":len(TRACE),
                      "candidate_id":p["reference_id"],"active":False,"item_granted":False},sort_keys=True))
