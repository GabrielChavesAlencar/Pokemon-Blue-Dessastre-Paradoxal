"""Read-only White/BW1 refs for the first Elite attempt; no Champion or Castle installed."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
REFS={"pokemon_league":4045,"elite_four":4022,"ns_castle":4040}

def main():
    rows=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    for key,mid in REFS.items():
        row=rows["unova:bw:"+key]
        if (row["owner"],row["id"],row["state"])!=("unova",mid,"reserved"):
            raise SystemExit("UN08 registry mismatch: "+key)
    badges=json.loads((ROOT/"site/public/data/regions.json").read_bytes())["regions"]["UNOVA"]["milestones"]
    if len(badges)!=8 or badges[-1]!="LEGEND":
        raise SystemExit("Wrong Unova regional badge list")
    print("UNOVA_UN08_WHITE_FIRST_ELITE_PREFLIGHT_REFERENCES_ONLY",json.dumps({
        "references":REFS,"members":["shauntal","grimsley","caitlin","marshal"],
        "champion_battle":False,"castle_active":False,"maps_mounted":0,"new_map_ids":0,
        "engine_tested":False,"campaign_active":False,"published":False},sort_keys=True))

if __name__=="__main__":
    main()
