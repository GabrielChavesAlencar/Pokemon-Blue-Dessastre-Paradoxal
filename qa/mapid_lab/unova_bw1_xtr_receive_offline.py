"""Print behavioral evidence from exact donor functions in a synthetic Ruby process."""
import base64
import json
import os
from pathlib import Path
import re
import subprocess

from unova_bw1_xtransceiver_registry import BRANCH, DONOR, ROOT, blob, compiled_scripts, git, require, record, RECORD

AUTHOR = "2bc0738373347c90df48e13481d2ef05a7dc2d12"
SCRIPTS_BLOB = "0b86c9e18e2cfbda692d6d1ce3c3e5bf178f6c35"
FALLBACK_ICON = "6f2ba9931c379fec9bdb953ce50104ca08f99d57"
SHOES_BLOB = "c7b0aead324644aab37b6f72406ded09e576578a"
SCENE_BLOB = "01e8252e64ae6599c7438b4fbb8b55ecf671ec11"
N_BLOB = "e116c9403e0fb1b6f20511cf4680e22eae61b405"


def main():
    require(os.name == "posix" and os.getenv("GITHUB_ACTIONS") == "true" and
            os.getenv("RUNNER_ENVIRONMENT") == "github-hosted" and os.getenv("GITHUB_REF") == BRANCH,
            "hosted Linux OFFLINE TEST ONLY")
    donor = Path(os.environ["RUNNER_TEMP"]).resolve(strict=True) / "blue-unova-xtr-gift.git"
    author = ROOT / "_unova-author"
    require(git(donor, "rev-parse", "FETCH_HEAD").decode().strip() == DONOR and
            git(author, "rev-parse", "HEAD").decode().strip() == AUTHOR, "wrong detached provenance")

    raw = git(donor, "cat-file", "blob", DONOR + ":Data/Scripts.rxdata")
    require(blob(raw) == SCRIPTS_BLOB, "native script archive changed")
    icon = git(donor, "cat-file", "blob", DONOR + ":Graphics/Items/000.png")
    require(blob(icon) == FALLBACK_ICON and icon.startswith(b"\x89PNG\r\n\x1a\n"), "stock fallback absent")
    require(git(donor, "ls-tree", DONOR, "Graphics/Items/XTRANSCEIVER.png") == b"", "exact icon now present")
    source = list(compiled_scripts(raw))

    def choose(*keys):
        found = [code for _, code in source if all(k in code for k in keys)]
        require(len(found) == 1, "exact original method owner missing or ambiguous: " + repr(keys))
        return found[0]

    def authored(name, pin):
        raw = (author / "qa/unova_campaign" / name).read_bytes()
        require(blob(raw) == pin, "authored source changed: " + name)
        return raw.decode()

    gift = choose("def pbReceiveItem(", "$bag.add")
    require(gift.count("def pbReceiveItem(") == 1, "ambiguous stock gift method")
    items = choose("class Item", "def self.icon_filename(", "def portion_name")
    bag = choose("class PokemonBag", "def add(item, qty")
    storage = choose("module ItemStorageHelper", "def self.add(items,")
    scene = authored("un02_bianca_scene.rb", SCENE_BLOB)
    shoes = authored("un02_route2_shoes.rb", SHOES_BLOB)
    n_source = authored("un02_n_first_battle.rb", N_BLOB)
    require(re.search(r'^\s*DONE = "UNOVA_U07_N_FIRST_BATTLE"\.freeze$', n_source, re.M),
            "pinned N witness key changed")
    pbs = record(RECORD.read_bytes())
    string_helpers = choose("class String", "def starts_with_vowel?")
    payload = {"gift": gift, "items": items, "bag": bag, "storage": storage, "scene": scene, "string": string_helpers,
               "shoes": shoes, "candidate": pbs}
    runner = ROOT / "qa/mapid_lab/unova_bw1_xtr_receive_offline.rb"
    def launch(mode, witness=None):
        payload.update(mode=mode, disposable_snapshot=witness)
        child = subprocess.run(["ruby", str(runner)], input=json.dumps(payload), text=True,
                               stdout=subprocess.PIPE, check=True, timeout=20)
        return json.loads(child.stdout)

    first = launch("exercise")
    witness = first.pop("disposable_snapshot")
    require(0 < len(base64.b64decode(witness, validate=True)) < 8192, "invalid disposable memory snapshot")
    second = launch("relaunch", witness)
    require(first["pid"] != second["pid"] and first.pop("bag_qty") == second.pop("bag_qty") == 1, "no separate launch")
    del first["pid"]
    del second["pid"]
    print("UNOVA_BW1_XTRANSCEIVER_EXACT_METHODS_OFFLINE_TEST_ONLY", json.dumps(
          {"first_process": first, "reconstructed_process": second, "fallback_icon_git_blob": FALLBACK_ICON,
           "stock_scripts": SCRIPTS_BLOB, "fixture_plural_only": "Xtransceivers", "not_original_plural_evidence": True,
           "icon_copied": False, "runtime_item_registered": False, "native_game_started": False,
           "map_event_bound": False, "personal_saves_touched": False}, sort_keys=True))


if __name__ == "__main__":
    main()
