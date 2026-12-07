"""Audit BW1 sage reward semantics against the pinned portable engine without granting items."""
import json
import os
from pathlib import Path
import re
import subprocess

BRANCH="refs/heads/qa/mapid-unova-campaign-unified"
REPO="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal"
STOCK="ff6091b23603b3298ad72a7584b02a51e1d01c0e"
ROOT=Path(__file__).resolve().parents[2]
COMPAT={"TM04":"CALMMIND","TM08":"BULKUP","TM32":"DOUBLETEAM","TM69":"ROCKPOLISH","TM75":"SWORDSDANCE"}
HMS={"HM03":"SURF","HM05":"WATERFALL","HM06":"DIVE"}

def pbs(path):
    result={}
    current=None
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        line=line.partition("#")[0].strip()
        match=re.fullmatch(r"\[([^\]]+)\]",line)
        if match:
            current=match.group(1)
            if current in result:
                raise ValueError("duplicate PBS section "+current)
            result[current]={}
        elif "=" in line and current is not None:
            key,value=line.split("=",1)
            result[current][key.strip()]=value.strip()
    return result

def main():
    if (os.getenv("GITHUB_REPOSITORY"),os.getenv("GITHUB_REF"))!=(REPO,BRANCH):
        raise SystemExit("hosted Unova source audit only")
    stock=Path(os.environ["RUNNER_TEMP"])/"blue-unova-reward-stock"
    if subprocess.check_output(["git","-C",str(stock),"rev-parse","HEAD"],text=True).strip()!=STOCK:
        raise SystemExit("unexpected stock engine revision")
    items=pbs(stock/"PBS/items.txt")
    moves=pbs(stock/"PBS/moves.txt")
    for item,move in {**COMPAT,**HMS,"TM01":"FOCUSPUNCH"}.items():
        if move not in moves or items.get(item,{}).get("Move")!=move:
            raise SystemExit("stock mapping drift: "+item+" -> "+move)
    if "HONECLAWS" not in moves or not items.get("SUPERROD",{}).get("FieldUse"):
        raise SystemExit("the BW1 semantic reward cannot be represented on this engine")
    if any(row.get("Move")=="HONECLAWS" for row in items.values()):
        raise SystemExit("verify the alternate Hone Claws machine explicitly")
    rows=json.loads((ROOT/"data/regions/unova-g02-postgame-contracts.json").read_text())["sages"]
    actual={x["name"]:x["tm_intent"] for x in rows}
    expected={"GORM":"TM75_SWORDS_DANCE","RYOKU":"TM04_CALM_MIND","ZINZOLIN":"TM01_HONE_CLAWS",
              "BRONIUS":"TM69_ROCK_POLISH","ROOD":"TM32_DOUBLE_TEAM","GIALLO":"TM08_BULK_UP"}
    if actual!=expected or any(row["reward_granted"] for row in rows):
        raise SystemExit("unexpected BW1 sage source/reward change")
    print("UNOVA_UN11_SAGE_REWARDS_STOCK_COMPATIBILITY_SOURCE_ONLY",json.dumps({
        "compatible":COMPAT,"hms_present_but_not_proved":HMS,"super_rod_present":True,
        "stock_tm01":"FOCUSPUNCH","zinzolin_bw1_requires":"HONECLAWS",
        "requires_separate_qa_alias":True,"engine_tested":False,"items_granted":0,
        "campaign_installed":False,"published":False},sort_keys=True))

if __name__=="__main__":
    main()
