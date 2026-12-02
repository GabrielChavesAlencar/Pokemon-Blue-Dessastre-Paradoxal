"""SR01: allocate stable Sinnoh symbols, not rewrite or install old numeric IDs."""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys

from hoenn_lab_projection import gitblob
from projection import Projection, Source, export_map_index, map_file
from registry import BLOCKS, RegistryError, audit_transition, parse, reserve, transition
from verify_fixture import require

QA = Path(__file__).resolve().parent
ROOT = QA.parents[1]
REFERENCE = "data/regions/sinnoh-shared-mapids.json"
REF_SHA = "6edd8ee6f0182d57da79be39be4b4ec9951f3224"
LEDGER = "6de7f8c38fbcd4b5d9ff1138966b3bb2c77770bf"
PROFILE = "sinnoh_shared_documented_model"
MARKER = "MAPID_SINNOH_SR01_144_STABLE_RESERVATIONS_OK"


def unique(pairs):
    result = dict(pairs)
    require(len(pairs) == len(result), "duplicate JSON key")
    return result


def run(out):
    require(not out.exists(), "receipt already exists")
    source = (ROOT/REFERENCE).read_bytes()
    require(gitblob(source) == LEDGER, "documented source ledger changed")
    index = json.loads(source, object_pairs_hook=unique)
    require(len(index) == 144 and set(index.values()) == set(range(452,596)) and
            all(re.fullmatch("SINNOH_[A-Z0-9_]+",k) for k in index), "inexact shared source ledger")
    draft = json.loads((QA/"sinnoh_lab_candidate.json").read_bytes(), object_pairs_hook=unique)
    require(draft["schema"] == "blue-mapid-sinnoh-shared-candidate-v1" and
            draft["reference"] == {"path":REFERENCE,"revision":REF_SHA,"git_blob":LEDGER,
                "kind":"documented_shared_candidate_not_installed_profile"} and draft["legacy_aliases"] == []
            and draft["allow_save_migration"] is False, "profile scope changed")
    registry = parse((QA/"extended_registry.json").read_bytes())
    baseline = deepcopy(registry)
    baseline["maps"] = {k:v for k,v in baseline["maps"].items() if v["owner"] != "sinnoh"}
    require(BLOCKS["sinnoh"] == (3000,3999), "Sinnoh block changed")
    replay = deepcopy(baseline)
    rows = []
    evidence = "sr01:documented_symbols:" + LEDGER
    for symbol, legacy in sorted(index.items(), key=lambda t:t[1]):
        key = "sinnoh:shared:" + symbol.removeprefix("SINNOH_").lower()
        mid = reserve(replay,key,evidence)
        rows.append({"symbol":symbol,"reference_index":legacy,"mapid":mid,"key":key})
    require(draft["maps"] == rows and replay == registry and {r["mapid"] for r in rows} == set(range(3000,3144)),
            "existing ownership or deterministic Sinnoh assignment changed")
    audit_transition(baseline,replay)
    model = deepcopy(registry)
    for row in rows:
        transition(model,row["key"],"occupied","sr01:dry-run-not-mounted")
    audit_transition(registry,model)
    typed = [(Source(PROFILE,REF_SHA,r["reference_index"]),r["key"]) for r in rows]
    p = Projection(model,typed)
    map_index = export_map_index(p,[(src,map_file(src.id_),0) for src,_ in typed])
    require(len(map_index) == 144 and set(map_index).isdisjoint(v["id"] for v in baseline["maps"].values()),
            "model overlaps existing owners")
    denials = [("unova_legacy_documented",REF_SHA,n) for n in range(518,596)]
    denials += [("sinnoh_installed_unknown",REF_SHA,454),(PROFILE,"0"*40,454),(PROFILE,REF_SHA,3002)]
    for profile, revision, n in denials:
        try:
            p.id_for(Source(profile,revision,n),"event-transfer")
        except RegistryError:
            pass
        else:
            raise ValueError("unproven legacy alias was accepted")
    result={"marker":MARKER,"symbol_reservations":len(rows),"ids":[3000,3143],
            "source_ledger":LEDGER,"documented_overlap_rejected":len(denials),
            "terrain_mounted":0,"runtime_exec":False,"legacy_aliases":[],
            "scoped_projection_index_example":map_index}
    with out.open("x",encoding="utf-8") as f:
        json.dump(result,f,indent=2,sort_keys=True)
        f.write("\n")
    print(MARKER,"count=144 first=3000 last=3143 mounted=0")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
