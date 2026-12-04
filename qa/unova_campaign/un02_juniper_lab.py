"""Compile the Juniper interaction on the existing lab in the private UR03 overlay."""
from copy import deepcopy
from pathlib import Path
import json
import os
import sys
from tempfile import TemporaryDirectory

from source_inventory import ROOT, git_blob, loads, require
from stage import serialize
from build_johto_events import EVENT_CLASSES, event_page, ruby
from compile_sinnoh_playable_j04 import passable_point
from un02_bianca_house_draft import PLACEHOLDER_PINS
from un02_bianca_mount import stage_bianca, unpack_source
from un02_bianca_scene import compile_events as compile_bianca

FILE = "Data/Map4003.rxdata"
ART = "NPC_DPP_Professor_Oak"
ACTOR = (11,5)
APPROACH = (11,6)
VISIT = "UNOVA_U07_VISIT_BIANCA_HOME"
LAB = "UNOVA_U07_JUNIPER_LAB_POKEDEX"

def verify_order():
    data=json.loads((ROOT/"data/regions/unova-u07-nuvema-events.json").read_bytes())
    rows={e["key"]:e for e in data["events"]}
    require(rows[LAB]["requires"]==[VISIT] and rows[LAB]["installed"] is False and
            rows[LAB]["grants_once"]==[{"category":"KEY_ITEM","token":"POKEDEX","amount":1}],
            "lab grant contract changed")
    require(rows["UNOVA_U07_MOM_TOWN_MAP"]["requires"]==[LAB], "Town Map no longer follows lab")

def compile_lab(files, stock):
    verify_order()
    path=f"Graphics/Characters/{ART}.png"
    raw=(stock/path).read_bytes()
    blob, size, _=PLACEHOLDER_PINS[path]
    require(len(raw)==size and git_blob(raw)==blob,"unverified temporary Juniper asset")
    lab=loads(files[FILE])
    events=lab.attrs["@events"]
    before=deepcopy(events)
    cells={(e.attrs["@x"],e.attrs["@y"]) for e in events.values()}
    require(len(cells)==2 and not ({ACTOR,APPROACH}&cells),"Juniper overlaps the door or Canal")
    palette=loads(files["Data/Tilesets.rxdata"])
    for p in (ACTOR,APPROACH):
        passable_point(lab,palette,*p)
    event_id=max(events)+1
    page=event_page(script="BlueUnovaJuniperLab.play",sprite=ART)
    events[event_id]=ruby("RPG::Event",id=event_id,name=b"Juniper BW1 QA",x=ACTOR[0],y=ACTOR[1],pages=[page])
    output=serialize(lab,EVENT_CLASSES)
    actual=loads(output).attrs["@events"]
    require(len(actual)==3 and all(actual[k]==v for k,v in before.items()) and
            actual[event_id].attrs["@pages"][0].attrs["@trigger"]==0,
            "lab door, Canal or action trigger drift")
    return {**files, FILE:output}

if __name__=="__main__":
    require(os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-unova-campaign-unified"
            and os.getenv("GITHUB_REPOSITORY")=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal",
            "isolated Unova Actions only")
    runner=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    stock,archive=(Path(x).resolve(strict=True) for x in sys.argv[1:])
    require(stock==runner/"blue-un02-stock" and archive==runner/"blue-un02-frlg.rar","expected runner-owned inputs")
    with TemporaryDirectory(dir=runner,prefix="un02-bw1-lab-") as tmp:
        scratch=Path(tmp)
        files,_=stage_bianca(stock,scratch,unpack_source(archive,scratch))
        with_scene=compile_bianca(files,stock)
        with_lab=compile_lab(with_scene,stock)
        require({p for p in with_scene if with_scene[p]!=with_lab[p]}=={FILE},"lab touched another map")
    print("UNOVA_UN02_JUNIPER_LAB_SINGLE_POKEDEX_COMPILED_SOURCE_ONLY",
          json.dumps({"map":4003,"actor":ACTOR,"approach":APPROACH,"unchanged_existing_lab_events":2,
                      "native_tested":False,"can_install":False},sort_keys=True))
