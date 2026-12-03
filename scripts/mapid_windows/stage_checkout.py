"""Assemble authenticated inputs in an owned, disposable MapID build checkout.

The hosted wrapper uses the same staging recipe as the local setup will use.
This is a build library, not a downloader or a player installation command.
"""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
LAB=ROOT/"qa/mapid_lab"
sys.path[:0]=[str(LAB),str(ROOT)]

import integrated_gate_a
import integrated_gate_b
import integrated_kalos_opening_preflight
import johto_lab_compose
import johto_lab_connections
import johto_lab_projection
import kanto_reindexed_build
import kanto_reindexed_k06
from hoenn_lab_generated_stage import run as stage_hoenn
from kanto_remap_audit import need
from sinnoh_lab_authored_stage import run as stage_sinnoh

MARKER="MAPID_SETUP_SHARED_RECIPE_990_STAGED"


@contextmanager
def donor_authorization(value):
    # Only the official donor metadata helpers use the runner token.
    # A Windows customer never receives GitHub Actions credentials.
    previous=os.environ.pop("GH_TOKEN",None)
    if value:
        os.environ["GH_TOKEN"]=value
    try:
        yield
    finally:
        os.environ.pop("GH_TOKEN",None)
        if previous:
            os.environ["GH_TOKEN"]=previous


def safe_existing(path, expected):
    r=path.resolve(strict=True)
    need(r==expected.absolute() and not path.is_symlink() and not os.path.isjunction(path),
         "unexpected or redirected recipe input: "+path.name)
    return r


def stage_recipe(tmp, seven, *, token=None, portable=False, johto_archive=None):
    need(os.name=="nt" and tmp==tmp.resolve(strict=True) and tmp.is_dir() and
         not os.path.isjunction(tmp),"recipe requires an owned Windows scratch folder")
    stock=safe_existing(ROOT/"game",ROOT/"game")
    work=safe_existing(ROOT/".blue-work",ROOT/".blue-work")
    frlg=safe_existing(work/"frlg-source/Essentials FRLG",work/"frlg-source/Essentials FRLG")
    kalos=safe_existing(ROOT/"kalos-provenance",ROOT/"kalos-provenance")
    need(seven.is_file() and not seven.is_symlink(),"missing exact 7-Zip tool")
    johto=tmp/"blue-mapid-inert-johto/Remastered Kanto Johto Map Pack"
    johto=safe_existing(johto,johto)
    archive=johto_archive or tmp/"blue-mapid-johto-cache/johto-author-0ec75515960c.7z"
    archive=safe_existing(archive,archive)
    census=tmp/"blue-mapid-jr03.json"
    projection=tmp/"blue-mapid-jr04.json"
    johto_stage=tmp/"blue-mapid-jr05-stage"
    johto_report=tmp/"blue-mapid-jr05.json"
    first=work/"kanto-mapid-reindexed-178"
    second=work/"kanto-mapid-reindexed-182"
    first_proof=tmp/"blue-mapid-kr04a-kanto.json"
    second_proof=tmp/"blue-mapid-kr04c-kanto.json"
    for proposed in (projection,johto_stage,johto_report,first,second,first_proof,second_proof,
                     tmp/"blue-mapid-ia01-stage",tmp/"blue-mapid-ib02-stage",
                     tmp/"blue-mapid-ib04k-overlay",tmp/"blue-mapid-setup-recipe.json"):
        need(not os.path.lexists(proposed),"recipe output already owned: "+proposed.name)
    with donor_authorization(None):
        kanto_reindexed_build.stage_verified(stock,frlg,first,first_proof)
        kanto_reindexed_k06.stage_verified(frlg,first,second,first_proof,second_proof)
        johto_lab_projection.main(census,projection)
        with donor_authorization(token):
            johto_lab_compose.main(seven,archive,johto,projection,johto_stage,johto_report)
        johto_lab_connections.main(seven,archive,johto,johto_stage,johto_report,
                                   tmp/"blue-mapid-jr06a-connections.txt",tmp/"blue-mapid-jr06a.json")
        integrated_gate_a.stage_verified(tmp)
        with donor_authorization(token):
            stage_hoenn(tmp/"blue-mapid-hr06-stage",tmp/"blue-mapid-hr06-stage.json")
            stage_sinnoh(tmp/"mapid-sinnoh-sr02",tmp/"blue-mapid-sr05-stage.json",
                         setup_scratch=tmp if portable else None)
        integrated_gate_b.stage_verified(tmp,kalos)
        integrated_kalos_opening_preflight.stage_verified(tmp,kalos)
    native_input=json.loads((tmp/"blue-mapid-ib02.json").read_text(encoding="utf-8"))
    doors=json.loads((tmp/"blue-mapid-ib04k-preflight.json").read_text(encoding="utf-8"))
    need(native_input["maps_indexed"]==990 and native_input["stock_unchanged"]==207 and
         doors["opening_maps"]==11 and doors["doors"]==20,"recipe output inventory changed")
    report={"marker":MARKER,"maps":990,"unmodified_stock":207,"opening_doors":20,
            "installer_ready":False,"native_launch_in_recipe":False}
    with (tmp/"blue-mapid-setup-recipe.json").open("x",encoding="utf-8") as f:
        json.dump(report,f,indent=2)
    print(MARKER,"maps=990 stock=207 opening_doors=20",flush=True)


def hosted(tmp, seven):
    need(os.getenv("GITHUB_ACTIONS")=="true" and
         os.getenv("GITHUB_REF")=="refs/heads/feature/mapid-windows-integrado" and
         tmp==Path(os.environ["RUNNER_TEMP"]).resolve(strict=True),
         "use this entry point only in the experimental hosted job")
    stage_recipe(tmp,seven,token=os.getenv("GH_TOKEN"))


if __name__=="__main__":
    hosted(*(Path(p).resolve(strict=True) for p in sys.argv[1:]))
