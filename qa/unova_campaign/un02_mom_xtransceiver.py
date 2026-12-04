"""Stage the BW1 Xtransceiver event without modifying the donor item catalog."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import re
import subprocess
import sys

from source_inventory import ROOT, git_blob, loads, require
from stage import serialize
from build_johto_events import EVENT_CLASSES, event_page, ruby
from compile_sinnoh_playable_j04 import passable_point
from un02_bianca_house_draft import PLACEHOLDER_PINS
from un02_bianca_mount import CONFIG, stage_bianca, unpack_source
from un02_bianca_first_battle import compile_through_starter, compile_bianca_first
from un02_cheren_first_battle import compile_cheren_first

FILE="Data/Map4001.rxdata"
ACTOR=(11,7)
APPROACH=(11,8)
ART="NPC_FRLG_Daisy_Oak"
KEY="UNOVA_U07_MOM_XTRANSCEIVER"
ITEM="XTRANSCEIVER"

def audit_item_source(stock):
    pbs=sorted((stock/"PBS").glob("items*.txt"))
    require(pbs and all(not re.search(r"x\s*transceiver",p.read_text(encoding="utf-8-sig"),re.I)
                        for p in pbs),"A stock Xtransceiver definition needs reconciliation")
    catalog=loads((stock/"Data/items.dat").read_bytes())
    require(isinstance(catalog,dict) and "TOWNMAP" in catalog and ITEM not in catalog,
            "Unexpected compiled donor item catalog")
    return {"stock_pbs_scanned":len(pbs),"stock_compiled_present":False}

def audit_project_overlays():
    files=subprocess.check_output(["git","-C",str(ROOT),"ls-files","-z","scripts","data"]).decode("utf-8").split("\0")
    definitions=[]
    for name in filter(None,files):
        if Path(name).suffix.lower() not in (".txt",".rb",".pbs",".py",".json",".yml",".yaml"):
            continue
        s=(ROOT/name).read_text(encoding="utf-8-sig",errors="replace")
        if re.search(r"^\s*\[XTRANSCEIVER\]\s*$|(?:\bid\s*:|:id\s*=>)\s*:XTRANSCEIVER\b",s,re.I|re.M):
            definitions.append(name)
    require(not definitions,"project already defines XTRANSCEIVER: "+", ".join(definitions))

def compile_xtransceiver(files,stock):
    events={e["key"]:e for e in json.loads((ROOT/"data/regions/unova-u07-nuvema-events.json").read_bytes())["events"]}
    event=events[KEY]
    require(event["requires"]==["UNOVA_U07_CHEREN_FIRST_BATTLE"] and not event["installed"]
            and event["grants_once"]==[{"category":"KEY_ITEM","token":ITEM,"amount":1}]
            and events["UNOVA_U07_VISIT_BIANCA_HOME"]["requires"]==[KEY],"BW1 handover order changed")
    p=f"Graphics/Characters/{ART}.png"
    raw=(stock/p).read_bytes()
    pin,n,_=PLACEHOLDER_PINS[p]
    require(len(raw)==n and git_blob(raw)==pin,"unverified mother sprite")
    m=loads(files[FILE])
    before=deepcopy(m.attrs["@events"])
    cfg=json.loads(files[CONFIG])
    doors=[d for d in cfg["prior_doors"] if d["source"]==4001 or d["destination"]==4001]
    reserved={tuple(d["arrival"]) for d in doors if d["destination"]==4001}
    coords={(e.attrs["@x"],e.attrs["@y"]) for e in before.values()}
    require(len(doors)==4 and len(before)==2 and not ({ACTOR,APPROACH}&(reserved|coords)),
            "mother overlaps an existing door or landing")
    tiles=loads(files["Data/Tilesets.rxdata"])
    for point in (ACTOR,APPROACH):
        passable_point(m,tiles,*point)
    i=max(before)+1
    page=event_page(sprite=ART,script="BlueUnovaMomXtransceiver.play")
    m.attrs["@events"][i]=ruby("RPG::Event",id=i,x=ACTOR[0],y=ACTOR[1],name=b"Mae BW1 Xtransceiver QA",pages=[page])
    binary=serialize(m,EVENT_CLASSES)
    after=loads(binary).attrs["@events"]
    require(len(after)==3 and all(k in after and after[k]==v for k,v in before.items())
            and after[i].attrs["@pages"][0].attrs["@trigger"]==0,"existing house events changed")
    return {**files,FILE:binary}

if __name__=="__main__":
    require(os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-unova-campaign-unified"
            and os.getenv("GITHUB_REPOSITORY")=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal",
            "isolated Unova Actions only")
    root=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    stock,archive=(Path(x).resolve(strict=True) for x in sys.argv[1:])
    require(stock==root/"blue-un02-stock" and archive==root/"blue-un02-frlg.rar","expected runner-owned inputs")
    audit_project_overlays()
    report=audit_item_source(stock)
    with TemporaryDirectory(dir=root,prefix="un02-bw1-xtransceiver-") as folder:
        tmp=Path(folder)
        raw,_=stage_bianca(stock,tmp,unpack_source(archive,tmp))
        old=compile_cheren_first(compile_bianca_first(compile_through_starter(raw,stock),stock),stock)
        new=compile_xtransceiver(old,stock)
        require(old.keys()==new.keys() and {p for p in old if old[p]!=new[p]}=={FILE},
                "Xtransceiver stage changed another file")
    print("UNOVA_UN02_MOM_XTRANSCEIVER_COMPILED_SOURCE_ONLY",
          json.dumps({**report,"map":4001,"actor":ACTOR,"approach":APPROACH,"item":ITEM,
                      "native_tested":False,"can_install":False},sort_keys=True))
