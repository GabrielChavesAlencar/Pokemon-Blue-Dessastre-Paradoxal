"""Read-only Castle reservation and event separation. Does not install maps or encounters."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
MAPS={"elite_four":4022,"pokemon_league":4045,"ns_castle":4040}

def main():
    data=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    for key,mid in MAPS.items():
        row=data["unova:bw:"+key]
        if (row["id"],row["owner"],row["state"])!=(mid,"unova","reserved"):
            raise SystemExit("unexpected UN09 reservation: "+key)
    expected=("RESHIRAM","ZEKROM")
    print("UNOVA_UN09_CASTLE_BW1_PREFLIGHT_REFERENCES_ONLY",json.dumps({
        "map_references":MAPS,"legal_first_choices":expected,"castle_reserved":True,
        "castle_mounted":False,"portal_active":False,"encounter_active":False,
        "return_or_kyurem_active":False,"engine_tested":False,"campaign_active":False,
        "published":False},sort_keys=True))

if __name__=="__main__":
    main()
