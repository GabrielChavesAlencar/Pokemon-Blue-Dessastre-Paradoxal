"""Stage only Ghetsis's BW1 speech in the isolated Accumula plaza."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import sys
from source_inventory import ROOT, git_blob, loads, require
from build_johto_events import EVENT_CLASSES, command, event_page, ruby
from compile_sinnoh_playable_j04 import passable_point
from stage import serialize
from un02_bianca_house_draft import PLACEHOLDER_PINS
from un02_bianca_mount import CONFIG, stage_bianca, unpack_source
from un02_bianca_scene import compile_events
from un02_juniper_lab import compile_lab
from un02_town_map import compile_town_map
from un02_route1_group import compile_group
from un02_capture_reward import compile_reward
from un02_accumula_center import compile_center

FILE="Data/Map4005.rxdata"
ACTOR=(18,15)
CUE=(18,16)
ART="NPC_FRLG_Mr_Fuji"
SPEECH="UNOVA_U07_PLASMA_SPEECH"

def compile_speech(files,stock):
    doc=json.loads((ROOT/"data/regions/unova-u07-nuvema-events.json").read_bytes())
    events={e["key"]:e for e in doc["events"]}
    row=events[SPEECH]
    require(row["requires"]==["UNOVA_U07_ACCUMULA_CENTER_INTRO"] and not row["installed"]
            and row["kind"]=="dialogue" and row["grants_once"]==[],"Plasma speech contract drift")
    require(events["UNOVA_U07_N_FIRST_BATTLE"]["requires"]==[SPEECH] and
            not events["UNOVA_U07_N_FIRST_BATTLE"]["installed"],"N's battle must stay downstream and unmounted")
    p=f"Graphics/Characters/{ART}.png"
    raw=(stock/p).read_bytes()
    blob,size,_=PLACEHOLDER_PINS[p]
    require(len(raw)==size and git_blob(raw)==blob,"unverified Ghetsis placeholder")
    world=loads(files[FILE])
    original=deepcopy(world.attrs["@events"])
    thresholds={(e.attrs["@x"],e.attrs["@y"]) for e in original.values()}
    config=json.loads(files[CONFIG])
    landings={tuple(x["arrival"]) for x in config["prior_doors"] if x["destination"]==4005}
    require(len(original)==2 and not ({ACTOR,CUE}&(thresholds|landings)),"plaza event overlaps a door")
    tiles=loads(files["Data/Tilesets.rxdata"])
    for p in (ACTOR,CUE):
        passable_point(world,tiles,*p)
    events=world.attrs["@events"]
    i=max(original)+1
    actor=event_page(sprite=ART,script="BlueUnovaPlasmaSpeech.play")
    actor.attrs["@list"]=[command(0)]
    events[i]=ruby("RPG::Event",id=i,x=ACTOR[0],y=ACTOR[1],name=b"Ghetsis BW1 QA",pages=[actor])
    cue=event_page(script="BlueUnovaPlasmaSpeech.play")
    cue.attrs.update({"@trigger":1,"@through":True})
    events[i+1]=ruby("RPG::Event",id=i+1,x=CUE[0],y=CUE[1],name=b"Discurso Plasma BW1 QA",pages=[cue])
    data=serialize(world,EVENT_CLASSES)
    actual=loads(data).attrs["@events"]
    require(len(actual)==4 and all(actual[k]==v for k,v in original.items()) and
            actual[i+1].attrs["@pages"][0].attrs["@trigger"]==1, "prior Accumula doors drifted")
    return {**files,FILE:data}

if __name__=="__main__":
    require(os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-unova-campaign-unified"
            and os.getenv("GITHUB_REPOSITORY")=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal","isolated Unova Actions only")
    root=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    stock,archive=(Path(x).resolve(strict=True) for x in sys.argv[1:])
    require(stock==root/"blue-un02-stock" and archive==root/"blue-un02-frlg.rar","expected runner-owned inputs")
    with TemporaryDirectory(dir=root,prefix="un02-plasma-speech-") as folder:
        scratch=Path(folder)
        raw,_=stage_bianca(stock,scratch,unpack_source(archive,scratch))
        old=compile_center(compile_reward(compile_group(compile_town_map(compile_lab(compile_events(raw,stock),stock),stock),stock),stock),stock)
        new=compile_speech(old,stock)
        require({p for p in old if old[p]!=new[p]}=={FILE},"speech touched another map")
    print("UNOVA_UN02_PLASMA_SPEECH_COMPILED_SOURCE_ONLY",
          json.dumps({"map":4005,"new_events":2,"preserved_doors":2,"n_battle":False,"rewards":0,
                      "native_tested":False,"can_install":False},sort_keys=True))
