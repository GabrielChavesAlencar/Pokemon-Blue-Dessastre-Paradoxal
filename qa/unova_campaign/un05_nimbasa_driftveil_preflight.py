"""Check existing UN05 topology and chapter references. No data or maps are mounted."""
from pathlib import Path
import json

from source_inventory import ROOT, require

IDS={
    "unova:bw:castelia_city":4010,"unova:bw:route_04":4049,"unova:bw:nimbasa_city":4038,
    "unova:bw:nimbasa_gym":4039,"unova:bw:route_05":4050,"unova:bw:driftveil_drawbridge":4020,
    "unova:bw:driftveil_city":4019,"unova:bw:driftveil_gym":4021,"unova:bw:cold_storage":4015,
    "unova:bw:desert_resort":4016,"unova:bw:relic_castle":4046
}
SPINE=("castelia_city","route_04","nimbasa_city","route_05","driftveil_drawbridge","driftveil_city")
FUNCTION=("nimbasa_gym","driftveil_gym","cold_storage")
OPTIONAL=("desert_resort","relic_castle")

def read(name):
    return json.loads((ROOT/Path(name)).read_bytes())

def probe():
    registry=read("qa/mapid_lab/extended_registry.json")["maps"]
    castle=registry["unova:bw:ns_castle"]
    require(castle["id"]==4040 and castle["state"]=="reserved","N Castle no longer a reservation")
    require(all("unova:bw:"+x in IDS for x in [*SPINE,*FUNCTION,*OPTIONAL]),"path references undefined")
    for key,mid in IDS.items():
        row=registry[key]
        require(row["id"]==mid and row["owner"]=="unova","different MapID owner or slot: "+key)
        require(sum(other.get("id")==mid for other in registry.values())==1,"registry collision at "+key)
    contract=read("data/regions/unova-g05-badges-specials-contract.json")
    required=[x for x in contract["badges"] if x["badge"] in ("BOLT","QUAKE")]
    require(contract["region"]=="UNOVA" and [b["index"] for b in required]==[4,5],"wrong Bolt/Quake sequence")
    out={name:IDS["unova:bw:"+name] for name in SPINE+FUNCTION+OPTIONAL}
    return {"references":out,"proposed_spine":SPINE,"gym_and_plot":FUNCTION,"secondary_detours":OPTIONAL,
            "badge_slots":[[r["badge"],r["index"]] for r in required],"new_map_ids":0,"maps_mounted":0,
            "native_tested":False,"campaign_active":False,"published":False}
if __name__=="__main__":
    print("UNOVA_UN05_RESERVED_TOPOLOGY_PREFLIGHT_ONLY",json.dumps(probe(),sort_keys=True))
