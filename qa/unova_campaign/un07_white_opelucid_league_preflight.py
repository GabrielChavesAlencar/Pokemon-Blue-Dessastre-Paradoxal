"""Read-only UN07 reference gate. It does not install maps or activate story."""
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
APPROACH={"icirrus_city":4024,"icirrus_gym":4025,"dragonspiral_tower":4017,"desert_resort":4016,"relic_castle":4046,"nacrene_city":4035,"nacrene_museum":4037,"route_08":4053,"tubeline_bridge":4068,"route_09":4054}
MAIN={"opelucid_city":4041,"opelucid_gym":4042,"route_10":4055,"victory_road":4074,"pokemon_league":4045}
NOT_ACTIVATED={"moor_of_icirrus":4034,"ns_castle":4040}

def read(rel):
    return json.loads((ROOT/rel).read_bytes())

def main():
    maps=read("qa/mapid_lab/extended_registry.json")["maps"]
    chapters={**APPROACH,**MAIN,**NOT_ACTIVATED}
    if len(set(chapters.values()))!=len(chapters) or not all(4000<=i<5000 for i in chapters.values()):
        raise SystemExit("UN07 MapIDs must be unique existing Unova references")
    for key,mid in chapters.items():
        row=maps["unova:bw:"+key]
        if (row["owner"],row["id"],row["state"])!=("unova",mid,"reserved"):
            raise SystemExit("UN07 registry mismatch: "+key)
    data=read("site/public/data/regions.json")["regions"]["UNOVA"]
    expected=["TRIO","BASIC","INSECT","BOLT","QUAKE","JET","FREEZE","LEGEND"]
    if data["milestones"]!=expected:
        raise SystemExit("native regional badge order changed")
    print("UNOVA_UN07_WHITE_OPELUCID_LEAGUE_PREFLIGHT_REFERENCES_ONLY",json.dumps({
        "approach_references":APPROACH,"main_references":MAIN,"not_activated":NOT_ACTIVATED,
        "badge_order":expected,"leader_version":"WHITE_1","opelucid_leader":"Iris",
        "new_ids":0,"engine_tested":False,"castle_active":False,"campaign_open":False,"published":False},sort_keys=True))

if __name__=="__main__":
    main()
