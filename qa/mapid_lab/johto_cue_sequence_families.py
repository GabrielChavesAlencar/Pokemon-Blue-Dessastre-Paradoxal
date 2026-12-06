"""Review soundtrack sequence identities; never downloads/includes a recording."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HERE=Path(__file__).resolve().parent
HEADER="fcdef6a96ffdf6b353377baaafb496a181059bdf88d1d9a6f71c197187edae9b"
CONSTANTS="8d6b246a5eca81b8711a410aa260cf5d87f4c33286955f6d0d0155ef3f28dca1"
IDS={
    1007:"MAP_OLIVINE",1009:"MAP_MAHOGANY",1010:"MAP_BLACKTHORN",
    1017:"MAP_CLIFF_EDGE_GATE",1035:"MAP_ROUTE_35",1037:"MAP_ROUTE_36",1038:"MAP_ROUTE_37",
    1041:"MAP_ROUTE_40",1043:"MAP_ROUTE_41",1059:"MAP_ROUTE_45",1061:"MAP_ROUTE_46",
}
MORTAR=("MAP_MOUNT_MORTAR_1F_ENTRANCE","MAP_MOUNT_MORTAR_1F_BACK","MAP_MOUNT_MORTAR_2F","MAP_MOUNT_MORTAR_B1F")
MARINA=("MAP_SS_AQUA_OLIVINE_PORT_EXTERIOR","MAP_SS_AQUA_OLIVINE_PORT_INTERIOR")
WHIRL=("MAP_WHIRL_ISLANDS_B3F","MAP_WHIRL_ISLANDS_B3F_LUGIA_CAVE")
BATTLE_TOWER=("MAP_BATTLE_TOWER","MAP_BATTLE_TOWER_ELEVATOR","MAP_BATTLE_TOWER_PARTNER_ROOM",
              "MAP_BATTLE_FRONTIER_FRONTIER_ACCESS")


def need(condition,message):
    if not condition:
        raise ValueError(message)


def relevant_headers(raw, seq, plan, donor):
    need(sha256(raw).hexdigest()==HEADER and sha256(seq).hexdigest()==CONSTANTS,
         "reference headers are not the exact HGSS pin")
    headers={}
    for m in re.finditer(r"^\s*\[(MAP_[A-Z0-9_]+)\]\s*=\s*\{(.*?)^[ \t]*\},?",raw.decode("ascii"),re.M|re.S):
        n, block=m.groups()
        values=re.findall(r"^\s*\.(?:day|night)MusicId\s*=\s*([A-Z0-9_]+)",block,re.M)
        need(n not in headers and len(values)==2,"invalid original field music header")
        headers[n]=tuple(values)
    symbols={k:int(i) for k,i in re.findall(r"^#define\s+(SEQ_[A-Z0-9_]+)\s+([0-9]+)\s*$",seq.decode("ascii"),re.M)}
    grouped={}
    for mid, name in IDS.items():
        day,night=headers[name]
        need(day==night==plan["maps"][str(mid)]["sequence"] and
             plan["maps"][str(mid)]["status"]=="pending_recording_variant",
             "recording group differs from the original candidate")
        grouped.setdefault(str(symbols[day]),[]).append(mid)
    need(len(grouped)==6 and sum(map(len,grouped.values()))==11,"distinct sequence count differs")
    need(headers["MAP_ROUTE_34"]==("SEQ_GS_R_4_34",)*2 and symbols["SEQ_GS_R_4_34"]==1032
         and "1032" not in grouped,"do not substitute the Route 34 track for a different variant")

    ids={str(i):plan["maps"][str(i)]["source_id"] for i in (1016,1042,1047,1051)}
    need(ids=={"1016":94,"1042":121,"1047":126,"1051":130}
         and donor["source_sha256"]=="0ec75515960c8ce8a5b415afb6698ceb3ad141448f0196f8659c3bcf6e436db2",
         "wrong donor or map ownership")
    rows=donor["rows"]
    need(rows["130"]["author_label"]=="Mt. Mortar B2F" and
         rows["127"]["author_label"]=="Route 42" and
         all(rows[str(i)]["hierarchy"][:2]==[i,127] and rows[str(i)]["tileset"]==22 and
             rows[str(i)]["author_label"].startswith("Mt. Mortar") for i in (128,129,130)),
         "local Mt. Mortar family not verified")
    need(all(headers[n]==headers["MAP_UNION_CAVE_1F"] for n in MORTAR) and
         headers[MORTAR[0]]==("SEQ_GS_D_CHIKATSUURO",)*2 and
         plan["maps"]["1032"]["track"]=="HGSS 128 Union Cave","family cue does not match previously pinned track")
    need(all(headers[n]==headers["MAP_OLIVINE"] for n in MARINA) and
         headers[WHIRL[0]]!=headers[WHIRL[1]] and headers[BATTLE_TOWER[0]]!=headers[BATTLE_TOWER[-1]],
         "do not erase distinct room cue choices")
    need(all(rows[str(i)]["events"]==0 and not rows[str(i)]["direct_transfers"] for i in (94,121,126,130)),
         "new author events or warp evidence need review")
    return {"sequence_groups":grouped,"candidate_mortar_identity":{"id":1051,"sequence":1073,
             "exact_floor_claimed":False,"prior_track_reference":"HGSS 128 Union Cave"},
             "room_identity_still_pending":[1016,1042,1047],"recordings_verified":0,
             "tracks_installed":0,"runtime_changed":False}


if __name__=="__main__":
    h,c=map(Path,sys.argv[1:])
    plan=json.loads((HERE/"johto_cue_coverage_plan.json").read_bytes())
    donor=json.loads((HERE/"johto_cue_identity_census.json").read_bytes())
    print("MAPID_JOHTO_6_SEQUENCE_FAMILIES_OK",
          json.dumps(relevant_headers(h.read_bytes(), c.read_bytes(), plan, donor),sort_keys=True))
