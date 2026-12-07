"""Read-only stock capture and storage identifiers; never run or set an encounter."""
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
    ver=subprocess.check_output(["git","-C",str(stock),"rev-parse","HEAD"],text=True,timeout=20).strip()
    require(ver==REVISION,"unexpected engine")
    section=(stock/"Data"/"Scripts.rxdata").read_bytes()
    require(0<len(section)<16_000_000,"wrong script table")
    declared={}
    wanted=("pbThrowPokeBall","pbStorePokemon","pbRecordAndStoreCaughtPokemon","pbStoreCaught",
            "pbStoreCaughtPokemon","pbBoxesFull?","pbFirstFreePos","pbCheckBattleAllowed")
    for _,label,fragment in loads(section):
        if not fragment:
            continue
        name=label.decode("utf-8",errors="replace") if isinstance(label,bytes) else str(label)
        code=zlib.decompress(fragment).decode("utf-8",errors="replace")
        for key in wanted:
            if re.search(r"(?m)^ *def (?:(?:self|[\w:]+)\.)?"+re.escape(key)+r"(?:[\s(]|$)",code):
                declared.setdefault(key,[]).append(name)
    require("pbThrowPokeBall" in declared and any("Store" in k for k in declared),"stock capture/store APIs absent")
    print("UNOVA_UN09_STOCK_CAPTURE_AND_STORE_API_SOURCE_ONLY",json.dumps({
        "script_sha256":sha256(section).hexdigest(),"registered_identifiers":declared,
        "native_tested":False,"encounter_enabled":False,"capture_verified":False,
        "castle_mounted":False,"published":False},sort_keys=True))

if __name__=="__main__":
    require(os.getenv("GITHUB_ACTIONS")=="true" and
            os.getenv("GITHUB_REPOSITORY")=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
            os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-unova-campaign-unified","isolated Unova Actions only")
    folder=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)/"blue-unova-reward-stock"
    require(folder.resolve(strict=True)==folder,"unexpected scratch checkout")
    main(folder)
