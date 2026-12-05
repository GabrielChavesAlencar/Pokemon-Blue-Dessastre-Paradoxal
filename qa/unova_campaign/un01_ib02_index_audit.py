"""Read-only Unova audit for the exact IB02 staging output, never an install."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
from source_inventory import loads, require

OPENING = set(range(4000,4007))
FORBIDDEN = {4018,4040,4047,4066,4067,4078}
CONTROL = "Data/MapInfos.rxdata"

def attest(index_bytes, maps, report, extra_names=()):
    digests=report.get("staged_sha256",{})
    require(report.get("marker")=="MAPID_INTEGRATED_IB02_990_MAPS_ALL_SIX_STRUCTURAL_OK" and
            report.get("maps_indexed")==990 and digests.get(CONTROL)==sha256(index_bytes).hexdigest(),
            "IB02 identity or index digest mismatch")
    index=loads(index_bytes)
    require(isinstance(index,dict) and len(index)==990 and OPENING<=index.keys() and
            not (FORBIDDEN&index.keys()),"IB02 index collision or missing opening")
    expected={f"Data/Map{n}.rxdata" for n in OPENING}
    require(set(maps)==expected,"missing or unexpected QA map scope")
    names=[n.casefold() for n in extra_names]
    require(not {f"data/map{n}.rxdata" for n in FORBIDDEN}.intersection(names),
            "unexpected physical candidate/downstream file")
    doors=report["unova_verified_door_references"]
    require(len(doors)==12 and len({(x["source"],x["event"]) for x in doors})==12 and
            all(x["source"] in OPENING and x["destination"] in OPENING for x in doors),
            "wrong set of preserved doors")
    for path,raw in maps.items():
        require(digests.get(path)==sha256(raw).hexdigest(),"IB02 map hash mismatch: "+path)
    for door in doors:
        world=loads(maps[f"Data/Map{door['source']}.rxdata"])
        event=world.attrs["@events"][door["event"]]
        require([event.attrs["@x"],event.attrs["@y"]]==list(door["threshold"]),
                "wrong IB02 threshold")
        page=event.attrs["@pages"][0]
        jumps=[x.attrs["@parameters"] for x in page.attrs["@list"] if x.attrs["@code"]==201]
        require(page.attrs["@trigger"]==1 and len(jumps)==1 and
                jumps[0][:4]==[0,door["destination"],*door["arrival"]],
                "wrong IB02 transfer parameters")
    edges=Counter((x["source"],x["destination"]) for x in doors)
    require(all(edges[(b,a)]==n for (a,b),n in edges.items()),"IB02 return edge missing")
    town=loads(maps["Data/Map4002.rxdata"])
    require([town.attrs["@width"],town.attrs["@height"]]==[30,23],"Nuvema size drift")
    return {"baseline_maps":len(index),"unova_maps":sorted(OPENING),"audited_doors":len(doors),
            "nuvema":4002,"conflicts":[],"index_sha256":sha256(index_bytes).hexdigest(),
            "agent_runtime_tested":False,"can_install":False}

def run(root):
    require(root.name=="blue-mapid-ib02-stage" and root.is_dir(),"wrong staged copy")
    data=root/"Data"
    require(data.is_dir() and not data.is_symlink(),"redirected Data folder")
    def read(rel):
        p=root/rel
        require(p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(root),
                "redirected staging file")
        return p.read_bytes()
    report_path=root.with_name("blue-mapid-ib02.json")
    require(report_path.is_file() and not report_path.is_symlink(),"missing staging receipt")
    return attest(read(CONTROL),{f"Data/Map{n}.rxdata":read(f"Data/Map{n}.rxdata") for n in OPENING},
                  json.loads(report_path.read_bytes()),["Data/"+p.name for p in data.iterdir()])

if __name__=="__main__":
    import os
    scratch=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    root=Path(sys.argv[1]).resolve(strict=True)
    require(os.environ.get("GITHUB_ACTIONS")=="true" and
            os.environ.get("GITHUB_REF")=="refs/heads/qa/mapid-unova-campaign-unified" and
            root==scratch/"blue-mapid-ib02-stage","hosted Unova QA only")
    print("UNOVA_IB02_DISPOSABLE_INDEX_ATTESTED",json.dumps(run(root),sort_keys=True))
