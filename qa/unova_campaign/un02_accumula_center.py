"""Mount only the Accumula Center introduction in the isolated scenario."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import sys
from source_inventory import ROOT, git_blob, loads, require
from build_johto_events import EVENT_CLASSES, event_page, ruby
from compile_sinnoh_playable_j04 import passable_point
from stage import serialize
from un02_bianca_house_draft import PLACEHOLDER_PINS
from un02_bianca_mount import CONFIG, stage_bianca, unpack_source
from un02_bianca_scene import compile_events
from un02_juniper_lab import compile_lab
from un02_town_map import compile_town_map
from un02_route1_group import compile_group
from un02_capture_reward import compile_reward

FILE="Data/Map4006.rxdata"
ACTOR=(8,7)
APPROACH=(8,8)
ART="NPC_DPP_Professor_Oak"

def compile_center(files,stock):
    plan=json.loads((ROOT/"data/regions/unova-u07-nuvema-events.json").read_bytes())
    by_key={e["key"]:e for e in plan["events"]}
    intro=by_key["UNOVA_U07_ACCUMULA_CENTER_INTRO"]
    require(intro["requires"]==["UNOVA_U07_JUNIPER_CAPTURE_TUTORIAL"] and not intro["installed"]
            and intro["kind"]=="dialogue" and intro["grants_once"]==[],"intro contract or rewards changed")
    require(by_key["UNOVA_U07_PLASMA_SPEECH"]["requires"]==[intro["key"]],"Plasma must stay downstream")
    rel=f"Graphics/Characters/{ART}.png"
    blob,size,_=PLACEHOLDER_PINS[rel]
    raw=(stock/rel).read_bytes()
    require(len(raw)==size and git_blob(raw)==blob,"unverified temporary Juniper asset")
    world=loads(files[FILE])
    original=deepcopy(world.attrs["@events"])
    cells={(e.attrs["@x"],e.attrs["@y"]) for e in original.values()}
    config=json.loads(files[CONFIG])
    landings={tuple(d["arrival"]) for d in config["prior_doors"] if d["destination"]==4006}
    require(len(cells)==2 and not ({ACTOR,APPROACH}&(cells|landings)),"intro overlaps door or Canal")
    tiles=loads(files["Data/Tilesets.rxdata"])
    for p in (ACTOR,APPROACH):
        passable_point(world,tiles,*p)
    i=max(original)+1
    page=event_page(sprite=ART,script="BlueUnovaAccumulaCenter.play")
    world.attrs["@events"][i]=ruby("RPG::Event",id=i,x=ACTOR[0],y=ACTOR[1],
                                   name=b"Juniper Centro BW1 QA",pages=[page])
    result=serialize(world,EVENT_CLASSES)
    actual=loads(result).attrs["@events"]
    require(len(actual)==3 and all(actual[k]==v for k,v in original.items()) and
            actual[i].attrs["@pages"][0].attrs["@trigger"]==0,"existing Center event changed")
    return {**files,FILE:result}

if __name__=="__main__":
    require(os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-unova-campaign-unified"
            and os.getenv("GITHUB_REPOSITORY")=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal","isolated Unova Actions only")
    root=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    stock,archive=(Path(x).resolve(strict=True) for x in sys.argv[1:])
    require(stock==root/"blue-un02-stock" and archive==root/"blue-un02-frlg.rar","expected runner-owned inputs")
    with TemporaryDirectory(dir=root,prefix="un02-accumula-center-") as folder:
        scratch=Path(folder)
        raw,_=stage_bianca(stock,scratch,unpack_source(archive,scratch))
        old=compile_reward(compile_group(compile_town_map(compile_lab(compile_events(raw,stock),stock),stock),stock),stock)
        new=compile_center(old,stock)
        require({p for p in old if old[p]!=new[p]}=={FILE},"Center intro touched another map")
    print("UNOVA_UN02_ACCUMULA_CENTER_INTRO_COMPILED_SOURCE_ONLY",
          json.dumps({"map":4006,"actor":ACTOR,"approach":APPROACH,"prior_center_events_untouched":2,
                      "rewards":0,"native_tested":False,"can_install":False},sort_keys=True))
