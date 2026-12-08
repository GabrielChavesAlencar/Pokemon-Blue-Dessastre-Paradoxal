"""Disposable first native compiler test for the exact 992-map Windows recipe."""
import os
from pathlib import Path

from scripts.mapid_windows import runtime_prepare as native
from scripts.mapid_windows.deployment import need, plain
from scripts.mapid_windows.regional_start_stage import PLUGIN
from qa.mapid_lab.unova_windows_trial_source import BUNDLE,PALETTE,INDEX,physical_ids
from qa.mapid_lab.unova_windows_trial_scope import OPTION, ROUTE2_OPTION, plan, plan_route2
from server.ruby_marshal import loads


def compile_trial(game, tmp, mesa, selected, start_candidate, old, current, original_start, edges, prologue_overrides,gift_map,*,route2=None,author=None):
    need(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and
         os.getenv("RUNNER_ENVIRONMENT")=="github-hosted" and
         os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-unova-windows-consolidated" and
         os.getenv("GITHUB_REPOSITORY")=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal",
         "native Unova verification is hosted and disposable only")
    need(game==native.ROOT/".blue-work/kanto-mapid-reindexed-182" and tmp==Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
         and mesa==tmp/"unova-verified-mesa" and set(selected)==BUNDLE|{PALETTE},
         "incorrect approved native test scope")
    plan(old,current,current,opt_in=OPTION)
    start=plain(game/PLUGIN/"RegionStart.rb")
    need(start.read_bytes()==original_start,"provider changed before native test")
    proof_config=None
    test_option=OPTION
    start_expected=start_candidate
    if route2 is not None:
        from qa.mapid_lab.unova_windows_route2_native import stage as stage_route2
        selected,start_expected,current,plugin,proof_config=stage_route2(
            game,author,route2,old,current,selected,start_candidate)
        test_option=ROUTE2_OPTION
    for rel, blob in selected.items():
        p=plain(game/rel)
        need(p.resolve().is_relative_to(game),"candidate path outside disposable game")
        with p.open("xb" if rel in (PALETTE,"Data/Map4078.rxdata","Data/Map4047.rxdata") else "wb") as out:
            out.write(blob)
    from qa.mapid_lab.unova_windows_native_prologue import stage
    stage(game,start_expected,gift_map)
    native.isolate_mkxp(game)
    sentinel=game/"saves"
    if sentinel.exists():
        # The only allowed input is the owned staging sentinel; the real engine will
        # use a different AppData namespace created by run_native regardless.
        need(sentinel.is_dir(),"unexpected staged save directory")
    plug=game/"Plugins/ZZZZ MapID Lab Unova"
    plug.mkdir()
    (plug/"meta.txt").write_text("Name = Blue MapID Lab Unova\nVersion = 1.0\nEssentials = 21.1\n",encoding="utf-8")
    (game/"Data/blue-mapid-ur03-story.rb").rename(plug/"Story.rb")
    if proof_config is not None:
        with (plug/"Route2BW1.rb").open("xb") as out:
            out.write(plugin)
    with (game/native.SCRIPT).open("xb") as out:
        out.write((native.ROOT/"scripts/mapid_windows/CompileGeography.rb").read_bytes())
    (game/"Data/blue-compile-request.txt").write_bytes(b"compile")
    native.run_native(game,tmp,mesa,physical_ids=old,unova_trial_ids=current,unova_trial_option=test_option)
    native.verify_compiled_decades(game/"Data",nuvema_metadata=native.NUVEMA_METADATA,
                                   physical_ids=current,unova_test_baseline=old,unova_test_option=test_option)
    index=loads((game/INDEX).read_bytes())
    names=[p.relative_to(game).as_posix() for p in (game/"Data").iterdir() if p.is_file()]
    scope=(plan_route2 if proof_config is not None else plan)(old,index,physical_ids(names),opt_in=test_option)
    print(f"UNOVA_WINDOWS_NATIVE_COMPILER_{len(scope.ids)}_OK gameplay=0 installer=0 publish=0",flush=True)

    # Bind the same installed Hoenn provider as the official source installer.
    # It validates the three native compiled maps and starter assets before use.
    from qa.mapid_lab.physical_prologue_native_stage import verified_compiled_hoenn_hashes
    from scripts.mapid_windows.physical_prologue_release import seal_hoenn
    seal_hoenn(game,verified_compiled_hoenn_hashes(game/"Data",prologue_overrides))
    from qa.mapid_lab.unova_windows_walk_trial import prove_walk
    prove_walk(game,tmp,mesa,edges,route2=proof_config,author=author)
