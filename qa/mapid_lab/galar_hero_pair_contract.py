"""Non-runtime Galar pair contract. No engine, capture, receipt writing or save module."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ORIGINAL_RESERVATIONS = {
    "altar": (7022,"galar:swsh:slumbering_weald","future_deep_altar_not_b01d"),
    "summit": (7035,"galar:swsh:energy_plant","future_local_summit_not_city"),
    "championship": (7036,"galar:swsh:wyndon_stadium","real_leon_final"),
}
VARIANTS = {"sword": {"first":"ZACIAN","second":"ZAMAZENTA"},
            "shield": {"first":"ZAMAZENTA","second":"ZACIAN"}}
SLOTS = {"campaign":{"key":"galar.heroes.campaign","site":"summit","gate":"b10_darkest_day_completed"},
         "post_league":{"key":"galar.heroes.post_league","site":"summit","gate":"x01_return_after_local_leon_final"}}
PROOF = {"region":"galar","battle":"wyndon_final_leon","map_identity":"galar:swsh:wyndon_stadium",
         "result":"win","title":"galar_champion"}


def read(name):
    return json.loads((HERE/name).read_bytes())


def verify(doc,registry,candidate):
    expected = {
        "schema":"blue-mapid-galar-hero-pair-detached-v1", "publication":False,
        "active_encounters":0, "linked_registries":"read_only","new_ids":0,
        "choice":{"at":"before_first_summit_opportunity","locked_after_confirmation":True},
        "source":{"campaign_choice":"blue_adaptation","original_capture_after_leon":True,
                  "common_location":"energy_plant_summit","on_site":True},
        "identities": {spot:{"id":mid,"key":key,"scope":scope}
                       for spot,(mid,key,scope) in ORIGINAL_RESERVATIONS.items()},
        "variants":VARIANTS, "slots":SLOTS,
    }
    if doc != expected or doc["publication"] is not False or (
        type(doc["active_encounters"]) is not int or type(doc["new_ids"]) is not int
    ):
        raise ValueError("unreviewed plan, access gate or legendary encounter activation")
    for mid,key,_ in ORIGINAL_RESERVATIONS.values():
        row = registry["maps"].get(key,{})
        c = [r for r in candidate["maps"] if r.get("id") == mid or r.get("key") == key]
        if (row.get("owner"),row.get("id"),row.get("state")) != ("galar",mid,"reserved") or (
            [k for k,r in registry["maps"].items() if r.get("id") == mid] != [key]
        ) or len(c) != 1 or (c[0].get("id"),c[0].get("key"),c[0].get("state")) != (mid,key,"reference_only"):
            raise ValueError("site identity is not exclusively reserved for Galar: "+key)
    return 2


def fixture_opportunity(variant,slot,*,site=None,darkest_day=False,local_final=None,
                        epilogue_return=False,completed=frozenset()):
    """Evaluate only synthetic design examples; real project receipts remain unimplemented."""
    if variant not in VARIANTS or slot not in SLOTS or site != "energy_plant_summit" or darkest_day is not True:
        return None
    slot_key = SLOTS[slot]["key"]
    if slot_key in completed:
        return None
    if slot == "campaign":
        return VARIANTS[variant]["first"]
    if (frozenset(completed) != {SLOTS["campaign"]["key"]} or
        local_final != PROOF or epilogue_return is not True):
        return None
    return VARIANTS[variant]["second"]
