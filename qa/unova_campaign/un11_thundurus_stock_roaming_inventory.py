"""Read the exact BW1-compatible roaming hooks in the stock engine, without starting encounters."""
import json
import os
from pathlib import Path
import re
import subprocess
import zlib

from source_inventory import ROOT,loads,require
from un01_rival_source import REVISION

ROUTES={"route_07":4052,"mistralton_city":4032,"route_06":4051}

def main(stock):
    require(subprocess.check_output(["git","-C",str(stock),"rev-parse","HEAD"],text=True,timeout=20).strip()==REVISION,
            "unexpected roaming source revision")
    packed=(stock/"Data"/"Scripts.rxdata").read_bytes()
    require(0<len(packed)<16_000_000,"script archive too large")
    matches=[]
    for _,label,block in loads(packed):
        if not block:
            continue
        body=zlib.decompress(block).decode("utf-8",errors="replace")
        if re.search(r"(?m)^def pbRoamPokemonOne\(",body):
            matches.append([label.decode("utf-8",errors="replace") if isinstance(label,bytes) else str(label),body])
    require(len(matches)==1,"expected one source section for roaming")
    label,src=matches[0]
    hooks=["on_enter_map","on_wild_species_chosen","on_calling_wild_battle",
           "pbRoamingPokemonBattle","WildBattle.start_core","roamPokemonCaught","roamPosition"]
    require(all(k in src for k in hooks),"stock roaming hooks changed")
    source=(stock/"PBS"/"pokemon.txt").read_text(encoding="utf-8-sig")
    pack=(stock/"PBS"/"pokemon_base_Gen_9_Pack.txt").read_text(encoding="utf-8-sig")
    thundurus=bool(re.search(r"(?m)^\[THUNDURUS\]\s*$",source+"\n"+pack))
    require(thundurus,"Thundurus missing from the pinned species data")
    registry=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    for slug,mid in ROUTES.items():
        row=registry["unova:bw:"+slug]
        require((row["state"],row["owner"],row["id"])==("reserved","unova",mid),"unexpected proposed roaming path")
    print("UNOVA_UN11_STOCK_ROAMING_HOOKS_THUNDURUS_SOURCE_ONLY",json.dumps({
        "stock_section":label,"observed_hooks":hooks,"thundurus_stock_species":True,
        "white_natural_species":"THUNDURUS","tornadus_wild_active":False,
        "route_references":ROUTES,"engine_tested":False,"roamer_active":False,
        "capture_executed":False,"published":False},sort_keys=True))

if __name__=="__main__":
    require(os.getenv("GITHUB_ACTIONS")=="true" and
            os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-unova-campaign-unified" and
            os.getenv("GITHUB_REPOSITORY")=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal","isolated branch only")
    main(Path(os.environ["RUNNER_TEMP"]).resolve()/"blue-unova-reward-stock")
