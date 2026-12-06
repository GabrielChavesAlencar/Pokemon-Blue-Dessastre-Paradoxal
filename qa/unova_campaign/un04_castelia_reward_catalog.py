"""Audit the Castelia reward candidates and stock TM bindings."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess

from source_inventory import ROOT, loads, require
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
        move=text(attrs.get("@move"))
        if key in ("TM76","TM076","YACHEBERRY","SMOKEBALL") or move=="STRUGGLEBUG":
            entries[key]={"move":move,"pocket":attrs.get("@pocket"),"field_use":attrs.get("@field_use"),"stock_data":True}
    pbs={}
    files=sorted((stock/"PBS").glob("items*.txt"))
    require(files,"missing readable stock item data")
    for p in files:
        for block in re.split(r"(?m)^\s*\[",p.read_text(encoding="utf-8-sig"))[1:]:
            name=block.split("]",1)[0].strip()
            token=re.search(r"(?im)^\s*Move\s*=\s*([A-Z0-9_]+)",block)
            if name in ("TM76","TM076","YACHEBERRY","SMOKEBALL") or (token and token[1]=="STRUGGLEBUG"):
                pbs[name]={"file":p.name,"move":token[1] if token else None}
    moves=loads((stock/"Data"/"moves.dat").read_bytes())
    require(isinstance(moves,dict),"compiled move registry not recognized")
    primary=("POISONTAIL","STRUGGLEBUG","PURSUIT","SCREECH","SMACKDOWN","SANDATTACK",
             "RAZORLEAF","STRINGSHOT","PROTECT","TORMENT","SANDTOMB","ASSURANCE")
    variants={key:key in moves for key in ("FAINTATTACK","FEINTATTACK")}
    require(any(variants.values()),"no compiled alias for Faint Attack")
    species=loads((stock/"Data"/"species.dat").read_bytes())
    abilities=loads((stock/"Data"/"abilities.dat").read_bytes())
    require(isinstance(species,dict) and isinstance(abilities,dict),"compiled roster indices not recognized")
    verified={"moves":{key:key in moves for key in primary},"faint_attack_aliases":variants,
              "species":{key:key in species for key in ("WHIRLIPEDE","DWEBBLE","LEAVANNY","SANDILE")},
              "abilities":{key:key in abilities for key in ("POISONPOINT","STURDY","SWARM","INTIMIDATE")}}
    blue_contract=json.loads((ROOT/"data/regions/unova-g05-badges-specials-contract.json").read_bytes())
    badge=[row for row in blue_contract["badges"] if row["badge"]=="INSECT"]
    require(len(badge)==1 and blue_contract["region"]=="UNOVA","wrong Insect Badge identity")
    return {"stock_data_sha256":sha256(raw).hexdigest(),"stock_pbs_files":len(files),
            "compiled_matches":entries,"pbs_matches":pbs,"verified_engine_identifiers":verified,"insect_contract":badge[0],
            "native_tested":False,"reward_bindings_installed":0,"published":False}

if __name__=="__main__":
    require(os.getenv("GITHUB_ACTIONS")=="true" and
            os.getenv("GITHUB_REPOSITORY")=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
            os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-unova-campaign-unified","isolated Unova Actions only")
    stock=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)/"blue-unova-reward-stock"
    require(stock.resolve(strict=True)==stock,"invalid temporary source location")
    print("UNOVA_UN04_CASTELIA_STRUGGLE_BUG_REWARD_CATALOG_SOURCE_ONLY",json.dumps(audit(stock),sort_keys=True))
