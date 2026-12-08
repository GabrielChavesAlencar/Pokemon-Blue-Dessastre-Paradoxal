"""Rerun original offline gift regression; inspect/run exact stock interpreter methods separately."""
import base64
import json
import os
from pathlib import Path
import re
import subprocess
import sys

from unova_bw1_xtransceiver_registry import BRANCH, DONOR, ROOT, blob, compiled_scripts, git, require, record, RECORD
from unova_bw1_xtr_receive_offline import AUTHOR, SCRIPTS_BLOB, SCENE_BLOB, SHOES_BLOB

REPLAY = "qa/mapid_lab/unova_bw1_xtr_receive_offline.rb"
REPLAY_PIN = "4e0b7d4ef6f0d47a988eb058d5c31c77727ca6b7"
PYTHON_REPLAY = "qa/mapid_lab/unova_bw1_xtr_receive_offline.py"
PYTHON_REPLAY_PIN = "4c634f7965e25d72f260f526b4c2925a59ccf647"


def main():
    require(os.name == "posix" and os.getenv("GITHUB_ACTIONS") == "true" and os.getenv("GITHUB_REF") == BRANCH
            and os.getenv("RUNNER_ENVIRONMENT") == "github-hosted", "hosted Linux detached audit only")
    donor = Path(os.environ["RUNNER_TEMP"]).resolve(strict=True) / "blue-unova-xtr-gift.git"
    author = ROOT / "_unova-author"
    require(git(donor,"rev-parse","FETCH_HEAD").decode().strip() == DONOR and
            git(author,"rev-parse","HEAD").decode().strip() == AUTHOR and
            blob((ROOT/REPLAY).read_bytes()) == REPLAY_PIN and
            blob((ROOT/PYTHON_REPLAY).read_bytes()) == PYTHON_REPLAY_PIN, "offline proof pins changed")
    subprocess.run([sys.executable, str(ROOT/PYTHON_REPLAY)],check=True,timeout=60)
    stock = git(donor, "cat-file", "blob", DONOR + ":Data/Scripts.rxdata")
    require(blob(stock)==SCRIPTS_BLOB, "stock archive changed")
    scripts = list(compiled_scripts(stock))

    def get(*criteria):
        match = [script for _,script in scripts if all(x in script for x in criteria)]
        require(len(match)==1, "stock interpreter owner ambiguous or absent: " + repr(criteria))
        return match[0]

    interpreter = get("class Interpreter", "def setup(list, event_id", "def get_self", "def execute_script")
    require("setup(event.list, event.id, event.map.map_id)" in interpreter and
            "return get_character(0)" in interpreter and "@list = list" in interpreter,
            "stock event custody differs")
    commands = get("class Interpreter", "def command_355", "execute_script(script)")
    ui_sources = [src for _,src in scripts if
                  re.search(r"(?m)^[ \t]*def[ \t]+pbMapInterpreter(?:[ \t]*\([ \t]*\))?[ \t]*(?:\r?$|#|;)", src)
                  and "map_interpreter" in src]
    require(len(ui_sources)==1, "stock main map interpreter accessor absent or ambiguous")
    messages = ui_sources[0]
    def authored(name, sha):
        raw = (author/"qa/unova_campaign"/name).read_bytes()
        require(blob(raw)==sha,"authored source pin changed")
        return raw.decode()

    bag = get("class PokemonBag", "def add(item, qty")
    storage = get("module ItemStorageHelper", "def self.add(items,")
    p = {"interpreter":interpreter,"interpreter_commands":commands,"messages":messages,
         "items": get("class Item","def self.icon_filename(", "def portion_name"),
         "gift":get("def pbReceiveItem(","$bag.add"),"bag":bag,"storage":storage,
         "string":get("class String","def starts_with_vowel?"),
         "candidate": record(RECORD.read_bytes()),"scene":authored("un02_bianca_scene.rb",SCENE_BLOB),
         "shoes":authored("un02_route2_shoes.rb",SHOES_BLOB)}
    fixture = ROOT/"qa/mapid_lab/unova_bw1_mom_hardened_fixture.rb"
    def launch(mode, witness=None):
        p.update(mode=mode,witness=witness)
        q = subprocess.run(["ruby", str(fixture)], input=json.dumps(p), text=True,
                           stdout=subprocess.PIPE, check=True,timeout=25)
        return json.loads(q.stdout)

    first = launch("hardened")
    witness = first.pop("memory_witness")
    require(0 < len(base64.b64decode(witness,validate=True)) < 8192,"bad synthetic memory snapshot")
    after = launch("hardened_relaunch", witness)
    print("UNOVA_BW1_MOM_AUTHENTIC_INTERPRETER_AND_BAG_SOURCE_ONLY",json.dumps(
          {"action_candidate":[4001,3,0],"first":first,"relaunch":after,"prior_offline_gift_regression":True,
           "current_mounted_preimage_verified":False,"historical_rival_receipts_verified":False,
           "actual_map_modified":False,"runtime_item_registered":False,"game_launched":False,
           "user_save_read":False,"runtime_install_allowed":False},sort_keys=True))


if __name__=="__main__":
    main()
