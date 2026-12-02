"""Witness the unmodified title externally; not save or full W07 acceptance."""
import json
from collections import Counter
import os
from pathlib import Path
import re
import secrets
import sys
import tempfile
import time

from crash_recovery import file_bytes, is_dir, no_link
from stage_windows_native_title import ALIAS, MARKER, ORG, sha
from stage_windows_native_launcher import INTRO_ASSETS
from verify_windows_launcher import NAME, OWNER, OWNER_BYTES, SELECTORS
from windows_boot import DONOR, SCRIPT_SHA, need
from windows_owned_job import OwnedWindowsJob, windows_for
from windows_title_evidence import ART_SHA256, ART_SIZE, ForegroundTitle
from native_modular_title import ASSET_PACKAGE, COMPOSITION, PINNED_SOURCES, ModularOracle, verify_modular_package


def output(path, doc):
    with path.open("x",encoding="utf-8") as f:
        json.dump(doc,f,indent=2)
        f.write("\n")


def complete(sequence):
    return (len(sequence)>=4 and sequence[-1]["elapsed_ms"]-sequence[0]["elapsed_ms"]>=900 and
            all(x["modular_title"]["stable_logos"] for x in sequence) and
            any(x["modular_title"]["prompt_seen"] for x in sequence) and
            len({x["modular_title"]["animation_signature"] for x in sequence if
                 x["modular_title"]["animation_signature"]})>=2)


