"""Compile the BW1 first Cheren battle in the existing disposable bedroom only."""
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
from un02_starter_gift import FILE, GIFT, APPROACH as GIFT_APPROACH
from un02_bianca_first_battle import (ACTOR as BIANCA, APPROACH as BIANCA_APPROACH,
                                     compile_bianca_first, compile_through_starter)

ACTOR=(12,5)
APPROACH=(12,6)
SPRITE="NPC_B1W1_Cheren"
TYPE="UNOVAIAN_B1W1_CHEREN"
STRONG={"SNIVY":"TEPIG","TEPIG":"OSHAWOTT","OSHAWOTT":"SNIVY"}
KEY="UNOVA_U07_CHEREN_FIRST_BATTLE"

def compile_cheren_first(files,stock):
    data=json.loads((ROOT/"data/regions/unova-u07-nuvema-events.json").read_bytes())
    events={e["key"]:e for e in data["events"]}
    battle=events[KEY]
    require(battle["requires"]==["UNOVA_U07_BIANCA_FIRST_BATTLE"] and battle["battle_policy"]=="ADVANCE_ON_LOSS"
            and battle["opponent_party_role"]=="RIVAL_CHEREN_STRONG_AGAINST_PLAYER" and not battle["installed"]
            and not battle["grants_once"],"Cheren BW1 progression contract drift")
    require({k:v["CHEREN"] for k,v in data["rival_starter_by_player"].items()}==STRONG,"Cheren starter contract drift")
    pbs=pinned(CT_PBS,(stock/CT_PBS).read_bytes())
    require(trainer_sections(pbs).get(TYPE)=={"Name":"Unovaian Pokemon Trainer","Gender":"Male"},
            "Cheren BW1 type source mismatch")
    for name,size in ((f"Graphics/Characters/{SPRITE}.png",(256,256)),
                      (f"Graphics/Trainers/{TYPE}.png",(160,160))):
        png_dimensions(pinned(name,(stock/name).read_bytes()),size)
    world=loads(files[FILE])
    original=deepcopy(world.attrs["@events"])
    coords={(e.attrs["@x"],e.attrs["@y"]) for e in original.values()}
    cfg=json.loads(files[CONFIG])
    arrivals={tuple(d["arrival"]) for d in cfg["prior_doors"] if d["destination"]==4000}
    require(len(coords)==3 and {GIFT,BIANCA}<=coords
            and not ({ACTOR,APPROACH}&(coords|arrivals|{GIFT_APPROACH,BIANCA_APPROACH})),
            "Cheren overlaps the gift, Bianca, or the stairs")
    tiles=loads(files["Data/Tilesets.rxdata"])
    for point in (ACTOR,APPROACH):
        passable_point(world,tiles,*point)
    eid=max(original)+1
    page=event_page(script="BlueUnovaFirstCheren.play",sprite=SPRITE)
    page.attrs["@direction_fix"]=True
    world.attrs["@events"][eid]=ruby("RPG::Event",id=eid,x=ACTOR[0],y=ACTOR[1],
                                    name=b"Cheren primeira batalha BW1 QA",pages=[page])
    raw=serialize(world,EVENT_CLASSES)
    actual=loads(raw).attrs["@events"]
    require(len(actual)==4 and all(actual[k]==v for k,v in original.items())
            and actual[eid].attrs["@pages"][0].attrs["@trigger"]==0,
            "Cheren changed Bianca, the stairs or starter gift")
    return {**files,FILE:raw}

if __name__=="__main__":
    require(os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-unova-campaign-unified"
            and os.getenv("GITHUB_REPOSITORY")=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal",
            "isolated Unova Actions only")
    root=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    stock,archive=(Path(x).resolve(strict=True) for x in sys.argv[1:])
    require(stock==root/"blue-un02-stock" and archive==root/"blue-un02-frlg.rar","expected runner-owned inputs")
    with TemporaryDirectory(dir=root,prefix="un02-bw1-cheren-first-") as folder:
        tmp=Path(folder)
        raw,_=stage_bianca(stock,tmp,unpack_source(archive,tmp))
        old=compile_bianca_first(compile_through_starter(raw,stock),stock)
        new=compile_cheren_first(old,stock)
        require(old.keys()==new.keys() and {p for p in old if old[p]!=new[p]}=={FILE},
                "Cheren changed data outside the existing bedroom")
    print("UNOVA_UN02_CHEREN_FIRST_BATTLE_COMPILED_SOURCE_ONLY",
          json.dumps({"map":4000,"strong_starter_by_choice":STRONG,"levels":5,"policy":"ADVANCE_ON_LOSS",
                      "trainer_type":TYPE,"native_tested":False,"can_install":False},sort_keys=True))
