"""Stage a single BW1 starter gift in the disposable bedroom; leave Canal untouched."""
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
from un02_bianca_mount import CONFIG, stage_bianca, unpack_source
from un02_bianca_scene import compile_events
from un02_juniper_lab import compile_lab
from un02_town_map import compile_town_map
from un02_route1_group import compile_group
from un02_capture_reward import compile_reward
from un02_accumula_center import compile_center
from un02_plasma_speech import compile_speech
from un02_n_first_battle import compile_n

FILE="Data/Map4000.rxdata"
GIFT=(8,5)
APPROACH=(8,6)
ART="Object ball"
OPTIONS=["SNIVY","TEPIG","OSHAWOTT"]

def compile_starter(files,stock):
    data=json.loads((ROOT/"data/regions/unova-u07-nuvema-events.json").read_bytes())
    by_key={e["key"]:e for e in data["events"]}
    key="UNOVA_U07_STARTER_GIFT"
    gift=by_key[key]
    require(gift["kind"]=="choice" and gift["starter_options"]==OPTIONS and not gift["requires"]
            and not gift["installed"],"BW1 starter contract drift")
    require(by_key["UNOVA_U07_BIANCA_FIRST_BATTLE"]["requires"]==[key],"Bianca must follow the gift")
    raw=(stock/f"Graphics/Characters/{ART}.png").read_bytes()
    require(len(raw)==1118 and git_blob(raw)=="75bea291f75b6ce2ba9c03fd93cc9c060a9b9e7b","unverified stock gift art")
    pb=(stock/"PBS/pokemon.txt").read_text(encoding="utf-8-sig")
    require(all(re.search(rf"^\[{name}\]\s*$",pb,re.M) for name in OPTIONS),"missing BW1 stock species")
    world=loads(files[FILE])
    original=deepcopy(world.attrs["@events"])
    coords={(event.attrs["@x"],event.attrs["@y"]) for event in original.values()}
    cfg=json.loads(files[CONFIG])
    arrivals={tuple(d["arrival"]) for d in cfg["prior_doors"] if d["destination"]==4000}
    require(len(coords)==1 and not ({GIFT,APPROACH}&(coords|arrivals)),"gift overlaps the bedroom stairs")
    tiles=loads(files["Data/Tilesets.rxdata"])
    for p in (GIFT,APPROACH):
        passable_point(world,tiles,*p)
    e=max(original)+1
    page=event_page(script="BlueUnovaStarterGift.play",sprite=ART)
    page.attrs["@direction_fix"]=True
    world.attrs["@events"][e]=ruby("RPG::Event",id=e,x=GIFT[0],y=GIFT[1],name=b"Presente inicial BW1 QA",pages=[page])
    raw=serialize(world,EVENT_CLASSES)
    events=loads(raw).attrs["@events"]
    require(len(events)==2 and all(events[k]==v for k,v in original.items()) and
            events[e].attrs["@pages"][0].attrs["@trigger"]==0,"starter gift changed existing bedroom stairs")
    return {**files,FILE:raw}

if __name__=="__main__":
    require(os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-unova-campaign-unified"
            and os.getenv("GITHUB_REPOSITORY")=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal","isolated Unova Actions only")
    root=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    stock,archive=(Path(x).resolve(strict=True) for x in sys.argv[1:])
    require(stock==root/"blue-un02-stock" and archive==root/"blue-un02-frlg.rar","expected runner-owned inputs")
    with TemporaryDirectory(dir=root,prefix="un02-bw1-starter-") as folder:
        tmp=Path(folder)
        raw,_=stage_bianca(stock,tmp,unpack_source(archive,tmp))
        old=compile_n(compile_speech(compile_center(compile_reward(compile_group(compile_town_map(
            compile_lab(compile_events(raw,stock),stock),stock),stock),stock),stock),stock),stock)
        new=compile_starter(old,stock)
        require({p for p in old if old[p]!=new[p]}=={FILE},"starter changed another map")
    print("UNOVA_UN02_BW1_STARTER_COMPILED_SOURCE_ONLY",
          json.dumps({"map":4000,"levels":5,"choices":OPTIONS,"canal_changed":False,
                      "native_tested":False,"can_install":False},sort_keys=True))
