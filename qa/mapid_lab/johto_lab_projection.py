"""JR04: verify every Johto terrain candidate against exact census and registry history."""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys

from compose_audit import JOHTO_ARCHIVE_SHA256, JOHTO_PROOF
from johto_lab_census import MARKER as CENSUS
from projection import Projection, Source, export_map_index, map_file
from registry import RegistryError, audit_transition, parse, transition
from verify_fixture import require

ROOT = Path(__file__).resolve().parents[2]
QA = ROOT/"qa/mapid_lab"
MARKER = "MAPID_JOHTO_JR04_74_ID_PROJECTION_OK"
PILOT = {83:("johto:goldenrod",1000),113:("johto:route_34",1001)}
PILOT_RUN = "jr02:windows-native-46872090203"


def main(census,out):
    proof = json.loads(census.read_text(encoding="utf-8"))
    require(proof["marker"]==CENSUS and proof["source_sha256"]==JOHTO_ARCHIVE_SHA256 and
            proof["archive_rows"]==proof["archive_johto_event_free"]==74 and proof["absent_ids"]==[],
            "coverage or author source changed")
    contract = json.loads((QA/"johto_lab_candidate.json").read_text(encoding="utf-8"))
    rows = contract["maps"]
    require(contract["schema"]=="blue-mapid-johto-author-candidate-v1" and
            contract["inventory_run"]==46874283069 and contract["author_sha256"]==JOHTO_ARCHIVE_SHA256 and
            contract["legacy_aliases"]==[] and [r["source_id"] for r in rows]==list(range(79,153)) and
            len(rows)==74 and {r["id"] for r in rows}==set(range(1000,1074)),
            "candidate provenance or numbering drift")
    by_source = {r["source_id"]:r for r in proof["actual_map_rows"]}
    known = {r["source_id"] for r in rows}
    require(len(by_source)==74 and set(by_source)==known,"bad source census identity")
    base = parse((QA/"extended_registry.json").read_bytes())
    model = deepcopy(base)
    aliases, index, external = [],[],set()
    for row in rows:
        mid = row["source_id"]
        raw = by_source[mid]
        stable = f"johto:author:map_{mid:03d}"
        require((row["key"],row["id"])==PILOT.get(mid,(stable,row["id"])) and
                row["title"]==raw["author_label"] and row["sha256"]==raw["sha256"] and
                row["tileset"]==raw["tileset"] and raw["verified_johto_tree"] and raw["events"]==0 and
                not raw["direct_transfers"] and not raw["dynamic_review"] and
                re.fullmatch(r"[a-f0-9]{64}",row["sha256"]),"author record no longer matches")
        rr = base["maps"][row["key"]]
        require(rr["owner"]=="johto" and rr["id"]==row["id"] and
                (rr["state"],rr["evidence"])==(("occupied",PILOT_RUN) if mid in PILOT else
                                              ("reserved","jr03:terrain:"+row["sha256"])),
                "reservation / native evidence drift")
        if mid not in PILOT:
            # Only the projection model is occupied. No persistent receipt is changed.
            transition(model,row["key"],"occupied","jr04:model-only")
        sid = Source("original_johto",JOHTO_PROOF,mid)
        aliases.append((sid,row["key"]))
        parent = raw["hierarchy"][1] if len(raw["hierarchy"])>1 else 0
        if parent and parent not in known:
            external.add(parent)
        index.append((sid,map_file(mid),parent if parent in known else 0))
    require(sum(r["owner"]=="johto" for r in base["maps"].values())==74,"unaccounted Johto reservation")
    audit_transition(base,model)
    p = Projection(model,aliases)
    new = export_map_index(p,index)
    kanto=json.loads((QA/"kanto_remap_candidate.json").read_text(encoding="utf-8"))
    known_kanto={r["candidate_id"] for r in kanto["maps"].values()}
    known_kanto.update(r["candidate_id"] for group in kanto["supplements"].values() for r in group["maps"].values())
    require(len(known_kanto)==182 and set(new).isdisjoint(known_kanto),"conflict with current Kanto candidate")
    example=p.reference({"profile":"original_johto","revision":JOHTO_PROOF,
                         "role":"connection","value":[113,"N",0,83,"S",0]})
    require(example==[1001,"N",0,1000,"S",0],"proven JR02 seam changed")
    try:
        p.id_for(Source("original_johto",JOHTO_PROOF,604),"event-transfer")
    except RegistryError:
        pass
    else:
        raise ValueError("guessed ownership by number")
    result={"marker":MARKER,"ids":sorted(new),"mapped":len(new),"native_pilot_only":2,
            "unmounted":72,"groups_external_to_terrain":sorted(external),"index_model":new,
            "legacy_aliases":[],"proven_connection":example}
    with out.open("x",encoding="utf-8") as f:
        json.dump(result,f,indent=2,sort_keys=True)
        f.write("\n")
    print(MARKER, "mapped=74 native_pair=2 unmounted=72")


if __name__ == "__main__":
    main(*(Path(p) for p in sys.argv[1:]))
