"""Offline Johto cue coverage contract: references only, never a playback result."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re

HERE=Path(__file__).resolve().parent
PLAN="johto_cue_coverage_plan.json"
CATALOG="johto_cue_coverage_catalog.json"
PLAN_HASH="d2b4dec4c9954a45418058df5a2ab191e2946360ffd162885aa05ab7166fc7b1"
FIRST={1002,1003,1026,1039,1040,1074}
SILENT=1025
SAFE_COUNTS={"first_lot":6,"intentional_silence":1,"verified_next":41,
             "pending_recording_variant":11,"pending_identity":16}


def need(ok,why):
    if not ok:
        raise ValueError(why)


def audit(plan_bytes,catalog):
    need(sha256(plan_bytes).hexdigest()==PLAN_HASH,"Johto cue manifest changed")
    plan=json.loads(plan_bytes)
    need(plan["schema"]=="blue-mapid-johto-bgm-next-v1","unexpected cue manifest schema")
    rows={int(k):v for k,v in plan["maps"].items()}
    tracks=plan["tracks"]
    need(set(rows)==set(range(1000,1075)) and
         dict(Counter(r["status"] for r in rows.values()))==SAFE_COUNTS,"coverage accounting drift")
    need({mid for mid,r in rows.items() if r["status"]=="first_lot"}==FIRST,
         "existing opening tracks changed")
    need(catalog["schema"]=="blue-mapid-johto-author-candidate-v1", "wrong Johto source catalog")
    original={r["id"]:(r["source_id"],r["title"]) for r in catalog["maps"]}
    expected={mid:(r["source_id"],r["title"]) for mid,r in rows.items() if mid!=1074}
    need(len(catalog["maps"])==len(original)==74 and len({s for s,_ in original.values()})==74
         and original==expected,"a cue was assigned to a different map identity")
    need(rows[SILENT]["status"]=="intentional_silence" and rows[SILENT]["sequence"]=="SEQ_SILENCE_FIELD",
         "intentional summit silence was lost")
    use={mid:r.get("track") for mid,r in rows.items() if r["status"]=="verified_next"}
    need(set(use.values())==set(tracks) and len(tracks)==15 and set(use).isdisjoint(FIRST|{SILENT}) and
         all(r.get("track") is None for mid,r in rows.items() if mid not in use),
         "an unresolved, silent or previously handled map receives a new cue")
    need(all(type(v["size"]) is int and 0<v["size"]<=8_000_000 and
             re.fullmatch("[a-f0-9]{64}",v["sha256"]) for v in tracks.values()),
         "invalid audio reference")
    need(use[1029]==use[1060]=="HGSS 179 Ice Path" and use[1032]=="HGSS 128 Union Cave",
         "Dark Cave is not Union Cave")
    return {"indexed":len(rows),"opening_refs":len(FIRST),"additional_cue_refs":len(use),
            "named_recordings":len(tracks),"intentional_silence":[SILENT],
            "pending_identity":sorted(mid for mid,r in rows.items() if r["status"]=="pending_identity"),
            "pending_variant":sorted(mid for mid,r in rows.items() if r["status"]=="pending_recording_variant"),
            "assets_included":0,"game_launched":False,"published":False}


def checked():
    return audit((HERE/PLAN).read_bytes(),json.loads((HERE/CATALOG).read_bytes()))


if __name__=="__main__":
    print("MAPID_JOHTO_BGM_COVERAGE_SOURCE_OK",json.dumps(checked(),sort_keys=True))
