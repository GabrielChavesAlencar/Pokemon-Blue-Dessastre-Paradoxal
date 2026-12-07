"""Inventory White postgame refs without installing a Sage, encounter or reward."""
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
MAPS={
    "nuvema_town":4002,"dreamyard":4018,"cold_storage":4015,"chargestone_cave":4014,
    "relic_castle":4046,"route_14":4059,"route_18":4063,
    "lacunosa_town":4027,"undella_town":4071,"undella_bay":4070,"white_forest":4077,
    "abundant_shrine":4007,"ns_castle":4040
}
NAMES=("BRONIUS","GIALLO","GORM","ROOD","RYOKU","ZINZOLIN")

def main():
    registry=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    for key,mid in MAPS.items():
        row=registry["unova:bw:"+key]
        if (row["owner"],row["id"])!=("unova",mid):
            raise SystemExit("UN11 unexpected MapID: "+key)
    data=json.loads((ROOT/"data/regions/unova-g02-postgame-contracts.json").read_bytes())
    names=tuple(sorted(row["name"] for row in data["sages"]))
    if names!=NAMES or data["looker_completion"]["required_sages"]!=6 or not data["looker_completion"]["any_order"]:
        raise SystemExit("White postgame Sage inventory changed")
    print("UNOVA_UN11_WHITE_POSTGAME_PREFLIGHT_REFERENCES_ONLY",json.dumps({
        "references":MAPS,"sages":names,"white_only":True,"additional_encounters_active":False,
        "looker_active":False,"second_dragon_dependency":True,"registry_changed":False,
        "engine_tested":False,"campaign_active":False,"published":False},sort_keys=True))

if __name__=="__main__":
    main()
