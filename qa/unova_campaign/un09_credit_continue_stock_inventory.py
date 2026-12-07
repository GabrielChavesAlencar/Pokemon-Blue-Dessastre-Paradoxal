"""Inventory exact native credits and save-menu hooks without entering either scene."""
import json
import os
from pathlib import Path
import re
import subprocess
import zlib

from source_inventory import loads, require
from un01_rival_source import REVISION


def main(game):
    require(subprocess.check_output(["git","-C",str(game),"rev-parse","HEAD"],text=True,timeout=20).strip()==REVISION,
            "wrong stock revision")
    credits={}
    raw=(game/"Data"/"Scripts.rxdata").read_bytes()
    require(0<len(raw)<16_000_000,"unexpected stock script archive")
    scenes=[]
    for _,label,src in loads(raw):
        if not src:
            continue
        source=zlib.decompress(src).decode("utf-8",errors="replace")
        if re.search(r"(?m)^class Scene_Credits\b",source):
            name=label.decode("utf-8",errors="replace") if isinstance(label,bytes) else str(label)
            scenes.append(name)
            credits={"start_clock":"@timer_start" in source,
                     "exit_flag":"creditsPlayed" in source,
                     "scroll_state":"@realOY" in source,
                     "text_sprites":"@credit_sprites" in source,
                     "main_and_update":all(re.search(r"(?m)^\s*def "+re.escape(k)+r"(?:[\s(]|$)",source) for k in ("main","update","last?"))}
    plugin=game/"Plugins"/"Auto Multi Save"/"Auto Multi Save.rb"
    menu=plugin.read_text(encoding="utf-8-sig")
    features={name:bool(re.search(r"(?m)^\s*def "+re.escape(name)+r"\b",menu))
              for name in ("pbStartLoadScreen","pbChoose","load_save_file")}
    require(len(scenes)==1 and credits.get("exit_flag") and all(features.values()) and
            "Game.load(@save_data)" in menu and "File A" in menu,"unexpected stock credits or load-menu API")
    print("UNOVA_UN09_STOCK_CREDITS_CONTINUE_SOURCE_ONLY",json.dumps({
        "stock_credits":scenes[0],"credits_hooks":credits,"manual_continue_hooks":features,
        "native_continue_calls_game_load":True,"menus_opened":0,"credits_shown":False,
        "engine_tested":False,"campaign_active":False,"published":False},sort_keys=True))


if __name__=="__main__":
    require(os.getenv("GITHUB_ACTIONS")=="true" and
            os.getenv("GITHUB_REPOSITORY")=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
            os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-unova-campaign-unified","isolated Unova Actions only")
    folder=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)/"blue-unova-reward-stock"
    require(folder.resolve(strict=True)==folder,"unexpected scratch checkout")
    main(folder)
