"""Compose the authenticated Kalos opening event layer without any Johto assets."""
from pathlib import Path
import json
import os
import sys

from integrated_gate_a import sha, read_map_data
from kalos_lab_windows_opening_doors import stage as make_doors
from kalos_lab_windows_terrains import stage as make_terrain, standalone_source
from projection import map_file
from windows_boot import need
from verify_fixture import loads

MARKER="MAPID_INTEGRATED_KALOS_20_OPENING_DOORS_STAGED_NO_JOHTO"

def run(stock, archive, source, seven, receipt):
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve()
    need(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and
         os.getenv("GITHUB_REF")=="refs/heads/feature/mapid-windows-integrado" and
         stock.resolve().parent==receipt.resolve().parent==tmp and not receipt.exists(),
         "not a disposable experimental job")
    stock,source=stock.resolve(strict=True),source.resolve(strict=True)
    verified=standalone_source(archive,tmp/"blue-mapid-kalos-source",seven,source)
    terrain=tmp/"blue-mapid-kalos-inert"
    events=tmp/"blue-mapid-kalos-doors"
    ids,pending,_,th=make_terrain(stock,source,verified,terrain)
    eh,cfg=make_doors(stock,source,verified,events)
    need(ids==set(range(5000,5165)) and not pending and set(cfg["ids"])==set(range(5000,5011)),
         "Kalos map coverage differs")
    expected={}
    for row in cfg["doors"]:
        key=row["source"],row["event"]
        need(key not in expected and row["destination"] in cfg["ids"],"unowned Kalos transfer")
        expected[key]=row
    need(len(expected)==20 and len(cfg["journey"])==21,"opening itinerary differs")
    for mid in cfg["ids"]:
        rel="Data/"+map_file(mid)
        left,right=read_map_data(terrain,rel),read_map_data(events,rel)
        need(sha(left)==th[rel] and sha(right)==eh[rel],"Kalos stage fingerprint drift")
        inert,authored=loads(left),loads(right)
        actual=authored.attrs.pop("@events")
        need(not inert.attrs.pop("@events") and inert==authored,"opening doors require a terrain change")
        need(set(actual)=={eid for n,eid in expected if n==mid},"unexpected Kalos event")
        for eid,event in actual.items():
            row=expected[(mid,eid)]
            (page,)=event.attrs["@pages"]
            commands=[(x.attrs["@code"],x.attrs["@parameters"]) for x in page.attrs["@list"]]
            need(page.attrs["@trigger"]==1 and [event.attrs["@x"],event.attrs["@y"]]==row["threshold"] and
                 commands==[(201,[0,row["destination"],*row["arrival"],row["direction"],0]),(0,[])],
                 "projected Kalos door differs from the authored contract")
    report={"marker":MARKER,"structural_terrain":165,"opening_maps":11,"exact_doors":20,
            "new_geometries":0,"native_tested":False,"inter_region_travel":False}
    with receipt.open("x",encoding="utf8") as f:
        json.dump(report,f,indent=2)
    print(MARKER,"terrain=165 opening=11 doors=20 native=0")

if __name__=="__main__":
    run(*(Path(x) for x in sys.argv[1:]))
