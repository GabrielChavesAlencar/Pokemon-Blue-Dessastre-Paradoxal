"""Write no assets: validate prerequisites and describe the dormant hosted QA runner."""
import json
import os
import subprocess
from unova_route2_bw1_source import AUTHOR,ROOT,digest,need
from unova_route2_striaton_boundary_source import inspect,ROUTE_WITH_LOCAL_EVENTS

BRANCH="refs/heads/qa/mapid-unova-route2-bw1-source"
SOURCE_REF="e6f514322e6c62a85a46f5a619a75956244e7324"
START_MODES=["decades","kanto","johto","hoenn","sinnoh","unova"]


def read(path):
    return path.read_bytes().decode("utf-8")


def audit(author):
    # History used by the authored campaign is not yet the six-start provider's
    # existing native state. Do not set new production flags as part of QA.
    root=author/"qa/unova_campaign"
    local=ROOT/"qa/mapid_lab"
    shoes=read(root/"un02_route2_shoes.rb")
    bianca=read(root/"un03_route2_bianca.rb")
    source_gift=read(root/"un02_starter_gift.rb")
    consolidated_gift=read(local/"unova_windows_physical_gift.rb")
    published_walk=read(local/"unova_windows_walk_trial.py")
    runner=read(local/"unova_route2_extra_native_qa.rb")
    need(all(published_walk.count('"start_'+mode+'"')==1 for mode in START_MODES) and
         all(x in published_walk for x in ('"walk","cold","continue"',"def prove_walk")),
         "six starts and save regressions may not be replaced")
    need(shoes.count('state[BlueUnovaMomXtransceiver::DONE] == true')==1 and
         "BlueUnovaFirstN::DONE" in shoes and "BlueUnovaFirstN::DONE" in bianca and
         'SPECIES_KEY = "UNOVA_BW1_CHOSEN_STARTER"' in source_gift and
         "state[SPECIES_KEY]=species.to_s" in source_gift and
         "record_prologue_starter!(REGION,mon)" in consolidated_gift and
         "UNOVA_BW1_CHOSEN_STARTER" not in consolidated_gift,
         "author/consolidated progress ownership differs from the audited gap")
    need("BlueUnovaRoute2ExtraNativeQA" not in published_walk and
         "Game.save(" not in runner and "Game.start_new" not in runner and
         "TrainerType.register" not in runner and "File.binwrite" not in runner,
         "the dormant helper acquired an implicit runner, fallback or write")
    inventory=read(root/"un01_rival_source.py")
    for witness in (
        '"Graphics/Characters/NPC_B1W1_Bianca.png": ("23bb82c1665696f95b78cb0f6ffa97263795affc", 4173)',
        '"Graphics/Trainers/UNOVAIAN_B1W1_BIANCA.png": ("3867665d8306cf8f3bb817af037edfd4c94c280e", 2378)',
        '("Bianca", "Female", "UNOVAIAN_B1W1_BIANCA")'):
        need(witness in inventory,"author sprite/portrait/type inventory changed")
    base=inspect(author)
    need(base["source_sha256"]==ROUTE_WITH_LOCAL_EVENTS and base["map_count_unchanged"]==993 and
         base["current_north_closed"] and base["transfers_emitted"]==0,"verified parent shape differs")
    expected=json.loads((root/"un03_bw1_exact_moves.json").read_bytes())
    teams={row["starter"]: row for row in expected["rows"] if row["battle"]=="BIANCA_ROUTE_2"}
    need(set(teams)=={"SNIVY","TEPIG","OSHAWOTT"},"expected authored three starter branches")
    return {"source_map":4047,"before_n_hooks":["negative_touch","negative_action"],
            "after_n_hooks":["first_touch","repeat_touch","real_loss","real_win","repeat_action"],
            "north_blocked":True,"preserve_existing_start_modes":START_MODES,"preserve_cold_continue":True,
            "bridge_pending":["authentic MapID starter receipt to authored BW1 key",
                              "authentic prior Mom Xtransceiver milestone",
                              "verify installed Bianca sprite, portrait and trainer type against source pins",
                              "scope Bianca's fixed authored team to defeat/retry without changing general scaling"],
            "source_map_sha256":ROUTE_WITH_LOCAL_EVENTS,"harness_sha256":digest(runner.encode("utf8")),
            "games_launched":0,"native_coverage_added":0,"maps_mounted":0,"transfers_emitted":0}


if __name__=="__main__":
    need(os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("GITHUB_REF")==BRANCH and
         os.getenv("RUNNER_ENVIRONMENT")=="github-hosted" and os.name=="posix","Linux source-only job")
    author=(ROOT/"_unova-author").resolve(strict=True)
    head=subprocess.check_output(["git","-C",str(author),"rev-parse","HEAD"],text=True,timeout=15).strip()
    need(head==AUTHOR and author.parent==ROOT,"exact authored source required")
    subprocess.run(["git","merge-base","--is-ancestor",SOURCE_REF,"HEAD"],check=True,timeout=10)
    print("UNOVA_993_ROUTE2_DORMANT_NATIVE_QA_HOOKS",json.dumps(audit(author),sort_keys=True))
