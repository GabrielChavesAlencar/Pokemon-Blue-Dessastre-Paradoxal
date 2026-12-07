"""Attach the six-door run only to the verified same-guest first Lab spawn."""
import os
from pathlib import Path

if not (os.getenv("GITHUB_ACTIONS") == "true" and
        os.getenv("RUNNER_ENVIRONMENT") == "github-hosted" and
        os.getenv("GITHUB_REPOSITORY") == "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
        os.getenv("GITHUB_REF") == "refs/heads/qa/mapid-m03-source-bootstrap"):
    raise ValueError("requires the disposable Linux runner")
p=Path(__file__).with_name("android_m03_guest_observe_joiplay.py")
before=p.read_bytes()
mark=b"        # Neither a resumed component nor a frame digest establishes gameplay/menu.\n"
insert=b'''            if os.getenv("M03_ALLOW_DISPOSABLE_LAB_WALK") == "yes":
                from qa.mapid_lab.android_m03_lab_walk import walk
                walk(adb, termux_root, os.environ["M03_LAB_INSTALL_RECEIPT"], receipt)
'''
if before.count(mark)!=1 or insert in before or before.count(b"            receipt = verify_entry(")!=1:
    raise ValueError("unexpected gated observer")
p.write_bytes(before.replace(mark, insert+mark,1))

sh=Path(__file__).with_name("android_m03_termux_guest_bootstrap.sh")
original=sh.read_bytes()
parent=b"          echo 'M03_SAME_GUEST_SOURCE_TO_TITLE_OK save_continue_not_tested=true release=false'\n"
extra=b'''          if [[ "$M03_ALLOW_DISPOSABLE_LAB_WALK" == yes ]]; then
            grep -q '^M03_LAB_SIX_DOORS_AND_TREE_TILE_OK doors=6 steps=43 ' "$working/joiplay-only-receipt.log"
          fi
'''
if original.count(parent)!=1 or extra in original:
    raise ValueError("unexpected gated guest launcher")
sh.write_bytes(original.replace(parent, extra+parent, 1))
print("M03_SIX_DOORS_ATTACH_READY tree_and_saves_untouched=true")
