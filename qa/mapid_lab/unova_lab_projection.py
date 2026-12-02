"""UR01: reserve Unova BW stable keys; verify the actual opening generator."""
from copy import deepcopy
import json
from pathlib import Path
import sys

from geometry_compose import ROOT
from hoenn_lab_projection import gitblob
from registry import BLOCKS, audit_transition, parse, reserve
from verify_fixture import loads, require
from sinnoh_lab_projection import unique
import unova_original_opening as op

QA=Path(__file__).resolve().parent
MARKER="MAPID_UNOVA_UR01_78_RESERVATIONS_SEVEN_OPENING_SOURCES_OK"
PIN_CATALOG="734dfb5420753c7e7bb99a244b560c9d71a4d202"
PIN_BUILDER="46e03c5cc48998d2c7c1e683eee064038c70ab9d"
SEQUENCE=(op.BEDROOM,op.HOUSE,op.NUVEMA,op.LAB,op.ROUTE,op.ACCUMULA,op.CENTER)


def run(out):
    candidate=json.loads((QA/"unova_lab_candidate.json").read_bytes(),object_pairs_hook=unique)
    require(candidate["schema"]=="blue-mapid-unova-bw-candidate-v1" and
            candidate["legacy_aliases"]==[] and candidate["allow_save_migration"] is False,
            "candidate scope changed")
    refs=candidate["references"]
    raw=(ROOT/"data/regions/unova-u03-areas.json").read_bytes()
    builder=Path(op.__file__).read_bytes()
    require(gitblob(raw)==refs["catalog"]["blob"]==PIN_CATALOG and
            gitblob(builder)==refs["builder"]["blob"]==PIN_BUILDER,"source identity differs")
    catalog=json.loads(raw,object_pairs_hook=unique)
    area={row["key"] for row in catalog["areas"]}
    require(catalog["reference_version"]=="WHITE_BW" and len(area)==len(catalog["areas"])==74 and
            all(row["source_map_id"] is None and row["destination_map_id"] is None for row in catalog["areas"]),
            "U03 must remain a symbolic inventory, not a native source")
    files, report=op.generate()
    require(set(report["maps"])==set(SEQUENCE) and len(SEQUENCE)==7 and len(area&set(SEQUENCE))==3,
            "opening generator no longer matches seven scoped maps")
    authored={}
    links=set()
    for k in SEQUENCE:
        row=report["maps"][k]
        world=loads(files[row["file"]])
        require(world.name=="RPG::Map" and not world.attrs["@events"] and
                world.attrs["@width"]>0 and world.attrs["@height"]>0,"opening terrain changed")
        authored[k]=op.checksum(files[row["file"]])
        for d in row["candidate_doors"]:
            a,b=tuple(d["threshold"]),tuple(d["arrival"])
            require(d["destination"] in SEQUENCE and len(a)==len(b)==2, "unknown door key")
            links.add((k,d["destination"]))
    require(len(links)==12 and all((b,a) in links for a,b in links),"opening symbolic routes changed")
    registry=parse((QA/"extended_registry.json").read_bytes())
    baseline=deepcopy(registry)
    baseline["maps"]={k:v for k,v in baseline["maps"].items() if v["owner"]!="unova"}
    replay=deepcopy(baseline)
    require(BLOCKS["unova"]==(4000,4999),"Unova block mismatch")
    plan=[]
    for k in (*SEQUENCE,*sorted(area-set(SEQUENCE))):
        stable="unova:bw:"+k.removeprefix("UNOVA_").lower()
        kind="authored_opening" if k in authored else "reference_only"
        pin=PIN_BUILDER if k in authored else PIN_CATALOG
        dest=reserve(replay,stable,"ur01:"+kind+":"+pin)
        plan.append({"symbol":k,"key":stable,"id":dest,"source":kind})
    require(plan==candidate["maps"] and replay==registry and {r["id"] for r in plan}==set(range(4000,4078)),
            "replay differs from the 78 documented reservations")
    audit_transition(baseline,replay)
    proof={"marker":MARKER,"reserve":78,"authored_opening_verified":authored,"reference_only":71,
           "native_opening_at_new_ids":False,"mounted":0,"legacy_aliases":[],"door_plan_count":len(links)}
    with out.open("x",encoding="utf-8") as f:
        json.dump(proof,f,indent=2,sort_keys=True)
        f.write("\n")
    print(MARKER,"reserved=78 authored_opening=7 reference_only=71 mounted=0")


if __name__=="__main__":
    run(Path(sys.argv[1]))
