"""Check the existing BW1 UN06 references without mounting maps."""
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
CORE={"route_06":4051,"chargestone_cave":4014,"mistralton_city":4032,"route_07":4052,
      "celestial_tower":4012,"mistralton_gym":4033,"twist_mountain":4069,
      "icirrus_city":4024,"icirrus_gym":4025}
SIDE={"route_08":4053,"mistralton_cave":4031,"moor_of_icirrus":4034,"dragonspiral_tower":4017}

def main():
    reg=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    ids={**CORE,**SIDE,"ns_castle":4040}
    if len(set(ids.values()))!=len(ids) or not all(4000<=n<5000 for n in ids.values()):
        raise SystemExit("UN06 IDs must be distinct and within Unova")
    for key,mid in ids.items():
        row=reg["unova:bw:"+key]
        if (row["owner"],row["id"],row["state"])!=("unova",mid,"reserved"):
            raise SystemExit("unexpected reference: "+key)
    print("UNOVA_UN06_MISTRALTON_ICIRRUS_PREFLIGHT_REFERENCES_ONLY",json.dumps({
        "main":CORE,"references_only":SIDE,"castle_reserved":True,
        "new_ids":0,"engine_tested":False,"campaign_open":False,"published":False},sort_keys=True))
if __name__=="__main__":
    main()
