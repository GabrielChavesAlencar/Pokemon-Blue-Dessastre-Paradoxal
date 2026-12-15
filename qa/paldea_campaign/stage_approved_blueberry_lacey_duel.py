"""Attach only the collaborator's pinned Lacey adapter, without gym media."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess

from compose_approved_opening_transfers import read_cells
from mount_approved_cabo_poco_path import ROOT
from build_johto_events import EVENT_CLASSES
from paldea_cabo_poco import serialize
from stage_approved_opening_art import child,require

REF="feb7dc2a9185978ed855ecaf4ddcc0ace7552f2a"
PIN={
 "paldea_blueberry_elite_roster.rb":"45d7a8e28fc7c5e80d728ca220a1c0118ee163fab007c3bfc1c757518e141fb9",
 "paldea_blueberry_elite_league.rb":"9b4549cfba3faa408f681cebc711f6e9c6deb4e7a76023ece59187a064ac2f07",
}
MID=8083
EVENT_LABEL="Paldea: Coastal Plaza Lacey [QA]"
STANCE=(11,20)
ACTOR=(12,20)


def stage(base,adapter,out):
    base,adapter=(d.resolve(strict=True) for d in (base,adapter))
    require(not out.exists() and not out.resolve().is_relative_to(base),"Use an isolated, new QA output")
    report=json.loads(child(base,"blueberry-coastal-court-source.json").read_bytes())
    require(report["mapid"]==MID and report["five_question_quiz"] and report["lacey_stance"]==list(STANCE) and
            not report["elite_duel_loaded"] and not report["campaign_installed"],"Wrong Lacey source overlay")
    raw=child(base,"Data/Map8083.rxdata").read_bytes()
    require(sha256(raw).hexdigest()==report["map_sha256"],"Court map does not match the verified proof")
    m,shape,cells=read_cells(raw)
    events=m.attrs["@events"]
    previous=deepcopy(events)
    binding=report["actors"]["lacey"]
    eid=binding["id"]
    event=events[eid]
    page,=event.attrs["@pages"]
    require(binding["label"]==EVENT_LABEL and binding["at"]==list(ACTOR) and
            (event.attrs["@x"],event.attrs["@y"])==ACTOR and event.attrs["@name"]==EVENT_LABEL.encode() and
            page.attrs["@trigger"]==0 and not page.attrs["@through"],"The exact physical quiz actor changed")
    first,last=page.attrs["@list"]
    require(first.attrs["@code"]==355 and last.attrs["@code"]==0 and first.attrs["@parameters"]==
            [b"PaldeaBlueberryCoastalCourt.lacey(@event_id,get_character(0))"],"Not the previously proved Lacey page")
    first.attrs["@parameters"]=[b"PaldeaBlueberryPhysicalLaceyDuel.event(@event_id,get_character(0))"]
    result=serialize(m,EVENT_CLASSES)
    parsed,ds,plane=read_cells(result)
    require(parsed==m and ds==shape and plane==cells and set(parsed.attrs["@events"])==set(previous) and
            all(parsed.attrs["@events"][k]==e for k,e in previous.items() if eid!=k),"A prior map plane or scene changed")

    modules=[]
    for name,pin in PIN.items():
        file=child(adapter,name).read_bytes()
        require(sha256(file).hexdigest()==pin,"The selected collaborator source changed: "+name)
        modules.append(file.decode("utf-8"))
    opening=child(base,"paldea-opening-starter.rb").read_text(encoding="utf-8")
    require("module PaldeaBlueberryCoastalCourt\n" in opening and
            "module PaldeaBlueberryEliteLeague\n" not in opening and
            "BLUE_PALDEA_BB_LEAGUE=" not in opening and "BLUE_PALDEA_BB_BATTLE_MEDIA=" not in opening,
            "Unexpected court or already armed battle media")
    rows=f"BLUE_PALDEA_BB_LEAGUE={{lacey:[{MID},{json.dumps(STANCE)}.freeze,{json.dumps(EVENT_LABEL)}.freeze].freeze}}.freeze\n"
    body=(ROOT/"qa/paldea_campaign/paldea_blueberry_physical_lacey_duel.rb").read_text(encoding="utf-8")
    shutil.copytree(base,out)
    (out/"Data/Map8083.rxdata").write_bytes(result)
    program=out/"paldea-opening-starter.rb"
    program.write_text(opening+"\n"+rows+"\n".join(modules+[body]),encoding="utf-8")
    subprocess.run(["ruby","-c",str(program)],check=True)
    require(all((out/"Data"/f.name).read_bytes()==f.read_bytes() for f in (base/"Data").iterdir()
                if f.name!="Map8083.rxdata"),"Unrelated map or shared table changed")
    (out/"blueberry-physical-lacey-duel-source.json").write_text(json.dumps({
        "mapid":MID,"event_id":eid,"label":EVENT_LABEL,"stance":STANCE,"adapter_commit":REF,
        "adapter_sha256":PIN,"battle_wired":True,"requires_earned_quiz":True,"requires_two_able":True,
        "quiz_fee_unchanged":True,"separate_reward_claim":True,"authentic_battle_media_ready":False,
        "elite_duel_launch_armed":False,"engine_tested":False,"campaign_installed":False,
        "map_sha256":sha256(result).hexdigest()},indent=2)+"\n",encoding="utf-8")
    print("PALDEA_BB_LACEY_DUEL_BOUND_STATIC_OK",MID,eid,"quiz_and_two_able","original_media_sealed")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("base","adapter","out"):p.add_argument("--"+key,type=Path,required=True)
    a=p.parse_args()
    stage(a.base,a.adapter,a.out)
