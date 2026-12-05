"""Disposable Factory native QA only. Reuse exact historical geometry, never the installed MapID."""
import argparse
from hashlib import sha256
import os
from pathlib import Path
import re
import subprocess
import sys

from check_factory_qa_backs import inspect

EXPECTED_REPO = "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal"
EXPECTED_CALLER = "refs/heads/qa/kalos-factory-native-qa"
FROZEN = "bf20637b1901e5b69e1adae0ca6295183e8cd544"
DECADES = "ff6091b23603b3298ad72a7584b02a51e1d01c0e"
PLAYER_ASSETS = {"PLAYER_TRAINER_FRLG_Red_back.png":"c8d58f50a9ff96ae56cd19b6dfc18f02949b04ec",
                 "PLAYER_TRAINER_FRLG_Leaf_back.png":"1137049b7fd9cba45d2752e95091311d2e90fbb1"}
CURRENT_FACTORY_BLOB = "96b61f07285c6347b245eacf2978775aae4716c3"
CASES = {"serena-win":("Serena",1),"calem-defeat":("Calem",2)}
SAVE = re.compile(r"(?i)(?:Game|File [A-Z0-9]+|Auto[ _].*)\.rxdata(?:\.bak)?\Z|\.(?:sav|rxsav)\Z")


def need(ok,why):
    if not ok:
        raise ValueError(why)


def head(path):
    return subprocess.check_output(["git","-C",str(path),"rev-parse","HEAD"],text=True).strip()


def ready(name):
    partner,result = CASES[name]
    return ("KALOS_FACTORY_NATIVE_QA_PROVISIONAL_BACK_CASE_OK "
            f"case={name} partner={partner} outcome={result} return_legs=4 no_save=1 released=0")


def add_calem(frozen,game,baseline):
    full = frozen.factory.fragments(game)
    keys = ("BLUE_KALOS_FACTORY_ALLY_M","BLUE_KALOS_FACTORY_ALLY_M,Calem,0")
    out = {}
    for path,key in zip(frozen.factory.PBS_NAMES,keys,strict=True):
        body = full[path].decode("utf8")
        headers = list(re.finditer(r"(?m)^\[([^\r\n\]]+)\][ \t]*$",body))
        matching = [i for i,m in enumerate(headers) if m[1]==key]
        need(len(matching)==1 and f"[{key}]".encode() not in baseline[path],"exact Calem original header missing/duplicate")
        i=matching[0]
        block=body[headers[i].start():headers[i+1].start() if i+1<len(headers) else len(body)]
        if key.endswith(",0"):
            need("Pokemon = MEOWSTIC,37" in block and "Form = 1" not in block and
                 "Pokemon = ABSOL,37" in block and "Pokemon = DELPHOX,39" in block,"Calem native roster differs")
        else:
            need("Gender = Male" in block,"Calem trainer type differs")
        # Preserve the old fixture's exact opponent and Serena bytes.
        out[path]=baseline[path].rstrip()+b"\n\n"+block.encode("utf8")
    return out


def no_save_files(folders):
    for folder in folders:
        if folder.exists():
            need(not any(p.is_file() and SAVE.search(p.name) for p in folder.rglob("*")),
                 "stock game or disposable profile wrote a save")


