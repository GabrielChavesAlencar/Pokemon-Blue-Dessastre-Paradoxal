"""Audit the Dragon Skull and Moon Stone against the pinned stock item catalog."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess

from source_inventory import loads, require
from un01_rival_source import REVISION

def text(value):
    return value.decode("utf-8",errors="strict") if isinstance(value,bytes) else value

def audit(stock):
    revision=subprocess.check_output(["git","-C",str(stock),"rev-parse","HEAD"],text=True,timeout=20).strip()
    require(revision==REVISION,"wrong source engine revision")
    file=stock/"Data"/"items.dat"
    require(0<file.stat().st_size<8_000_000,"item source bytes out of bounds")
    raw=file.read_bytes()
    catalog=loads(raw)
    require(isinstance(catalog,dict) and "HEALBALL" in catalog,"wrong compiled item catalog")
    entries={}
    for key,row in catalog.items():
        key=text(key)
        attrs=getattr(row,"attrs",{})
        name=text(attrs.get("@real_name")) or ""
        if key in ("DRAGONSKULL","MOONSTONE") or name.casefold() in ("dragon skull","moon stone"):
            entries[key]={"name":name,"pocket":attrs.get("@pocket"),
                          "flags":[text(v) for v in attrs.get("@flags",[])],
                          "field_use":attrs.get("@field_use")}
    require(entries.get("MOONSTONE",{}).get("name","").casefold()=="moon stone","Moon Stone not verified")
    return {"stock_items_hash":sha256(raw).hexdigest(),"matches":entries,
            "skull_reference_only":True,"new_item_definitions":0,"game_exe_tested":False,"published":False}

if __name__=="__main__":
    require(os.getenv("GITHUB_ACTIONS")=="true" and
            os.getenv("GITHUB_REPOSITORY")=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
            os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-unova-campaign-unified","isolated Unova Actions only")
    stock=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)/"blue-unova-reward-stock"
    require(stock.resolve(strict=True)==stock,"invalid temporary source location")
    print("UNOVA_UN04_PINWHEEL_SKULL_MOON_STONE_CATALOG_SOURCE_ONLY",json.dumps(audit(stock),sort_keys=True))
