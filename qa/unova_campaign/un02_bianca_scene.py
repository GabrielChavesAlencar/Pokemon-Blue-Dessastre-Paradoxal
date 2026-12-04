"""Compile only BW1 Bianca scene events on the already-proven disposable house."""
from copy import deepcopy
from hashlib import sha256
import json

from source_inventory import require, loads, ROOT
from un02_bianca_mount import CANDIDATE_ID
from un02_bianca_house_draft import ACTORS, ARRIVAL, DOOR, PLAYER_SCENE
from stage import serialize
from build_johto_events import EVENT_CLASSES, event_page, command, ruby
from compile_sinnoh_playable_j04 import passable_point

FILE = f"Data/Map{CANDIDATE_ID}.rxdata"
SCENE_ART = {
    "NPC_B1W1_Bianca":"340f5154d02c6d18928cad5a7e1fa38596579805b6d506a01d8fe378d50e90c7",
}
# Bind the exact existing placeholder through the prior git-blob pin.
from un02_bianca_house_draft import PLACEHOLDER_PINS
from source_inventory import git_blob
FATHER = "NPC_FRLG_Gentleman"
BIANCA = "NPC_B1W1_Bianca"
CUE_COMMAND = "BlueUnovaBiancaScene.play"

def verify_order():
    doc = json.loads((ROOT/"data/regions/unova-u07-nuvema-events.json").read_bytes())
    ev = {e["key"]:e for e in doc["events"]}
    visit = ev["UNOVA_U07_VISIT_BIANCA_HOME"]
    require(visit["requires"]==["UNOVA_U07_MOM_XTRANSCEIVER"] and not visit["grants_once"]
            and visit["installed"] is False, "Bianca visit contract drift")
    require(ev["UNOVA_U07_JUNIPER_LAB_POKEDEX"]["requires"]==[visit["key"]],
            "Lab prereq no longer follows the visit")

def compile_events(files, stock):
    verify_order()
    for name in (BIANCA,FATHER):
        p=f"Graphics/Characters/{name}.png"
        data=(stock/p).read_bytes()
        check=(sha256(data).hexdigest()==SCENE_ART[name] if name in SCENE_ART else
               git_blob(data)==PLACEHOLDER_PINS[p][0] and len(data)==PLACEHOLDER_PINS[p][1])
        require(check,"unverified scene art: "+name)
    houses=loads(files[FILE])
    tiles=loads(files["Data/Tilesets.rxdata"])
    events=houses.attrs["@events"]
    require(len(events)==1, "expected one existing return door")
    original=deepcopy(events)
    additions=[
        ("Bianca BW1",ACTORS["UNOVA_NPC_BIANCA"],BIANCA),
        ("Pai de Bianca",ACTORS["UNOVA_NPC_BIANCA_FATHER"],FATHER),
        ("Cena BW1",PLAYER_SCENE,""),
    ]
    cells=[p for _,p,_ in additions]
    require(len(set(cells))==3 and not (set(cells)&{ARRIVAL,DOOR}),"scene blocks return")
    for name,coords,sprite in additions:
        passable_point(houses,tiles,*coords)
        if sprite:
            page=event_page(script=CUE_COMMAND,sprite=sprite)
            page.attrs["@list"]=[command(0)]
        else:
            page=event_page(script=CUE_COMMAND)
            page.attrs.update({"@trigger":1,"@through":True})
        ident=max(events)+1
        events[ident]=ruby("RPG::Event",id=ident,name=name.encode("ascii"),
                           x=coords[0],y=coords[1],pages=[page])
    compiled=serialize(houses,EVENT_CLASSES)
    loaded=loads(compiled).attrs["@events"]
    require(all(loaded[k]==v for k,v in original.items()) and len(loaded)==4,"existing return door changed")
    require(loaded[max(loaded)].attrs["@pages"][0].attrs["@trigger"]==1,"scene trigger not serialized")
    return {**files,FILE:compiled}

if __name__ == "__main__":
    import os
    from pathlib import Path
    import sys
    from tempfile import TemporaryDirectory
    from un02_bianca_mount import stage_bianca, unpack_source
    require(os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-unova-campaign-unified"
            and os.getenv("GITHUB_REPOSITORY")=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal",
            "isolated Unova Actions only")
    runner=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    stock,archive=(Path(x).resolve(strict=True) for x in sys.argv[1:])
    require(stock==runner/"blue-un02-stock" and archive==runner/"blue-un02-frlg.rar","expected runner-owned inputs")
    with TemporaryDirectory(dir=runner,prefix="un02-bw1-scene-") as tmp:
        scratch=Path(tmp)
        files, report=stage_bianca(stock,scratch,unpack_source(archive,scratch))
        updated=compile_events(files,stock)
        require({k for k in files if files[k]!=updated.get(k)}=={FILE},"scene changed another map")
    print("UNOVA_UN02_BIANCA_FATHER_SCENE_COMPILED_SOURCE_ONLY",
          json.dumps({"stage":report,"new_events":3,"changes_outside_house":0,
                      "native_scene_tested":False,"can_install":False},sort_keys=True))
