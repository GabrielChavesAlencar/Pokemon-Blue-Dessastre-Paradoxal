"""JR03: census of exact Johto author terrain; no allocation, merge, or runtime writes."""
import ast
from collections import Counter
import json
from pathlib import Path
import sys

from compose_audit import JOHTO_ARCHIVE_SHA256, sha, summarize
from projection import map_file, parse_map_file
from verify_fixture import loads, require, text

ROOT = Path(__file__).resolve().parents[2]
MARKER = "MAPID_JOHTO_JR03_AUTHENTIC_TERRAIN_CENSUS_OK"
CANDIDATE_IDS = set(range(79,153))


def tree_chain(index, mid):
    out = []
    while mid:
        require(type(mid) is int and mid in index and mid not in out,"invalid source MapInfos hierarchy")
        out.append(mid)
        mid = index[mid].attrs["@parent_id"]
    return out


def literal_assignments(path):
    result = {}
    for node in ast.parse(path.read_text(encoding="utf-8")).body:
        if isinstance(node,ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0],ast.Name):
            result[node.targets[0].id] = node.value
    return result


def simple_range(node):
    require(isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id=="frozenset" and
            not node.keywords and len(node.args)==1,"unexpected preview contract form")
    call = node.args[0]
    require(isinstance(call,ast.Call) and isinstance(call.func,ast.Name) and call.func.id=="range" and
            not call.keywords and len(call.args)==2,"unexpected preview range form")
    return range(*(ast.literal_eval(i) for i in call.args))


def main(source,archive,out):
    require(not out.exists() and archive.stat().st_size == 8_330_075 and
            sha(archive.read_bytes()) == JOHTO_ARCHIVE_SHA256,"wrong archive or occupied receipt")
    catalog = json.loads((ROOT/"data/regions/johto-source.json").read_text(encoding="utf-8"))
    require(set(map(int,catalog["maps"]))==CANDIDATE_IDS and
            catalog["source"]["archive_sha256"]!=JOHTO_ARCHIVE_SHA256,"catalog is not a separate 74-map identity")
    stage = json.loads((ROOT/"data/regions/johto-stage12-package-contract.json").read_text(encoding="utf-8"))
    definitions = literal_assignments(ROOT/"scripts/regions/johto_main_preview.py")
    ids = simple_range(definitions["STAGED_IDS"])
    preview = simple_range(definitions["PREVIEW_IDS"])
    require((ids.start,ids.stop,len(ids))==(600,682,stage["maps"]["total"]) and
            (preview.start,preview.stop,len(preview))==(600,700,100),"legacy inventory contract drift")
    d = source/"Data"
    index = loads((d/"MapInfos.rxdata").read_bytes())
    rows, physical = [], {}
    for p in sorted(d.iterdir()):
        require(p.is_file() and not p.is_symlink(), "non-file input")
        if p.name == "MapInfos.rxdata":
            continue
        mid = parse_map_file(p.name)
        require(mid in CANDIDATE_IDS and mid not in physical and mid in index, "unindexed or out-of-scope map")
        physical[mid] = p
    for mid,p in sorted(physical.items()):
        ancestry = tree_chain(index,mid)
        raw = p.read_bytes()
        data = summarize(raw)
        group = ancestry[-1]
        name = text(index[mid].attrs["@name"])
        require(isinstance(name,str) and bool(name.strip()),"empty author map label")
        rows.append({"source_id":mid,"file":map_file(mid),"author_label":name,
                     "hierarchy":ancestry,"ancestor_label":text(index[group].attrs["@name"]),
                     "catalog_hint_same_number_only":catalog["maps"][str(mid)],
                     "verified_johto_tree":76 in ancestry,**data})
    by_id = {r["source_id"]:r for r in rows}
    for mid,name in ((83,"Goldenrod City"),(113,"Route 34")):
        require(by_id[mid]["author_label"]==name and by_id[mid]["events"]==0,"pilot provenance drift")
    eligible = [r for r in rows if r["verified_johto_tree"] and r["events"]==0]
    record = {"marker":MARKER,"source_sha256":JOHTO_ARCHIVE_SHA256,
              "different_catalog_sha256":catalog["source"]["archive_sha256"],
              "catalog_rows":len(catalog["maps"]),"archive_rows":len(rows),
              "archive_johto_event_free":len(eligible),"absent_ids":sorted(CANDIDATE_IDS-set(physical)),
              "actual_map_rows":rows,"palettes":dict(Counter(r["tileset"] for r in eligible)),
              "legacy_private_stage":{"contract_files":len(ids),"runtime_files_verified_in_run":0},
              "legacy_preinstalled_preview":{"contract_files":len(preview),"runtime_files_verified_in_run":0},
              "aliases_created":[],"ids_allocated":[]}
    with out.open("x",encoding="utf-8") as f:
        json.dump(record,f,indent=2,ensure_ascii=False,sort_keys=True)
        f.write("\n")
    for row in rows:
        print("JR03_MAP "+json.dumps([row["source_id"],row["author_label"],row["verified_johto_tree"],
                                      row["events"],row["tileset"],row["sha256"]],ensure_ascii=True))
    print(MARKER)
    print(json.dumps({k:v for k,v in record.items() if k!="actual_map_rows"},ensure_ascii=True))


if __name__ == "__main__":
    main(*(Path(p) for p in sys.argv[1:]))
