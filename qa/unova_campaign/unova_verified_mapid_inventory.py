"""Separate safe Unova MapID candidates from unresolved or shared-floor artwork."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path

from unova_batch_assembly_inputs import ART, build

ROOT=Path(__file__).resolve().parents[2]
FIELD=("mapid","map_id","id","key")
CASTLE=4040

def inside_path(folder, name):
    path=(folder/name).resolve()
    if not path.is_relative_to(folder.resolve()):
        raise ValueError("Geometry path escapes source: "+name)
    return path

def approved_geometry(m, source_tree, initial):
    spec=m.get("geometry")
    if isinstance(spec,str):
        return None
    if not spec:
        return None
    if spec.get("staged_file"):
        path=inside_path(initial,spec["staged_file"])
    else:
        desc=m.get("github_approval_geometry") or {}
        file=desc.get("geometry_path")
        if not file:
            return None
        path=inside_path(source_tree,file)
    if not path.exists():
        return None
    data=path.read_bytes()
    if sha256(data).hexdigest()!=spec["sha256"]:
        raise ValueError("Approved geometry digest changed: "+m["slug"])
    return json.loads(data)

def resolve(g, keys):
    if not isinstance(g,dict):
        return set(),False
    results=set()
    for n in FIELD:
        v=g.get(n)
        if type(v) is int:
            results.add(v)
        elif isinstance(v,str) and v in keys:
            results.add(keys[v])
    # Missing numeric id is intentional for several interior previews.
    # Only a complete registry row with a recognized symbol and matching ID
    # is sufficient when no explicit ID field is supplied (e.g. Skyarrow).
    rg=g.get("registry")
    if not results and not ("mapid" in g or "map_id" in g or "id" in g) and isinstance(rg,dict):
        key=rg.get("symbol",rg.get("key"))
        if isinstance(key,str) and key in keys and rg.get("id")==keys[key]:
            results.add(keys[key])
    is_owner_valid=bool(results) and results<=set(keys.values())
    return results,is_owner_valid

def audit(checkout, source_tree):
    index=build(checkout)
    root=checkout/ART
    initial=root/"lotes-iniciais"
    late=root/"interiores-lote-47-v1"
    source=json.loads((initial/"manifest.json").read_bytes())["maps"]
    later=json.loads((late/"index.json").read_bytes())["maps"]
    source_rows={(m["section"],m["slug"]):m for m in source}
    later_rows={m["slug"]:m for m in later}
    records=json.loads((source_tree/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    keys={k:v["id"] for k,v in records.items() if v["owner"]=="unova" and v["state"]=="reserved"}
    if len(keys)!=len(set(keys.values())):
        raise ValueError("Central Unova registry contains duplicate MapIDs")
    units=[]
    owners=defaultdict(list)
    for u in index["units"]:
        group,slug=u["group"],u["slug"]
        if group=="interiors_later":
            geometry=later_rows[slug].get("geometry")
            g=json.loads(inside_path(late,geometry["file"]).read_bytes()) if geometry else None
        else:
            g=approved_geometry(source_rows[(group,slug)],source_tree,initial)
        choices,valid=resolve(g,keys)
        p={"group":group,"name":u["name"],"slug":slug,"candidate_ids":sorted(choices),
           "source_geometry":g is not None,"native_grid":all(f["fits_32px_grid"] for f in u["files"])}
        if len(choices)>1 or choices and not valid:
            p["status"]="conflicting_or_unowned_id"
        elif CASTLE in choices:
            p["status"]="castle_reserved_no_activation"
        elif not choices:
            p["status"]="needs_explicit_id_evidence"
        else:
            n,=choices
            p["status"]="id_candidate_needs_layout_events"
            owners[n].append(p)
        units.append(p)
    for by_id in owners.values():
        if len(by_id)>1:
            for p in by_id:
                p["status"]="shared_id_needs_sector_plan"
    counts=Counter(x["status"] for x in units)
    if len(units)!=125:
        raise ValueError("Wrong scope")
    return {"entries":125,"mapids_allocated":0,"mounts":0,"counts":counts,"rows":units}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for a in ("archive-checkout","receipt"):
        p.add_argument("--"+a,required=True,type=Path)
    a=p.parse_args()
    report=audit(a.archive_checkout,ROOT)
    a.receipt.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    print("UNOVA_125_MAPID_BATCH_TRIAGE_STATIC_OK",json.dumps(report["counts"],sort_keys=True))
    for status in sorted(report["counts"]):
        rows=[(m["slug"],m["candidate_ids"]) for m in report["rows"] if m["status"]==status]
        print(status,json.dumps(rows[:125],ensure_ascii=True))
