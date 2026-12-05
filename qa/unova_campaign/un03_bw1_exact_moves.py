"""Exact early BW1 roster evidence only. No PBS writes or native events."""
import json
from pathlib import Path
from source_inventory import require
from un03_bw1_guide_rosters import audit_guide, PATH as GUIDE

PATH = Path(__file__).with_suffix(".json")
STARTERS = ("SNIVY", "TEPIG", "OSHAWOTT")

def audit(doc=None):
    if doc is None:
        doc = json.loads(PATH.read_bytes())
    guide = json.loads(GUIDE.read_bytes())
    audit_guide(guide)
    require(doc["version"] == "BW1_WHITE" and doc["native_ready"] is False and
            "black_white.js" in doc["source_a"] and "bw_vanilla_data.js" in doc["source_b"],
            "wrong BW1 scope")
    rows = {(e["battle"], e["starter"]): e for e in doc["rows"]}
    require(len(doc["rows"]) == len(rows) == 9, "incomplete or duplicate BW1 variants")
    lead_moves = {"SNIVY":["TACKLE","LEER","VINEWHIP"],"TEPIG":["TACKLE","TAILWHIP","EMBER"],
                  "OSHAWOTT":["TACKLE","TAILWHIP","WATERGUN"]}
    def mon(species, level, moves, held=None):
        return {"species":species,"level":level,"moves":moves,"held_item":held}
    gym_ids = {"CHILI":11,"CILAN":12,"CRESS":13}
    def match(e, n, actor, items, party):
        require(e["source_trainer_id"] == n and e["actor"] == actor and
                e["trainer_items"] == items and e["party"] == party,
                "BW1 trainer ID, items or occupied moves differ from pinned source: "+str(n))
    for i, starter in enumerate(STARTERS):
        g = guide["first_gym"]["by_starter"][starter]
        match(rows.get(("GYM_1",starter),{}),gym_ids[g["opponent"]],g["opponent"],["POTION"],
              [mon("LILLIPUP",12,["BITE","WORKUP"]),mon(g["ace"],14,[g["highlight"],"WORKUP"])])
        s = guide["school_cheren"]["partner_by_starter"][starter]
        match(rows.get(("CHEREN_SCHOOL",starter),{}),287+i,"CHEREN",[],
              [mon(s,8,lead_moves[s],"ORANBERRY"),mon("PURRLOIN",8,["SCRATCH","GROWL","ASSIST"])])
        s = guide["route2_bianca"]["partner_by_starter"][starter]
        match(rows.get(("BIANCA_ROUTE_2",starter),{}),498+i,"BIANCA",["POTION"],
              [mon("LILLIPUP",6,["LEER","TACKLE","ODORSLEUTH"]),mon(s,7,lead_moves[s])])
    return {"bw1_exact_rosters":9,"party_members":18,"move_slots":"occupied only",
            "source_data_only":True,"native_tested":False,"can_install":False}

if __name__ == "__main__":
    print("UNOVA_UN03_BW1_EXACT_MOVES_SOURCE_ONLY",json.dumps(audit(),sort_keys=True))