def run(install, receipt, *, menu=False, continue_save=False, high_continue=False, w09_fixture_source=False):
    need(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("RUNNER_TEMP"),
         "isolated hosted Windows title proof only")
    runner=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    install,receipt=install.resolve(strict=True),receipt.absolute()
    tag=("mapid-w07b2d-high-continue" if high_continue else "mapid-w07b2c-continue" if continue_save else
         "mapid-w07b2b-menu" if menu else "mapid-w07b2a")
    diagnostic=runner/f"{tag}-diagnostic.json"
    previews={key:runner/f"{tag}-owned-{key}.png" for key in ("recognized","late","last")}
    need(install==runner/"w07b2a-install"/NAME and receipt==runner/f"{tag}.json" and
         is_dir(install) and not any(os.path.lexists(p) for p in (receipt,diagnostic,*previews.values())),
         "bad title proof paths")
    runtime=install/"runtime"
    if w09_fixture_source:
        need(high_continue and menu and continue_save,"W09 source is limited to the native high Continue path")
    launcher,engine=install/(NAME+".exe"),runtime/"Game.exe"
    config=runtime/"mkxp.json"
    scripts=runtime/"Data"/"Scripts.rxdata"
    title=runtime/"Graphics"/"Titles"/"title.png"
    stage=json.loads(file_bytes(install/"native-title-stage.json"))
    native_config=file_bytes(config)
    need(sha(file_bytes(engine))==stage["runtime"] and sha(native_config)==stage["configuration"] and
         sha(file_bytes(scripts))==stage["original_scripts"]==SCRIPT_SHA and
         sha(file_bytes(title))==stage["title_png"]==ART_SHA256 and
         stage["intro_assets"]==INTRO_ASSETS and stage["org"]==ORG and stage["app"]==ALIAS and
         stage["active_modular_title"]==verify_modular_package(runtime) and
         stage["renderer"].get("opengl32.dll")==sha(file_bytes(runtime/"opengl32.dll")) and
         file_bytes(install/OWNER)==OWNER_BYTES and
         b'"dataPathApp": "QA-Native-Title"' in native_config and
         not re.search(rb'^\s*"(preloadScript|debugMode|execName|gameFolder)"\s*:',native_config,re.M) and
         not os.path.lexists(runtime/"BlueMapIDObserver.rb"),
         "stock bootstrap or attestation input changed")
    launcher_hash=sha(file_bytes(launcher))
    need(launcher_hash!=stage["runtime"],"launcher must be a distinct executable")
    roaming,local=(Path(os.environ[x]).resolve(strict=True) for x in ("APPDATA","LOCALAPPDATA"))
    need(not os.path.lexists(roaming/ORG) and not os.path.lexists(local/ORG),"preexisting title Lab namespace")
    app=local/ORG/ALIAS/"App"
    save=roaming/ORG/ALIAS
    scratch=Path(tempfile.mkdtemp(prefix="w07b2a-title-",dir=runner))
    fake_legacy=scratch/"Blue-Story"
    fake_legacy.mkdir()
    sentinel=fake_legacy/"Game.rxdata"
    unrelated=b"unrelated synthetic baseline save\0"+secrets.token_bytes(16)
    sentinel.write_bytes(unrelated)
    env={k:v for k,v in os.environ.items() if k not in SELECTORS and not any(
        w in k.upper() for w in ("TOKEN","SECRET","PASSWORD"))}
    env.update(GALLIUM_DRIVER="llvmpipe",ALSOFT_DRIVERS="null")
    oracle=ModularOracle.from_runtime(runtime)
    menu_oracle=map_oracle=fixture=overlay=None
    if menu:
        from windows_load_menu import EmptyMenuOracle, MARKER as MENU_MARKER, ART as MENU_ART, PLUGIN, PLUGIN_SHA, press_space
        menu_oracle=EmptyMenuOracle.from_runtime(runtime,continue_mode=continue_save)
    if continue_save:
        from native_airport_oracle import AirportOracle, HighAirportOracle, CAMERA, TILESET, TILESET_BLOB
        from windows_continue_state import MARKER as CONTINUE_MARKER, MAP_SHA, check_slot, make_fixture, stage_fixture
        if high_continue:
            from high_continue_overlay import Overlay, MAP_ID as HIGH_ID
            overlay=Overlay.from_runtime(runtime)
        native_slot,fixture=make_fixture(runtime,scratch,env,stage,secrets.token_hex(12),overlay=overlay,
                                         w09_source=w09_fixture_source)
        if overlay:
            overlay.mount(runtime,disk=True)
            map_oracle=HighAirportOracle.from_runtime(runtime,overlay)
        else:
            map_oracle=AirportOracle.from_runtime(runtime)
        stage_fixture(roaming,save,native_slot)
    reader=ForegroundTitle(engine,oracle,menu_oracle,map_oracle)
    verified=[]
    input_proof=None
    input_attempt=None
    select_attempt=None
    select_proof=None
    map_verified=[]
    menu_verified=[]
    best=None
    visible=[]
    counts={}
    timeline=[]
    latest=None
    last_foreground=(None,None)
    last_late_at=0
    seen_splash2=False
    best_recognized_rank=0
    reason="owned native window did not prove the stock title"
    with (scratch/"owned-launcher.log").open("xb") as log, OwnedWindowsJob() as job:
        launcher_pid=job.start(launcher,fake_legacy,env,log,())
        began=time.monotonic()
        until=began+75
        while time.monotonic()<until:
            code=job.poll(270)
            pids=job.pids()
            if code is not None:
                reason=f"launcher exited before native scene proof (status {code})"
                break
            seen=windows_for(pids)
            if seen and len(visible)<10:
                ident=tuple((w["pid"],w["type"],w["caption"]) for w in seen)
                if ident not in {tuple((w["pid"],w["type"],w["caption"]) for w in rec) for rec in visible}:
                    visible.append(seen)
            if any(w["type"]=="dialog" for w in seen):
                reason="owned launcher/runtime displayed a native modal; no proof"
                break
            hwnd,pid=reader.window(pids,launcher_pid)
            if hwnd is None:
                (map_verified if select_proof else menu_verified if input_proof else verified).clear()
                continue
            evidence=reader.sample(hwnd,pid)
            evidence["elapsed_ms"]=round(1000*(time.monotonic()-began))
            evidence["native_pid"]=pid
            for method,sample in evidence.get("captured_methods",{}).items():
                counts.setdefault(method,Counter())[sample["scene"]]+=1
            if evidence.get("captured_methods"):
                latest=evidence
                last_foreground=(hwnd,pid)
                scene=evidence["scene"]
                if len(timeline)<32 and (not timeline or timeline[-1]["scene"]!=scene):
                    timeline.append({"scene":scene,"elapsed_ms":evidence["elapsed_ms"]})
                seen_splash2 = seen_splash2 or scene=="splash2"
                rank={"splash1":1,"splash2":2,"title":3,"load_menu":4,"checkpoint_map":5}.get(scene,0)
                if rank>best_recognized_rank and reader.stash_preview("recognized",hwnd,pid):
                    best_recognized_rank=rank
                if (scene=="unrecognized" and (seen_splash2 or evidence["elapsed_ms"]>22_000) and
                    evidence["elapsed_ms"]-last_late_at>=10_000 and reader.stash_preview("late",hwnd,pid)):
                    last_late_at=evidence["elapsed_ms"]
            if best is None or evidence.get("matches",0)>=best.get("matches",0):
                best=evidence
            if select_proof:
                exact_map=evidence.get("scene")=="checkpoint_map" and evidence.get("checkpoint_map",{}).get("match")
                if not exact_map or pid!=select_proof["owned_native_pid"] or hwnd!=title_window:
                    map_verified.clear()
                    continue
                map_verified.append(evidence)
                if len(map_verified)>=4 and map_verified[-1]["elapsed_ms"]-map_verified[0]["elapsed_ms"]>=900:
                    break
                continue
            if input_proof:
                # Same engine PID and window, selected Continue panel only.
                exact_menu = evidence.get("scene")=="load_menu" and evidence.get("load_menu",{}).get("match")
                if not exact_menu or pid!=input_proof["owned_native_pid"] or hwnd!=title_window:
                    menu_verified.clear()
                    continue
                menu_verified.append(evidence)
                if len(menu_verified)>=4 and menu_verified[-1]["elapsed_ms"]-menu_verified[0]["elapsed_ms"]>=900:
                    if not continue_save:
                        break
                    select_attempt=evidence["elapsed_ms"]
                    try:
                        select_proof=press_space(reader,job,launcher_pid,hwnd,pid,save,slot_sha=fixture["slot_sha256"])
                    except (OSError,ValueError) as error:
                        reason=str(error)
                        break
                    select_proof["after_ms"]=evidence["elapsed_ms"]
                    reason="native Continue did not render the pinned Airport checkpoint after selection"
                    until=time.monotonic()+35
                continue
            if not evidence.get("match"):
                verified.clear()
                continue
            if verified and verified[-1]["native_pid"]!=pid:
                verified.clear()
            verified.append(evidence)
            if complete(verified):
                if not menu:
                    break
                # Let the actual flashing prompt reach its normal update
                # loop before the only input. Require a fresh exact title
                # frame at the moment of dispatch; never send from a splash.
                first_prompt=next(x["elapsed_ms"] for x in verified if x["modular_title"]["prompt_seen"])
                if evidence["elapsed_ms"]-first_prompt<1250:
                    continue
                title_window=hwnd
                input_attempt=evidence["elapsed_ms"]
                try:
                    input_proof=press_space(reader,job,launcher_pid,hwnd,pid,save,
                                            slot_sha=fixture["slot_sha256"] if fixture else None)
                except (OSError, ValueError) as error:
                    reason=str(error)
                    break
                input_proof["after_ms"]=evidence["elapsed_ms"]
                reason=("one physical Space did not render the stock Continue menu" if continue_save else
                        "one accepted physical Space did not prove the stock empty load menu")
                until=time.monotonic()+30
        if last_foreground[0] is not None:
            reader.stash_preview("last",*last_foreground)
        job.stop()
    clean=all(is_dir(p) and file_bytes(p/OWNER)==OWNER_BYTES for p in (install,app,save))
    clean=clean and file_bytes(sentinel)==unrelated
    if continue_save:
        try:
            check_slot(save,fixture["slot_sha256"])
            clean=clean and fixture["generation_pid"]!=launcher_pid and (not select_proof or
                        fixture["generation_pid"]!=select_proof["owned_native_pid"])
            if overlay:
                overlay.verify(runtime,disk=True)
                verified_map_oracle=HighAirportOracle.from_runtime(runtime,overlay)
            else:
                verified_map_oracle=AirportOracle.from_runtime(runtime)
            clean=clean and verified_map_oracle.groups==map_oracle.groups
        except (OSError,ValueError):
            clean=False
    else:
        clean=clean and not any(p.suffix.lower()==".rxdata" for p in save.iterdir())
    native_title=complete(verified)
    native_menu=bool(input_proof and len(menu_verified)>=4 and
                     menu_verified[-1]["elapsed_ms"]-menu_verified[0]["elapsed_ms"]>=900)
    native_map=bool(select_proof and len(map_verified)>=4 and
                     map_verified[-1]["elapsed_ms"]-map_verified[0]["elapsed_ms"]>=900)
    valid=native_title and (not menu or native_menu) and (not continue_save or native_map)
    if menu:
        verified_assets=menu_oracle.from_runtime(runtime,continue_mode=continue_save)
        need(verified_assets.groups==menu_oracle.groups,"native menu art changed while running")
    if not valid or not clean:
        for kind, preview in reader.preview_candidates.items():
            with previews[kind].open("xb") as f:
                f.write(preview["png"])
        details={"result":reason if not valid else "title matched but Lab root isolation did not",
                 "best_sample":best,"final_sample":latest,"owned_window_samples":visible,
                 "capture_classifications_by_method":counts,"observed_scene_transitions":timeline,
                 "stable_sequence_samples":len(verified),
                 "stock_prompt_seen":any(x["modular_title"]["prompt_seen"] for x in verified),
                 "animated_background_signatures":len({x["modular_title"]["animation_signature"] for x in verified}),
                 "private_previews":{kind:{"basis":"64x48 quantized exact-owned client only",
                                         "scene":p["class"],"method":p["method"]}
                                     for kind,p in reader.preview_candidates.items()},
                 "passive_window_is_not_proof":True,"input_attempt_after_ms":input_attempt,
                 "input_sent":bool(input_proof),"native_menu_samples":menu_verified,
                 "continue_attempt_after_ms":select_attempt,"continue_input_sent":bool(select_proof),
                 "checkpoint_map_samples":map_verified}
        output(diagnostic,details)
        raise RuntimeError(tag+" not proved: "+json.dumps(details,ensure_ascii=True,separators=(",",":")))
    need(sha(file_bytes(scripts))==SCRIPT_SHA and sha(file_bytes(config))==stage["configuration"],
         "unmodified Main and app settings not preserved")
    report={"marker":MARKER,"revision":os.environ["GITHUB_SHA"],"donor":DONOR,
            "launcher_sha256":launcher_hash,"native_engine_sha256":stage["runtime"],
            "unchanged_native_scripts":SCRIPT_SHA,"application_identity":{"org":ORG,"app":ALIAS},
            "title_reference":{"original_size":ART_SIZE,"active_plugin": "Modular Title Screen v21",
                               "pinned_ruby_source_git_blobs":PINNED_SOURCES,"pinned_sprite_git_blobs":ASSET_PACKAGE,
                               "actual_composition":{k: {"size":v[0],"origin":v[1],"sha256":v[2],
                                                          "opaque_grid_points":v[3]} for k,v in COMPOSITION.items()},
                               "legacy_flat_title_png_sha256":ART_SHA256,
                               "required_prompt_at_least_once":True,
                               "required_animation_signatures":2},
            "launcher_pid":launcher_pid,"samples":verified,
            "no_preload":True,"capture_classifications_by_method":counts,"observed_scene_transitions":timeline,
            "input_sent":False,"save_slot_created":False,"unrelated_synthetic_fixture_unchanged":True,
            "scope":"external visible actual donor MODTS title through a distinct launcher; no memory observer or native save/write proof"}
    if menu:
        report.update(marker=MENU_MARKER, input_sent=True, input_proof=input_proof,
                      load_menu={"expected": "native empty New Game/Options menu; Continue absent",
                                 "pinned_menu_art":MENU_ART,"pinned_save_selector_git_blob":{PLUGIN:PLUGIN_SHA},
                                 "samples":menu_verified},
                      continue_visible=False,
                      scope="stock no-arg title to empty native load menu; no Continue or native save/write/reload proof")
    if continue_save:
        report.update(marker=CONTINUE_MARKER,save_slot_created=True,continue_visible=True,fixture=fixture,
                      slot_unchanged_after_cold_continue=True, continue_selection=select_proof,
                      load_menu={**report["load_menu"],"expected":"stock selected 222px Continue/File A panel"},
                      checkpoint={"map":32,"xy":[12,16],"camera":CAMERA,
                                  "original_map_sha256":MAP_SHA,"original_tileset_git_blob":{TILESET:TILESET_BLOB},
                                  "samples":map_verified},
                      scope="normal desktop Continue of one genuine Lab-only synthetic slot on stock low Map032; no high-ID or W07 claim")
    if high_continue:
        report.update(marker="MAPID_W07B2D_WINDOWS_NATIVE_HIGH_COLD_CONTINUE_OK", lab_profile=overlay.facts(),
                      checkpoint={"map":HIGH_ID,"xy":[12,16],"camera":CAMERA,
                                  "original_control_map_sha256":MAP_SHA, "original_tileset_git_blob":{TILESET:TILESET_BLOB},
                                  "negative_images":["original low 32","serialized high A"],
                                  "mandatory_disk_only_regions":list(map_oracle.witness),
                                  "samples":map_verified},
                      scope="normal desktop true File A on Map1000, accepts only the on-disk B checkpoint; no production or Android proof")
    output(receipt,report)
    print(report["marker"])


if __name__=="__main__":
    mode=sys.argv[3:]
    w09_mode=mode==["--continue-high","--w09-fixture-source"]
    if w09_mode:
        mode=["--continue-high"]
    need(mode in ([],["--load-menu"],["--continue-save"],["--continue-high"]) and len(sys.argv)>=3,
         "expected title-install path and receipt, optionally --load-menu, --continue-save or --continue-high")
    run(*(Path(i) for i in sys.argv[1:3]),menu=bool(mode),
        continue_save=mode in (["--continue-save"],["--continue-high"]),high_continue=mode==["--continue-high"],
        w09_fixture_source=w09_mode)
