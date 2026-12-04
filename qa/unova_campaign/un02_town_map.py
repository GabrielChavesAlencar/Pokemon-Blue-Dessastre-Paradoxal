"""Add the single post-lab Town Map interaction to the disposable Unova overlay only."""
from copy import deepcopy
from pathlib import Path
import json
import os
import re
import sys
from tempfile import TemporaryDirectory
from source_inventory import ROOT, git_blob, loads, require
from stage import serialize
from build_johto_events import EVENT_CLASSES, event_page, ruby
from compile_sinnoh_playable_j04 import passable_point
from un02_bianca_access import TRAVEL
from un02_bianca_house_draft import PLACEHOLDER_PINS
from un02_bianca_mount import stage_bianca, unpack_source, CONFIG
from un02_bianca_scene import compile_events
from un02_juniper_lab import compile_lab

FILE="Data/Map4002.rxdata"
ACTOR=(24,10)
APPROACH=(24,11)
ART="NPC_FRLG_Daisy_Oak"

def compile_town_map(files, stock):
    document=json.loads((ROOT/"data/regions/unova-u07-nuvema-events.json").read_bytes())
    events={e["key"]:e for e in document["events"]}
    reward=events["UNOVA_U07_MOM_TOWN_MAP"]
    require(reward["requires"]==["UNOVA_U07_JUNIPER_LAB_POKEDEX"] and reward["installed"] is False and
            reward["grants_once"]==[{"category":"KEY_ITEM","token":"TOWN_MAP","amount":1}],
            "Town Map reward contract changed")
    require(events["UNOVA_U07_ROUTE1_GROUP"]["requires"]==[reward["key"]],"Route 1 no longer follows Town Map")
    items=(stock/"PBS/items.txt").read_text(encoding="utf-8-sig")
    entry=re.search(r"^\[TOWNMAP\]\s*\n(.*?)(?=^\[|\Z)",items,re.M|re.S)
    require(entry is not None and re.search(r"^Flags\s*=\s*KeyItem\s*$",entry[1],re.M),"source TOWNMAP missing")
    path=f"Graphics/Characters/{ART}.png"
    raw=(stock/path).read_bytes()
    blob,size,_=PLACEHOLDER_PINS[path]
    require(len(raw)==size and git_blob(raw)==blob,"unverified mother sprite")
    world=loads(files[FILE])
    before=deepcopy(world.attrs["@events"])
    coords={(e.attrs["@x"],e.attrs["@y"]) for e in before.values()}
    config=json.loads(files[CONFIG])
    arrivals={tuple(d["arrival"]) for d in config["doors"]+config["prior_doors"] if d["destination"]==4002}
    require(len(coords)==4 and not ({ACTOR,APPROACH}&(coords|arrivals|TRAVEL)),"mother overlaps arrivals, portals or agent")
    for p in (ACTOR,APPROACH):
        passable_point(world,loads(files["Data/Tilesets.rxdata"]),*p)
    i=max(before)+1
    page=event_page(sprite=ART,script="BlueUnovaTownMap.play")
    world.attrs["@events"][i]=ruby("RPG::Event",x=ACTOR[0],y=ACTOR[1],id=i,
                                   name=b"Mae BW1 Town Map QA",pages=[page])
    raw=serialize(world,EVENT_CLASSES)
    actual=loads(raw).attrs["@events"]
    require(len(actual)==5 and all(actual[k]==v for k,v in before.items()) and
            actual[i].attrs["@pages"][0].attrs["@trigger"]==0, "existing Nuvema event drift")
    return {**files,FILE:raw}

if __name__=="__main__":
    require(os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-unova-campaign-unified"
            and os.getenv("GITHUB_REPOSITORY")=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal","isolated Unova Actions only")
    root=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    stock,archive=(Path(x).resolve(strict=True) for x in sys.argv[1:])
    require(stock==root/"blue-un02-stock" and archive==root/"blue-un02-frlg.rar","expected runner-owned inputs")
    with TemporaryDirectory(dir=root,prefix="un02-town-map-") as folder:
        scratch=Path(folder)
        files,_=stage_bianca(stock,scratch,unpack_source(archive,scratch))
        prior=compile_lab(compile_events(files,stock),stock)
        new=compile_town_map(prior,stock)
        require({p for p in prior if prior[p]!=new[p]}=={FILE},"Town Map fixture touched another map")
    print("UNOVA_UN02_MOM_TOWN_MAP_COMPILED_SOURCE_ONLY",
          json.dumps({"map":4002,"actor":ACTOR,"approach":APPROACH,"reward":"TOWNMAP","preserved_nuvema_events":4,
                      "agent_changed":False,"native_tested":False,"can_install":False},sort_keys=True))
