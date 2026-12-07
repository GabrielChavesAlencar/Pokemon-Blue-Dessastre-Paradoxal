"""Inventory the actual stock Fly entry points without enabling Fly or opening a map."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import zlib

from source_inventory import loads,require
from un01_rival_source import REVISION

def main(stock):
    version=subprocess.check_output(["git","-C",str(stock),"rev-parse","HEAD"],text=True,timeout=20).strip()
    require(version==REVISION,"wrong stock revision")
    path=stock/"Data"/"Scripts.rxdata"
    raw=path.read_bytes()
    require(0<len(raw)<16_000_000,"wrong engine script archive")
    records=loads(raw)
    require(isinstance(records,list),"wrong script list")
    targets=("pbCanFly?","pbFlyToNewLocation","pbChooseFlyDestination")
    out={}
    for _,title,encoded in records:
        if not encoded:
            continue
        txt=zlib.decompress(encoded).decode("utf-8",errors="replace")
        for k in targets:
            m=re.search(r"(?m)^ *def "+re.escape(k)+r"(?:[\s(]|$)",txt)
            if not m:
                continue
            lines=txt[m.start():].splitlines()
            method=[]
            for line in lines[:180]:
                if method and re.match(r"^ *def ",line):
                    break
                method.append(line)
            joined="\n".join(method)
            out[k]={"script":title.decode("utf-8",errors="replace") if isinstance(title,bytes) else str(title),
                    "driver_references":sorted(set(re.findall(r"\b(?:pb[A-Za-z][A-Za-z_]+|fly_destination|can_fly|visitedMaps|check_map_transfer|BADGE_FOR_FLY)\b",joined))),
                    "contains_native_transfer":"transfer_player" in joined,
                    "affected_by_debug":"$DEBUG" in joined,"checks_badges":"BADGE_FOR_FLY" in joined,
                    "touches_party_or_bag":"$bag" in joined or "$player" in joined}
    require(out,"stock Fly method inventory unavailable")
    print("UNOVA_UN07_STOCK_FLY_TRAVEL_API_SOURCE_ONLY",json.dumps({
        "script_archive_sha256":sha256(raw).hexdigest(),"found":out,"engine_tested":False,
        "fly_active":False,"global_policy_changed":False,"published":False},sort_keys=True))

if __name__=="__main__":
    require(os.getenv("GITHUB_ACTIONS")=="true" and
            os.getenv("GITHUB_REPOSITORY")=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
            os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-unova-campaign-unified","isolated Unova Actions only")
    path=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)/"blue-unova-reward-stock"
    require(path.resolve(strict=True)==path,"invalid disposable stock location")
    main(path)
