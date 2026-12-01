"""Run the #446-style native check only on a fresh hosted Windows fixture."""
from hashlib import sha256
import os
from pathlib import Path
import shutil
import subprocess
import sys
import zlib

from scripts.android.source_update import compiler_config, write_compiler_ini
from qa_k04_migration import save_namespace_valid
from prepare_restore import Marshal, RubyString, dump

MARKER = "KALOS_R17_TWO_NATIVE_DRY_TRANSFERS_OK:2"


def run(base, overlay, *, dendemille=False, r22=False, opening=False, story=False, forest=False, santalune=False, viola=False, viola_policy=False, viola_item=False, full_opening=False):
    if (os.name != "nt" or os.environ.get("GITHUB_ACTIONS") != "true"
            or os.environ.get("RUNNER_ENVIRONMENT") != "github-hosted"):
        raise ValueError("Native test requires an isolated hosted Windows runner")
    work = Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    base, overlay = base.resolve(strict=True), overlay.resolve(strict=True)
    scope = "kalos-r17-dendemille" if dendemille else "kalos-r17-dry"
    marker_expected = "KALOS_R17_DENDEMILLE_GUARD_OK:3_DENIED_1_FORWARD_1_RETURN" if dendemille else MARKER
    fixture_names = ("Map297.rxdata", "Map298.rxdata", "Map299.rxdata") if dendemille else ("Map297.rxdata", "Map298.rxdata")
    if r22:
        assert not dendemille and base.name == "BlueFontes"
        scope = "kalos-r22-dry"
        marker_expected = "KALOS_R22_NATIVE_DRY_OK:2_TRANSFERS_1_DENIAL_CASCADE_SEALED"
        fixture_names = ("Map297.rxdata", "Map298.rxdata")
    if opening:
        assert not dendemille and not r22 and base.name == "BlueFontes"
        scope = "kalos-opening-corridor"
        marker_expected = "KALOS_OPENING_CONTIGUOUS_NATIVE_OK:3_MAPS_4_TRANSFERS_78_STEPS"
        fixture_names = ("Map297.rxdata", "Map298.rxdata", "Map299.rxdata")
    if story:
        assert not dendemille and not r22 and not opening and base.name == "BlueFontes"
        scope = "kalos-opening-story"
        marker_expected = "KALOS_OPENING_STARTER_LETTER_R02_NATIVE_OK:1_STARTER_2_DENIALS_2_TRANSFERS"
        fixture_names = ("Map297.rxdata", "Map298.rxdata", "Map299.rxdata")
    if forest:
        assert not any((dendemille, r22, opening, story)) and base.name == "BlueFontes"
        scope = "kalos-forest-corridor"
        marker_expected = "KALOS_R02_FOREST_R03_NATIVE_OK:3_MAPS_4_TRANSFERS_158_STEPS_3_GRASS"
        fixture_names = ("Map297.rxdata", "Map298.rxdata", "Map299.rxdata")
    if santalune:
        assert not any((dendemille, r22, opening, story, forest)) and base.name == "BlueFontes"
        scope = "kalos-santalune-corridor"
        marker_expected = "KALOS_R03_SANTALUNE_GYM_NATIVE_OK:3_MAPS_4_TRANSFERS_120_STEPS_2_CLOSED"
        fixture_names = ("Map297.rxdata", "Map298.rxdata", "Map299.rxdata")
    if viola:
        assert not any((dendemille, r22, opening, story, forest, santalune)) and base.name == "BlueFontes"
        scope = "kalos-viola-battle"
        marker_expected = "KALOS_VIOLA_NATIVE_BATTLE_OK:2_FOES_BUG_ONCE_TM83_REFUSED"
        fixture_names = ("Map297.rxdata", "Map298.rxdata", "Map299.rxdata")
    if viola_policy:
        assert not any((dendemille, r22, opening, story, forest, santalune, viola)) and base.name == "BlueFontes"
        scope = "kalos-viola-policy"
        marker_expected = "KALOS_VIOLA_GYM_POLICY_NATIVE_OK:AUTHORED_SPECIES_BUG_ONCE_TM83_UNCHANGED"
        fixture_names = ("Map297.rxdata", "Map298.rxdata", "Map299.rxdata")
    if viola_item:
        assert not any((dendemille, r22, opening, story, forest, santalune, viola, viola_policy)) and base.name == "BlueFontes"
        scope = "kalos-viola-item"
        marker_expected = "KALOS_VIOLA_INFESTATION_NATIVE_OK:ONCE_TAUGHT_SHARED_TM83_UNCHANGED"
        fixture_names = ("Map297.rxdata", "Map298.rxdata", "Map299.rxdata")
    if full_opening:
        import json
        assert not any((dendemille, r22, opening, story, forest, santalune, viola, viola_policy, viola_item))
        assert base.name == "BlueFontes"
        scope = "kalos-full-opening"
        assert base.parent == overlay.parent == work and overlay.name == scope + "-overlay"
        marker_expected = "KALOS_OPENING_11_NATIVE_OK:STARTER_LETTER_CENTER_GYM_CONNECTED"
        qa = json.loads((overlay/"manifest.qa.json").read_bytes())
        private_ids = list(qa["names"].values())
        assert len(private_ids)==len(set(private_ids))==11
        assert all(type(i) is int and 1<=i<=441 for i in private_ids)
        fixture_names = tuple(f"Map{i:03d}.rxdata" for i in private_ids)
    policy_scene = viola_policy or viola_item
    viola_scene = viola or policy_scene
    assert base.parent == overlay.parent == work and overlay.name == scope + "-overlay"
    copy = work / (scope + "-throwaway")
    assert not copy.exists()
    before = {p.name: sha256(p.read_bytes()).digest() for p in (base/"Data").glob("Map*.rxdata")}
    shutil.copytree(base, copy)
    if policy_scene:
        from viola_policy_trial import install_in_scratch
        install_in_scratch(work, copy, Path(__file__).resolve().parent)
    for name in fixture_names:
        assert not (copy/"Data"/name).exists()
        shutil.copyfile(overlay/name, copy/"Data"/name)
    shutil.copyfile(overlay/"MapInfos.rxdata", copy/"Data/MapInfos.rxdata")
    if viola_scene:
        for name in ("trainers_kalos_opening.txt", "trainer_types_kalos_opening.txt"):
            assert not (copy/"PBS"/name).exists()
            shutil.copyfile(overlay/"PBS"/name, copy/"PBS"/name)
    assert all(sha256((copy/"Data"/n).read_bytes()).digest()==h for n,h in before.items() if n!="MapInfos.rxdata")
    cfg = copy/"mkxp.json"
    namespace = "Kalos Dendemille CI Fixture" if dendemille else "Kalos Dry R17 CI Fixture"
    if r22:
        namespace = "Kalos Dry R22 CI Fixture"
    if opening:
        namespace = "Kalos Opening Corridor CI Fixture"
    if story:
        namespace = "Kalos Opening Story CI Fixture"
    if forest:
        namespace = "Kalos Forest Corridor CI Fixture"
    if santalune:
        namespace = "Kalos Santalune Gym CI Fixture"
    if viola:
        namespace = "Kalos Viola Battle CI Fixture"
    if viola_policy:
        namespace = "Kalos Viola Gym Policy CI Fixture"
    if viola_item:
        namespace = "Kalos Viola Infestation QA Fixture"
    if full_opening:
        namespace = "Kalos Full Opening QA Fixture"
    cfg.write_text(compiler_config(cfg.read_text(encoding="utf-8-sig"), namespace), encoding="utf8")
    assert save_namespace_valid(copy, namespace)
    write_compiler_ini(copy)
    target = copy/"Data/Scripts.rxdata"
    rows = Marshal(target.read_bytes()).read()
    main = next(row for row in rows if row[1] == b"Main")
    source = zlib.decompress(main[2]).decode("utf8")
    marker = "    Game.set_up_system"
    assert source.count(marker) == 1
    branch = r"""    begin
      load "Data/kalos-r17-dry-qa.rb"
      KalosR17DryWindowsProof.run
    rescue Exception => e
      errors = []
      cursor = e
      4.times do
        break unless cursor
        errors << cursor.class.to_s + ":" + cursor.message.to_s[0, 600] + "\n" +
                  (cursor.backtrace || []).first(16).join("\n")
        cursor = cursor.cause
      end
      File.write("Data/kalos-r17-dry-error.txt", errors.join("\nCAUSE: "))
      exit! 1
    end
    exit
"""
    main[2] = RubyString(zlib.compress(source.replace(marker, branch + marker).encode("utf8")))
    target.write_bytes(b"\x04\x08" + dump(rows))
    check_name = "check_dendemille.rb" if dendemille else "check_dry_route.rb"
    if r22:
        check_name = "check_r22_dry.rb"
    if opening:
        check_name = "check_opening_corridor.rb"
    if story:
        check_name = "check_opening_story.rb"
    if forest:
        check_name = "check_forest_corridor.rb"
    if santalune:
        check_name = "check_santalune.rb"
    if viola_scene:
        check_name = "check_viola_battle.rb"
    if full_opening:
        check_name = "check_full_opening.rb"
    shutil.copyfile(Path(__file__).with_name(check_name), copy/"Data/kalos-r17-dry-qa.rb")
    for item in (work/"world-source-mesa").rglob("*.dll"):
        if item.parent.name.lower()=="x64" and not (copy/item.name).exists():
            shutil.copyfile(item,copy/item.name)
    assert (copy/"opengl32.dll").is_file()
    for attempt in (1, 2):
        profile = work / f"{scope}-profile-{attempt}"
        profile.mkdir()
        env = {**os.environ, "APPDATA": str(profile), "LOCALAPPDATA": str(profile),
               "KALOS_R17_DRY_OVERLAY": str(overlay)}
        with (profile/"engine.txt").open("wb") as log:
            try:
                result = subprocess.run([str(copy/"Game.exe"), "debug"], cwd=copy, env=env,
                                        stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, timeout=210 if full_opening else (260 if viola_item else (230 if viola_policy else (200 if viola else (150 if forest or santalune else 120)))))
                code = result.returncode
            except subprocess.TimeoutExpired:
                code = -1
        proof = overlay/"native-proof.txt"
        err = copy/"Data/kalos-r17-dry-error.txt"
        print(f"Native dry fixture attempt {attempt}: exit={code}; proof={proof.exists()}; error={err.exists()}", flush=True)
        if err.exists():
            trace = overlay/"stage-proof.txt"
            if (story or viola_scene or full_opening) and trace.is_file():
                print("Story stages: " + " > ".join(trace.read_text("ascii").splitlines()[-12:]), flush=True)
            print(err.read_text(encoding="utf-8", errors="replace")[:10000], flush=True)
            raise RuntimeError("Native proof aborted inside the isolated runtime")
        if code == 0 and proof.is_file() and proof.read_text("ascii") == marker_expected:
            assert all(sha256((base/"Data"/n).read_bytes()).digest()==h for n,h in before.items())
            if viola_scene:
                trace = (overlay/"stage-proof.txt").read_text("ascii")
                for line in trace.splitlines():
                    if line.startswith(("NATIVE_SOURCE ", "EFFECTIVE_PARTY ", "COMBAT_END ", "NATIVE_POLICY_LOADED",
                                        "COMPILED_ITEM_AUDIT ", "NATIVE_ITEM_COMPILED ", "NATIVE_TM_TAUGHT ")):
                        print(line, flush=True)
            if full_opening:
                trace = (overlay/"stage-proof.txt").read_text("ascii")
                for line in trace.splitlines():
                    if not line.startswith(("BOOT", "ENTER ", "STARTER_", "LETTER_", "CENTER_", "R02_")):
                        raise RuntimeError("Unexpected opening trace content")
                    print(line, flush=True)
            print(marker_expected, flush=True)
            return
    if policy_scene:
        logs = work / f"{scope}-profile-2" / "engine.txt"
        if logs.is_file():
            print("Viola policy engine tail:", logs.read_bytes()[-4500:].decode("utf-8",errors="replace"), flush=True)
    raise RuntimeError("No accepted R17 native movement receipt")


if __name__ == "__main__":
    if sys.argv[3:] not in ([], ["--dendemille"], ["--r22"], ["--opening"], ["--story"], ["--forest"], ["--santalune"], ["--viola"], ["--viola-policy"], ["--viola-item"], ["--full-opening"]):
        raise SystemExit("Unsupported QA mode")
    run(Path(sys.argv[1]), Path(sys.argv[2]), dendemille=sys.argv[3:] == ["--dendemille"], r22=sys.argv[3:] == ["--r22"],
        opening=sys.argv[3:] == ["--opening"], story=sys.argv[3:] == ["--story"],
        forest=sys.argv[3:] == ["--forest"], santalune=sys.argv[3:] == ["--santalune"],
        viola=sys.argv[3:] == ["--viola"], viola_policy=sys.argv[3:] == ["--viola-policy"],
        viola_item=sys.argv[3:] == ["--viola-item"], full_opening=sys.argv[3:] == ["--full-opening"])
