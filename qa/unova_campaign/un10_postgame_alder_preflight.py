"""Read-only UN10 preflight: a new postgame attempt and a second dragon are distinct evidence."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
REFS={"elite_four":4022,"pokemon_league":4045,"ns_castle":4040}

def main():
    ids=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    for key,mid in REFS.items():
        m=ids["unova:bw:"+key]
        if (m["owner"],m["id"],m["state"])!=("unova",mid,"reserved"):
            raise SystemExit("unexpected UN10 reference: "+key)
    draft=json.loads((ROOT/"data/regions/unova-g03-elite-alder-rematch-contracts.json").read_bytes())
    if (draft["campaign_order"],draft["rematch_order"])!=("ANY_ORDER_FOUR_ELITE_NO_ALDER","ANY_ORDER_FOUR_ELITE_THEN_ALDER"):
        raise SystemExit("Alder and the initial Elite have conflated contracts")
    print("UNOVA_UN10_POSTGAME_ALDER_AND_RETURN_PREFLIGHT_REFERENCES_ONLY",json.dumps({
        "references":REFS,"initial_alder_active":False,"postgame_order":draft["rematch_order"],
        "same_save_and_same_attempt_required":True,"first_capture_required":True,
        "second_encounter_active":False,"engine_tested":False,"maps_mounted":0,
        "campaign_active":False,"published":False},sort_keys=True))

if __name__=="__main__":
    main()
