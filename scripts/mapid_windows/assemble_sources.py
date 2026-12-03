"""Shared no-credential MapID assembly entry point used by the portable setup.

Inputs and output remain in the owned temporary checkout. No game is installed.
"""
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.mapid_windows.acquire_inputs import acquire_inputs, need
from scripts.mapid_windows.deployment import all_parents
from scripts.mapid_windows.stage_checkout import stage_recipe


def main(scratch, seven, git):
    area=all_parents(ROOT.parent).resolve(strict=True)
    need(ROOT==area/"project" and area.name.startswith("recipe-"),"Área do executável inesperada.")
    need(scratch==area/"scratch" and seven==area/"x64/7za.exe" and git==area/"git/cmd/git.exe",
         "A montagem só aceita as ferramentas da preparação isolada.")
    acquire_inputs(scratch,seven,git)
    stage_recipe(scratch,seven,portable=True)


if __name__=="__main__":
    main(*(Path(p).resolve(strict=True) for p in sys.argv[1:]))
