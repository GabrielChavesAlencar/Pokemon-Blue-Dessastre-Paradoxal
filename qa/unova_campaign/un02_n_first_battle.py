"""Stage N's first BW1 battle without reusing a later roster, mounting Route 2, or writing the donor."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import re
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
from un02_accumula_center import compile_center
from un02_plasma_speech import compile_speech

FILE="Data/Map4005.rxdata"
ACTOR=(20,14)
APPROACH=(20,15)
ART="NPC_FRLG_Ruin_Maniac"
PORTRAIT="KANTOIAN_FRLG_RUIN_MANIAC"
KEY="UNOVA_U07_N_FIRST_BATTLE"

def compile_n(files,stock):
    plan=json.loads((ROOT/"data/regions/unova-u07-nuvema-events.json").read_bytes())
    by_key={e["key"]:e for e in plan["events"]}
    row=by_key[KEY]
    require(row["requires"]==["UNOVA_U07_PLASMA_SPEECH"] and row["battle_policy"]=="WIN_REQUIRED" and
            row["opponent_party_role"]=="N_ACCUMULA_FIRST_ENCOUNTER" and not row["installed"] and
            not row["grants_once"],"N Accumula contract changed")
    require(by_key["UNOVA_U07_ROUTE2_PASSAGE"]["requires"]==[KEY] and not by_key["UNOVA_U07_ROUTE2_PASSAGE"]["installed"],
            "Route 2 must remain uninstalled")
    require("Data/Map4047.rxdata" not in files,"Route 2 must stay reference-only")
    for p in (f"Graphics/Characters/{ART}.png",f"Graphics/Trainers/{PORTRAIT}.png"):
        raw=(stock/p).read_bytes()
        blob,size,_=PLACEHOLDER_PINS[p]
        require(len(raw)==size and git_blob(raw)==blob,"unverified temporary N art")
    expected=(("trainer_types_CTPBS",PORTRAIT),("pokemon","PURRLOIN"),("moves","SCRATCH"),("moves","GROWL"))
    for file,tag in expected:
        source=(stock/f"PBS/{file}.txt").read_text(encoding="utf-8-sig")
        require(re.search(rf"^\[{tag}\]\s*$",source,re.M) is not None,"missing pinned donor entry: "+tag)
    world=loads(files[FILE])
    before=deepcopy(world.attrs["@events"])
    cells={(e.attrs["@x"],e.attrs["@y"]) for e in before.values()}
    cfg=json.loads(files[CONFIG])
    arrivals={tuple(e["arrival"]) for e in cfg["prior_doors"] if e["destination"]==4005}
    require(len(cells)==4 and not ({ACTOR,APPROACH}&(cells|arrivals)),"N overlaps preexisting events or landings")
    palette=loads(files["Data/Tilesets.rxdata"])
    for p in (ACTOR,APPROACH):
        passable_point(world,palette,*p)
    id_=max(before)+1
    page=event_page(sprite=ART,script="BlueUnovaFirstN.play")
    world.attrs["@events"][id_]=ruby("RPG::Event",id=id_,x=ACTOR[0],y=ACTOR[1],
                                    name=b"N Accumula BW1 QA",pages=[page])
    result=serialize(world,EVENT_CLASSES)
    events=loads(result).attrs["@events"]
    require(len(events)==5 and all(events[i]==e for i,e in before.items()) and
            events[id_].attrs["@pages"][0].attrs["@trigger"]==0,"plaza doors/speech changed")
    return {**files,FILE:result}

if __name__=="__main__":
    require(os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-unova-campaign-unified"
            and os.getenv("GITHUB_REPOSITORY")=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal","isolated Unova Actions only")
    root=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    stock,archive=(Path(x).resolve(strict=True) for x in sys.argv[1:])
    require(stock==root/"blue-un02-stock" and archive==root/"blue-un02-frlg.rar","expected runner-owned inputs")
    with TemporaryDirectory(dir=root,prefix="un02-first-n-") as folder:
        tmp=Path(folder)
        raw,_=stage_bianca(stock,tmp,unpack_source(archive,tmp))
        old=compile_speech(compile_center(compile_reward(compile_group(compile_town_map(
            compile_lab(compile_events(raw,stock),stock),stock),stock),stock),stock),stock)
        new=compile_n(old,stock)
        require({p for p in old if old[p]!=new[p]}=={FILE},"N touched another map")
    print("UNOVA_UN02_N_FIRST_BATTLE_COMPILED_SOURCE_ONLY",
          json.dumps({"map":4005,"roster":[["PURRLOIN",7,["SCRATCH","GROWL"]]],
                      "native_tested":False,"can_install":False,"route2_mounted":False},sort_keys=True))