def run(old, adapter, archive, seven, renderer, variant):
    need(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and
         os.getenv("RUNNER_ENVIRONMENT")=="github-hosted" and
         os.getenv("GITHUB_REPOSITORY")==EXPECTED_REPO and os.getenv("GITHUB_REF")==EXPECTED_CALLER,
         "Only the explicitly owned Factory hosted Windows caller is allowed")
    temp=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    workspace=Path(os.environ["GITHUB_WORKSPACE"]).resolve(strict=True)
    old,adapter=(p.resolve(strict=True) for p in (old,adapter))
    need(old==workspace/"factory-original" and adapter==workspace/"factory-qa"
         and head(old)==FROZEN and head(adapter)==os.environ["FACTORY_WORKFLOW_SHA"],"wrong immutable source checkout")
    game = temp/"Kalos-Windows-Stock"
    result = temp/"Kalos-Windows-QA-result"
    inert = temp/"Kalos-Windows-FRLG-inert"
    need(archive==temp/"Kalos-Windows-FRLG.rar" and renderer==temp/"Kalos-Windows-Mesa" and
         all(not os.path.lexists(x) for x in (result,inert)) and head(game)==DECADES,
         "incorrect owned scratch or wrong stock checkout")
    sys.path[:0]=[str(old/p) for p in ("qa/kalos_laverre_factory_scientists_windows","qa/kalos_fossil_windows","scripts/regions",".")]
    import laverre_factory_scientists_case as frozen
    import launch as boot
    need(Path(frozen.__file__).resolve().is_relative_to(old) and Path(boot.__file__).resolve().is_relative_to(old),
         "unexpected historical imports")
    source=(adapter/"scripts/regions/KalosBallFactory.rb").read_bytes()
    need(frozen.w.git_blob(source)==CURRENT_FACTORY_BLOB,"unaltered current Factory runtime required")
    ruby=Path(__file__).with_name("native_two_cases.rb").read_bytes()
    prior_pbs=frozen.pair_pbs
    prior_candidate=frozen.pair_candidate
    prior_harness=frozen.native_harness
    maps_before={p.name:sha256(p.read_bytes()).digest() for p in game.glob("Data/Map[0-9]*.rxdata")
                 if re.fullmatch(r"Map[0-9]+\.rxdata",p.name) and p.is_file() and not p.is_symlink()}
    need(len(maps_before)==207,"unexpected parent stock maps")
    for player,digest in PLAYER_ASSETS.items():
        raw=frozen.read(game,"Graphics/Trainers/"+player)
        need(frozen.w.git_blob(raw)==digest,"stock protagonist battle back drifted")
    no_save_files([game])
    # Read/authenticate the original recipe, then substitute just the detached
    # QA driver, its wider exact PBS sample, and the unchanged newer Factory code.
    def stage_candidate(raw):
        prior_candidate(raw)
        return source
    def stage_harness():
        prior_harness()
        return ruby
    frozen.pair_candidate=stage_candidate
    frozen.native_harness=stage_harness
    frozen.pair_pbs=lambda game: add_calem(frozen,game,prior_pbs(game))
    back_inputs=inspect(game,"factory_partner_battle_back")
    none_present=lambda: all(not os.path.lexists(game/"Graphics/Trainers"/name) for name in back_inputs)
    need(none_present(),"refuse to overwrite authentic or prior ally sprites")
    frozen.stage(game,archive,seven,inert,result)
    allowed=result/"verified-back-inputs"
    allowed.mkdir()
    for name,raw in back_inputs.items():
        with (allowed/name).open("xb") as f:
            f.write(raw)
    # Keep the legacy bootstrap/renderer/map geometry but not its Serena-only
    # verdict. It passes the unmodified native outcomes through from the engine.
    os.environ["KALOS_FACTORY_QA_CASE"]=variant
    boot.PROOF=ready(variant)
    boot.run(game,renderer,result)
    need((result/"native-proof.txt").read_text("ascii")==ready(variant),"wrong native variant marker")
    for name,raw in back_inputs.items():
        target=game/"Graphics/Trainers"/name
        need(target.is_file() and not target.is_symlink() and target.read_bytes()==raw,"unexpected installed alias")
        target.unlink()
    need(none_present() and all(sha256((game/"Data"/name).read_bytes()).digest()==digest
         for name,digest in maps_before.items()),"unrelated stock maps/assets changed")
    no_save_files([game,*temp.glob("Kalos-Windows-QA-profile-*")])
    print("KALOS_FACTORY_QA_PROFILE_AND_STOCK_FENCE_OK maps_preserved=207 save_writes=0 aliases_removed=2",flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("old","adapter","archive","seven","renderer"):
        p.add_argument(name,type=lambda s:Path(s).absolute())
    p.add_argument("variant",choices=CASES)
    run(**vars(p.parse_args()))


if __name__=="__main__":
    main()
