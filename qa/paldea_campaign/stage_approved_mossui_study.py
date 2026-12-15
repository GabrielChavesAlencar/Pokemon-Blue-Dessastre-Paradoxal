"""Bind post-Carmine Mossui study and reciprocal Academy travel to three existing physical NPCs."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import shutil
import subprocess

from build_johto_events import EVENT_CLASSES
from compose_approved_opening_transfers import read_cells
from mount_approved_cabo_poco_path import ROOT
from paldea_cabo_poco import serialize
from stage_approved_farewell_gate import command
from stage_approved_opening_art import child, require

ACADEMY, ROAD, MOSSUI = 8031, 8064, 8063
SPECS = {
    "school": (ACADEMY, (18,12), (18,13), "Paldea: Briar at the Academy [QA]"),
    "road": (ROAD, (28,59), (27,59), "Paldea: Briar on Kitakami Road [QA]"),
    "center": (MOSSUI, (45,10), (44,10), "Paldea: Mossui Community Center caretaker [QA]"),
}

def args_of(page):
    return [(entry.attrs["@code"], entry.attrs["@indent"], entry.attrs["@parameters"]) for entry in page.attrs["@list"]]


def stage(base,out):
    base=base.resolve(strict=True)
    require(not out.exists() and not out.resolve().is_relative_to(base),"Use fresh isolated QA output")
    prev=json.loads(child(base,"mossui-opening-source.json").read_bytes())
    require(prev["mapid"]==MOSSUI and prev["guarded_doors"]==2 and not prev["campaign_installed"],
            "Missing authenticated Carmine/lobby input")
    owners=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    for mid,key in ((ACADEMY,"academy"),(ROAD,"kitakami_road"),(MOSSUI,"mossui_town")):
        matches=[(n,v) for n,v in owners.items() if v["id"]==mid]
        require(len(matches)==1 and matches[0][0]==f"paldea:sv:{key}" and matches[0][1]["owner"]=="paldea",
                "Changed MapID owner: "+str(mid))
    compiled,changes={},{}
    for kind,(mid,at,stance,label) in SPECS.items():
        rel=f"Data/Map{mid}.rxdata"
        raw=child(base,rel).read_bytes()
        m,(w,h),cells=read_cells(raw)
        require(w>max(at[0],stance[0]) and h>max(at[1],stance[1]) and cells[stance[1]*w+stance[0]]==385,
                "Physical stance is not verified walkable")
        events=m.attrs["@events"]
        old=deepcopy(m)
        matches=[(i,e) for i,e in events.items() if (e.attrs["@x"],e.attrs["@y"])==at]
        require(len(matches)==1 and matches[0][1].attrs["@name"]==label.encode(),"Wrong physical event owner")
        eid,event=matches[0]
        pages=event.attrs["@pages"]
        require(len(pages)==1 and pages[0].attrs["@trigger"]==0,"Require manual NPC interaction")
        page=pages[0]
        if kind=="school":
            commands=args_of(page)
            require(commands==[(111,0,[12,b"PaldeaKitakamiVisit.choose_trip?(@event_id,get_character(0))"]),
                (201,1,[0,ROAD,27,59,8,0]),(412,0,[]),(0,0,[])],"Unexpected first-trip invitation semantics")
            commands[0]=(111,0,[12,b"PaldeaMossuiStudy.school_trip?(@event_id,get_character(0))"])
        elif kind=="road":
            require(args_of(page)==[(355,0,[b"PaldeaKitakamiVisit.on_briefing(@event_id,get_character(0))"]),(0,0,[])],
                    "Unexpected Kitakami roadside briefing")
            commands=[(111,0,[12,b"PaldeaMossuiStudy.road_return?(@event_id,get_character(0))"]),
                      (201,1,[0,ACADEMY,18,13,2,0]),(412,0,[]),(0,0,[])]
        else:
            require(eid==prev["actors"]["caretaker"] and args_of(page)==
                [(355,0,[b"PaldeaMossuiRuntime.on_caretaker(@event_id,get_character(0))"]),(0,0,[])],
                    "Unexpected caretaker event")
            commands=[(355,0,[b"PaldeaMossuiStudy.caretaker(@event_id,get_character(0))"]),(0,0,[])]
        page.attrs["@list"]=[command(*line) for line in commands]
        original=old.attrs["@events"]
        require(set(events)==set(original) and all(e==original[i] for i,e in events.items() if i!=eid),
                "Unrelated events changed")
        binary=serialize(m,EVENT_CLASSES)
        reread,shape,actual=read_cells(binary)
        require(reread==m and shape==(w,h) and actual==cells,"Geometry or serialized event changed")
        compiled[rel]=binary
        changes[kind]={"mapid":mid,"event":eid,"stance":stance}

    runtime=child(base,"paldea-opening-starter.rb").read_text(encoding="utf-8")
    require("module PaldeaMossuiRuntime\n" in runtime and "module PaldeaMossuiStudy\n" not in runtime,
            "Unexpected earlier story script")
    extra=(ROOT/"qa/paldea_campaign/paldea_mossui_study.rb").read_text(encoding="utf-8")
    shutil.copytree(base,out)
    for rel,raw in compiled.items():
        (out/rel).write_bytes(raw)
    script=out/"paldea-opening-starter.rb"
    script.write_text(runtime+"\n"+extra,encoding="utf-8")
    subprocess.run(["ruby","-c",str(script)],check=True)
    require(all(f.read_bytes()==(out/"Data"/f.name).read_bytes()
                for f in (base/"Data").iterdir() if "Data/"+f.name not in compiled),"Unrelated table or map changed")
    (out/"mossui-study-source.json").write_text(json.dumps({
        "actors":changes,"rest_added":True,"roto_stick_added":True,"guarded_return_to_academy":True,
        "actual_photos_added":False,"campaign_installed":False,"engine_tested":False,
    },indent=2)+"\n",encoding="utf-8")
    print("PALDEA_APPROVED_MOSSUI_STUDY_STATIC_OK",len(changes),"no_campaign_ending")

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for n in ("base","out"):
        parser.add_argument("--"+n,type=Path,required=True)
    a=parser.parse_args()
    stage(a.base,a.out)
