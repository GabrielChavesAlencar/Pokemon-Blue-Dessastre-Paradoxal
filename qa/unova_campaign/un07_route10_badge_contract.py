"""Confirm UN07 badge check order without teleporting or unlocking Victory Road."""
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
EXPECTED=("TRIO","BASIC","INSECT","BOLT","QUAKE","JET","FREEZE","LEGEND")

def main():
    data=json.loads((ROOT/"data/regions/unova-g05-badges-specials-contract.json").read_bytes())
    assert data["region"]=="UNOVA"
    rows=tuple((r["index"],r["badge"]) for r in data["badges"])
    assert rows==tuple(enumerate(EXPECTED,1))
    regions=json.loads((ROOT/"site/public/data/regions.json").read_bytes())["regions"]
    assert tuple(regions["UNOVA"]["milestones"])==EXPECTED
    maps=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    for slug,id in (("route_10",4055),("victory_road",4074),("pokemon_league",4045),("ns_castle",4040)):
        spec=maps["unova:bw:"+slug]
        assert (spec["id"],spec["state"],spec["owner"])==(id,"reserved","unova")
    print("UNOVA_UN07_ROUTE10_BADGE_ORDER_SOURCE_ONLY",json.dumps({
        "order":list(EXPECTED),"badge_gates_installed":0,"map_reference":4055,
        "victory_road_open":False,"engine_tested":False,"campaign_active":False,"castle_active":False,
        "published":False},sort_keys=True))

if __name__=="__main__":
    main()
