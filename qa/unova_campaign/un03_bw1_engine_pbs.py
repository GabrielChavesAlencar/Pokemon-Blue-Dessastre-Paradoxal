"""Read-only check of BW1 encounter symbols against Decades' pinned PBS."""
import json
import os
from pathlib import Path
import sys
from source_inventory import require
from un03_bw1_donor_inventory import git_reader, sections
from un03_bw1_exact_moves import PATH, audit

CATALOG={"moves.txt":"5f5f330bbbe8e886ea00e95c5c9c52fc7e9ed9d3",
         "pokemon.txt":"039f1ec8e19aa0cd3328793ffeaf83a68ca9baef",
         "items.txt":"60a775df6b53c673a63b01bf662e86c27c91504e"}
def verify(folder):
    audit()
    _,tree,read=git_reader(folder)
    pbs=tree("PBS")
    require(all(pbs.get(n)==blob for n,blob in CATALOG.items()),
            "Decades base PBS changed")
    found={n:{h.strip() for h,_ in sections(read("PBS/"+n,blob))} for n,blob in CATALOG.items()}
    out={}
    for row in json.loads(PATH.read_bytes())["rows"]:
        missing=out.setdefault(row["battle"],set())
        for m in row["party"]:
            missing.update("species:"+v for v in [m["species"]] if v not in found["pokemon.txt"])
            missing.update("move:"+v for v in m["moves"] if v not in found["moves.txt"])
        items=row["trainer_items"]+[m["held_item"] for m in row["party"] if m["held_item"]]
        missing.update("item:"+v for v in items if v not in found["items.txt"])
    return {"covered_variants":9,"missing_by_battle":{k:sorted(v) for k,v in sorted(out.items())},
            "bianca_route2_pbs_complete":not out["BIANCA_ROUTE_2"],"native_tested":False,"can_install":False}

if __name__ == "__main__":
    folder=Path(sys.argv[1]).resolve(strict=True)
    root=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    require(folder==root/"blue-unova-rights-tree" and os.getenv("GITHUB_ACTIONS")=="true"
            and os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-unova-campaign-unified"
            and os.getenv("GITHUB_REPOSITORY")=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal",
            "Unova source probe is only for the hosted QA runner")
    print("UNOVA_UN03_BW1_ENGINE_PBS_AVAILABILITY_ONLY",json.dumps(verify(folder),sort_keys=True))
