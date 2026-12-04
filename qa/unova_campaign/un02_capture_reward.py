"""Inspect the pinned Decades battle API and rehearse only the post-demonstration reward."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import re
import sys
import zlib
from source_inventory import ROOT, git_blob, loads, require
from stage import serialize
from build_johto_events import EVENT_CLASSES, event_page, ruby
from compile_sinnoh_playable_j04 import passable_point
from un02_bianca_house_draft import PLACEHOLDER_PINS
from un02_bianca_mount import CONFIG, stage_bianca, unpack_source
from un02_bianca_scene import compile_events
from un02_juniper_lab import compile_lab
from un02_town_map import compile_town_map
from un02_route1_group import compile_group

SCRIPT_PIN="45a274306e513d760670d6b01803d9b12d797ce97efb388bbde6f73c18a52bda"
TARGET="Data/Map4004.rxdata"
ACTOR=(10,15)
APPROACH=(10,16)
ART="NPC_DPP_Professor_Oak"
NATIVE_METHODS=("pbBattleTutorial","pbCatchTutorial","pbThrowPokeBall","pbThrow","pbThrowSuccess",
                "pbStorePokemon","pbStartBattle","pbSetBattleRule","pbStartScene","pbAddPokemonSilent",
                "pbOnAllBattlersFainted","pbAnimation","pbEndBattle","pbStartBattleSendOut",
                "pbStartBattleCore","pbRecordAndStoreCaughtPokemon","pbWildBattle","pbSetUpSides",
                "pbDisplayMessage","pbDisplayPausedMessage","pbDisplayBriefMessage","pbGainExp")

def inspect_api(stock):
    data=(stock/"Data/Scripts.rxdata").read_bytes()
    require(sha256(data).hexdigest()==SCRIPT_PIN,"unexpected Decades Scripts digest")
    scripts=loads(data)
    require(type(scripts) is list and 200<=len(scripts)<=4000,"unexpected script table")
    matches={name:[] for name in NATIVE_METHODS}
    tutorial_sections=[]
    for _tag,label,compressed in scripts:
        if not compressed:
            continue
        dec=zlib.decompressobj()
        raw=dec.decompress(compressed,2_000_000)
        require(dec.eof and not dec.unconsumed_tail,"oversized engine script")
        title=label.decode("utf-8",errors="replace")
        text=raw.decode("utf-8",errors="replace")
        if re.search(r"capture.tutorial|catching.tutorial|battle.tutorial",text,re.I):
            tutorial_sections.append(title)
        for name in NATIVE_METHODS:
            match=re.search(r"^\s*def\s+(?:self\.)?"+name+r"\b[^\r\n]{0,130}",text,re.M)
            if match:
                matches[name].append({"section":title,"signature":match[0].strip()})
    require(all(matches[k] for k in ("pbSetUpSides","pbStartBattleSendOut","pbThrowPokeBall","pbThrowSuccess","pbEndBattle")),
            "required native demo engine methods missing")
    return {"searched_sections":len(scripts), "method_definitions":matches,
            "tutorial_keyword_sections":tutorial_sections, "engine_demo_verified":False}

def compile_reward(files,stock):
    doc=json.loads((ROOT/"data/regions/unova-u07-nuvema-events.json").read_bytes())
    by_key={e["key"]:e for e in doc["events"]}
    row=by_key["UNOVA_U07_JUNIPER_CAPTURE_TUTORIAL"]
    require(row["requires"]==["UNOVA_U07_ROUTE1_GROUP"] and not row["installed"] and
            row["grants_once"]==[{"category":"ITEM","token":"POKE_BALL","amount":5}],
            "capture tutorial reward contract changed")
    path=f"Graphics/Characters/{ART}.png"
    raw=(stock/path).read_bytes()
    blob,size,_=PLACEHOLDER_PINS[path]
    require(len(raw)==size and git_blob(raw)==blob,"unverified temporary Juniper asset")
    world=loads(files[TARGET])
    prior=deepcopy(world.attrs["@events"])
    coords={(e.attrs["@x"],e.attrs["@y"]) for e in prior.values()}
    cfg=json.loads(files[CONFIG])
    landings={tuple(d["arrival"]) for d in cfg["prior_doors"] if d["destination"]==4004}
    require(len(coords)==6 and not ({ACTOR,APPROACH}&(coords|landings)),"Juniper overlaps prior Route 1 events")
    tiles=loads(files["Data/Tilesets.rxdata"])
    for p in (ACTOR,APPROACH):
        passable_point(world,tiles,*p)
    i=max(prior)+1
    page=event_page(sprite=ART,script="BlueUnovaCaptureTutorial.play")
    world.attrs["@events"][i]=ruby("RPG::Event",id=i,x=ACTOR[0],y=ACTOR[1],
                                   name=b"Juniper Captura BW1 QA",pages=[page])
    mounted=serialize(world,EVENT_CLASSES)
    parsed=loads(mounted).attrs["@events"]
    require(len(parsed)==7 and all(parsed[k]==v for k,v in prior.items()) and
            parsed[i].attrs["@pages"][0].attrs["@trigger"]==0,"prior Route 1 event drift")
    return {**files,TARGET:mounted}

if __name__=="__main__":
    require(os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-unova-campaign-unified"
            and os.getenv("GITHUB_REPOSITORY")=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal","isolated Unova Actions only")
    root=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    stock,archive=(Path(x).resolve(strict=True) for x in sys.argv[1:])
    require(stock==root/"blue-un02-stock" and archive==root/"blue-un02-frlg.rar","expected runner-owned inputs")
    with TemporaryDirectory(dir=root,prefix="un02-capture-reward-") as folder:
        scratch=Path(folder)
        files,_=stage_bianca(stock,scratch,unpack_source(archive,scratch))
        prior=compile_group(compile_town_map(compile_lab(compile_events(files,stock),stock),stock),stock)
        new=compile_reward(prior,stock)
        require({p for p in prior if prior[p]!=new[p]}=={TARGET},"capture reward changed other maps")
    print("UNOVA_UN02_CAPTURE_REWARD_COMPILED_SOURCE_ONLY",
          json.dumps({"map":4004,"reward":"5 POKEBALL","demonstration_required":True,
                      "native_tested":False,"can_install":False,"battle_api":inspect_api(stock)},sort_keys=True))
