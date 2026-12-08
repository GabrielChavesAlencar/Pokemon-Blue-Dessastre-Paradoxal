"""Windows-only authenticated source assembly in the isolated Actions checkout."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/"qa/mapid_lab"),str(ROOT/"scripts/regions")]
from physical_prologue_baseline import compose_verified_baseline, join_proposals
from physical_prologue_native_stage import ELM_META, append_verified_provider, get_verified_asset
from scripts.mapid_windows.acquire_inputs import acquire_inputs
from scripts.mapid_windows.deployment import all_parents, need, plain
from scripts.mapid_windows.regional_start_stage import PLUGIN, prepare as stage_title
from scripts.mapid_windows.stage_checkout import stage_recipe
from server.ruby_marshal import loads
from qa.mapid_lab.unova_windows_trial_provider import rebind_windows_provider
from qa.mapid_lab.unova_windows_trial_scope import BIANCA, OPTION
from qa.mapid_lab.unova_windows_trial_source import INDEX,TILESETS,TOWN,dg,physical_ids,seal_source_delta

AUTHOR="2bc0738373347c90df48e13481d2ef05a7dc2d12"
REPO="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal"
BRANCH="refs/heads/qa/mapid-unova-windows-consolidated"
DECADES_GATE="4b77e80d5fcb8842e108952949701f9c080205be3e477d8aaa10c19cd8d6270c"


def read(root, path):
    p=all_parents(root/path).resolve(strict=True)
    need(p.is_relative_to(root) and p.is_file(),"input outside verified root")
    return p.read_bytes()


def mounted_preview(tmp, seven, author, mesa=None):
    import mapid_bianca_source_join as original
    from un02_bianca_mount import static_transfer_targets
    from unova_opening_stage import other_claims

    need(Path(original.__file__).resolve()==author/"qa/unova_campaign/mapid_bianca_source_join.py",
         "unexpected Unova builder origin")
    git=Path(shutil.which("git")).resolve(strict=True)
    archive=acquire_inputs(tmp,seven,git)
    stage_recipe(tmp,seven,johto_archive=archive)
    game,spec=compose_verified_baseline(tmp)
    overrides,report,elm,birch,sinnoh=join_proposals(game,archive,tmp,seven,spec)
    need(elm["proposed_mapid"]==1074 and sinnoh["provider_enabled"] is False,"unexpected source baseline")
    for path,raw in overrides.items():
        rel="Data/blue-mapid-elm-metadata.txt" if path==ELM_META else path
        target=plain(game/rel)
        need(target.resolve().is_relative_to(game),"staging path escapes setup scratch")
        target.write_bytes(raw)
    get_verified_asset(game,birch)
    stage_title(game)
    before=loads(read(game,INDEX))
    append_verified_provider(game,report,tuple(sorted(before)),installed=True)
    names=tuple(sorted(p.relative_to(game).as_posix() for parent in (game/"Data",game/"Graphics/Tilesets")
                       for p in parent.iterdir() if p.is_file()))
    ids=physical_ids(names)
    need(ids==before.keys(), "physical index and source maps differ")
    from qa.mapid_lab.unova_windows_direct_gift_proposal import audit
    gift_report,gift_map=audit(game,before,with_bytes=True)
    print("UNOVA_WINDOWS_DIRECT_GIFT_PROPOSAL_OK",json.dumps(gift_report,sort_keys=True),flush=True)
    from mapid_bianca_profile import event_inventory
    real_claims=other_claims(ROOT/"game")|other_claims(game)
    doors={}
    for i in sorted(ids):
        raw=read(game,f"Data/Map{i:03d}.rxdata")
        if i==9077:
            need(dg(raw)==DECADES_GATE,"existing Decades travel agent changed")
        world=loads(raw)
        if i in original.OPENING:
            doors[i]=event_inventory(world)
        targets,_=static_transfer_targets(page for ev in world.attrs["@events"].values() for page in ev.attrs["@pages"])
        real_claims.update(targets)
    claims=real_claims|{4047}
    need(sum(map(len,doors.values()))==12 and BIANCA not in claims,"preexisting Unova doors or claims changed")
    frlg=(ROOT/".blue-work/frlg-source/Essentials FRLG").resolve(strict=True)
    src_idx=read(game,INDEX)
    delta,record=original.prepare(src_idx,read(game,TILESETS),read(game,TOWN),files=names,claims=claims,
                                  read_frlg=lambda path:read(frlg,path))
    selected,scope=seal_source_delta(src_idx,delta,record,read(frlg,record["asset"]["source_member"]),
                                     names,opt_in=OPTION)
    need(record["unchanged_non_unova"]==984 and len(record["new_passages"])==2,"unexpected montage scope")
    from qa.mapid_lab.unova_windows_route2_proposal import audit as audit_route2
    route2=audit_route2(game,author,selected[INDEX],selected[TILESETS],real_claims,with_bytes=True)
    candidate_route2=route2[0]
    print("UNOVA_WINDOWS_ROUTE2_AUTHENTIC_993_PROPOSAL_OK",json.dumps(candidate_route2,sort_keys=True),flush=True)
    start=(PLUGIN/"RegionStart.rb").as_posix()
    travel=(PLUGIN/"RegionTravel.rb").as_posix()
    old_start=read(game,start)
    old_travel=read(game,travel)
    updated=rebind_windows_provider(old_start,old_travel,before,scope.ids,scope.ids,opt_in=OPTION)
    # No mutation of the source game after assembling the verified 991 map baseline:
    # emit only a local scope summary; no donor bytes leave the ephemeral runner.
    need(len(selected)==5 and updated!=old_start and read(game,INDEX)==src_idx and
         read(game,start)==old_start and read(game,travel)==old_travel,"trial unexpectedly wrote to the baseline")
    print("UNOVA_WINDOWS_AUTHENTICATED_991_TO_992_SOURCE_ONLY_OK",json.dumps({
        "maps":len(scope.ids),"new_passages":2,"retained_unova_doors":12,"unaffected_other_region_maps":984,
        "candidate_scripts_changed":False,"copied_to_install":False,"engine_launched":False
    },sort_keys=True),flush=True)

    if mesa is not None:
        from qa.mapid_lab.unova_windows_native_trial import compile_trial
        compile_trial(game,tmp,mesa,selected,updated,tuple(sorted(before)),scope.ids,old_start,record["new_passages"],overrides,gift_map,
                      route2=route2,author=author)


def main(tmp,seven,mesa=None):
    need(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and
         os.getenv("RUNNER_ENVIRONMENT")=="github-hosted" and os.getenv("GITHUB_REPOSITORY")==REPO and
         os.getenv("GITHUB_REF")==BRANCH and ROOT==Path(os.environ["GITHUB_WORKSPACE"]).resolve(strict=True) and
         tmp==Path(os.environ["RUNNER_TEMP"]).resolve(strict=True),"Windows MapID source workflow only")
    need(not (Path(os.environ["LOCALAPPDATA"])/"BlueMapIDLabDeployment").exists(),
         "existing installation must not be used")
    author=(ROOT/"_unova-author").resolve(strict=True)
    head=subprocess.check_output(["git","--no-replace-objects","-C",str(author),"rev-parse","HEAD"],
                                 text=True,timeout=15).strip()
    need(head==AUTHOR,"author checkout changed")
    sys.path.append(str(author/"qa/unova_campaign"))
    mounted_preview(tmp,seven,author,mesa)


if __name__=="__main__":
    main(*(Path(s).resolve(strict=True) for s in sys.argv[1:]))
