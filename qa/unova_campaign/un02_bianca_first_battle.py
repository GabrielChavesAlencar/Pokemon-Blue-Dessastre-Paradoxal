"""Compile the BW1 first Bianca battle in the existing disposable bedroom only."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import sys

from source_inventory import ROOT, loads, require
from build_johto_events import EVENT_CLASSES, event_page, ruby
from compile_sinnoh_playable_j04 import passable_point
from stage import serialize
from un01_rival_source import CT_PBS, pinned, png_dimensions, trainer_sections
from un02_bianca_mount import CONFIG, stage_bianca, unpack_source
from un02_bianca_scene import compile_events
from un02_juniper_lab import compile_lab
from un02_town_map import compile_town_map
from un02_route1_group import compile_group
from un02_capture_reward import compile_reward
from un02_accumula_center import compile_center
from un02_plasma_speech import compile_speech
from un02_n_first_battle import compile_n
from un02_starter_gift import FILE, compile_starter

ACTOR=(10,5)
APPROACH=(10,6)
SPRITE="NPC_B1W1_Bianca"
TYPE="UNOVAIAN_B1W1_BIANCA"
WEAK={"SNIVY":"OSHAWOTT","TEPIG":"SNIVY","OSHAWOTT":"TEPIG"}
KEY="UNOVA_U07_BIANCA_FIRST_BATTLE"

def compile_bianca_first(files,stock):
    data=json.loads((ROOT/"data/regions/unova-u07-nuvema-events.json").read_bytes())
    events={e["key"]:e for e in data["events"]}
    battle=events[KEY]
    require(battle["requires"]==["UNOVA_U07_STARTER_GIFT"] and battle["battle_policy"]=="ADVANCE_ON_LOSS"
            and battle["opponent_party_role"]=="RIVAL_BIANCA_WEAK_TO_PLAYER" and not battle["installed"]
            and not battle["grants_once"] and events["UNOVA_U07_CHEREN_FIRST_BATTLE"]["requires"]==[KEY],
            "Bianca BW1 progression contract drift")
    require({k:v["BIANCA"] for k,v in data["rival_starter_by_player"].items()}==WEAK,"Bianca starter contract drift")
    pbs=pinned(CT_PBS,(stock/CT_PBS).read_bytes())
    require(trainer_sections(pbs).get(TYPE)=={"Name":"Unovaian Pokemon Trainer","Gender":"Female"},
            "Bianca BW1 type source mismatch")
    for name,size in ((f"Graphics/Characters/{SPRITE}.png",(256,256)),
                      (f"Graphics/Trainers/{TYPE}.png",(160,160))):
        png_dimensions(pinned(name,(stock/name).read_bytes()),size)
    world=loads(files[FILE])
    original=deepcopy(world.attrs["@events"])
    coords={(e.attrs["@x"],e.attrs["@y"]) for e in original.values()}
    cfg=json.loads(files[CONFIG])
    arrivals={tuple(d["arrival"]) for d in cfg["prior_doors"] if d["destination"]==4000}
    require(len(coords)==2 and not ({ACTOR,APPROACH}&(coords|arrivals)),
            "Bianca overlaps the gift or the stairs")
    tiles=loads(files["Data/Tilesets.rxdata"])
    for point in (ACTOR,APPROACH):
        passable_point(world,tiles,*point)
    eid=max(original)+1
    page=event_page(script="BlueUnovaFirstBianca.play",sprite=SPRITE)
    page.attrs["@direction_fix"]=True
    world.attrs["@events"][eid]=ruby("RPG::Event",id=eid,x=ACTOR[0],y=ACTOR[1],
                                    name=b"Bianca primeira batalha BW1 QA",pages=[page])
    raw=serialize(world,EVENT_CLASSES)
    actual=loads(raw).attrs["@events"]
    require(len(actual)==3 and all(actual[k]==v for k,v in original.items())
            and actual[eid].attrs["@pages"][0].attrs["@trigger"]==0,
            "Bianca changed the stairs or starter gift")
    return {**files,FILE:raw}

def compile_through_starter(files,stock):
    for build in (compile_events,compile_lab,compile_town_map,compile_group,compile_reward,
                  compile_center,compile_speech,compile_n,compile_starter):
        files=build(files,stock)
    return files

if __name__=="__main__":
    require(os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-unova-campaign-unified"
            and os.getenv("GITHUB_REPOSITORY")=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal",
            "isolated Unova Actions only")
    root=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    stock,archive=(Path(x).resolve(strict=True) for x in sys.argv[1:])
    require(stock==root/"blue-un02-stock" and archive==root/"blue-un02-frlg.rar","expected runner-owned inputs")
    with TemporaryDirectory(dir=root,prefix="un02-bw1-bianca-first-") as folder:
        tmp=Path(folder)
        raw,_=stage_bianca(stock,tmp,unpack_source(archive,tmp))
        old=compile_through_starter(raw,stock)
        new=compile_bianca_first(old,stock)
        require(old.keys()==new.keys() and {p for p in old if old[p]!=new[p]}=={FILE},
                "Bianca changed data outside the existing bedroom")
    print("UNOVA_UN02_BIANCA_FIRST_BATTLE_COMPILED_SOURCE_ONLY",
          json.dumps({"map":4000,"weak_starter_by_choice":WEAK,"levels":5,"policy":"ADVANCE_ON_LOSS",
                      "trainer_type":TYPE,"native_tested":False,"can_install":False},sort_keys=True))
