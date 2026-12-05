"""BW1 official-guide battle observations; not donor, PBS or native runtime."""
from pathlib import Path
import json
from source_inventory import require
from un03_striaton_story_preflight import LEADERS, audit as audit_story

PATH=Path(__file__).with_suffix(".json")
WEAK={"SNIVY":"OSHAWOTT","TEPIG":"SNIVY","OSHAWOTT":"TEPIG"}
STRONG={"SNIVY":"TEPIG","TEPIG":"OSHAWOTT","OSHAWOTT":"SNIVY"}
ACE={"CHILI":("PANSEAR","INCINERATE"),"CRESS":("PANPOUR","WATERGUN"),"CILAN":("PANSAGE","VINEWHIP")}
LIMITS={"full_movesets","battle_data_pins","asset_rights","runtime_events","public_campaign_integration"}

def audit_guide(doc=None):
    if doc is None:
        doc=json.loads(PATH.read_text(encoding="utf-8"))
    require(set(doc)=={"version","basis","native_ready","first_gym","route2_bianca","school_cheren","unresolved"}
            and doc["version"]=="BW1_WHITE" and doc["basis"]=="official_guide_observed_roster_not_pbs"
            and doc["native_ready"] is False and set(doc["unresolved"])==LIMITS,
            "guide facts cannot be promoted to a native battle or another game")
    gym,bianca,cheren=(doc[k] for k in ("first_gym","route2_bianca","school_cheren"))
    require(gym=={"route":"STRIATON_GYM","guide_page":70,
                 "by_starter":{s:{"opponent":l,"ace":ACE[l][0],"highlight":ACE[l][1]} for s,l in LEADERS.items()},
                 "lead":{"species":"LILLIPUP","level":12,"highlight":"WORKUP"},"ace_level":14},
            "BW1 gym observations or highlighted move changed")
    require(bianca=={"route":"UNOVA_ROUTE_02","guide_page":67,"lead":{"species":"LILLIPUP","level":6},
                    "partner_level":7,"partner_by_starter":WEAK},"BW1 Route 2 Bianca differs from guide")
    require(cheren=={"route":"STRIATON_TRAINERS_SCHOOL","guide_page":69,"partner_level":8,
                    "partner_by_starter":STRONG,"other":{"species":"PURRLOIN","level":8}},
            "BW1 school Cheren cannot substitute for Route 3")
    story=audit_story()
    require(story["cherens_planned_reference"]=="UNOVA_ROUTE_03" and not story["can_open_UN03"],
            "school reference may neither move the planned rival nor open UN03")
    return {"bw1_guide":{"page_routes":[67,69,70],"encounter_variants":9,
                         "gym_highlighted_moves":4,"full_movesets_verified":False},
            "route_3_cheren_unmodified":True,"native_tested":False,"can_install":False}

if __name__=="__main__":
    print("UNOVA_UN03_BW1_GUIDE_ROSTER_OBSERVATIONS_ONLY",json.dumps(audit_guide(),sort_keys=True))
