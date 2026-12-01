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


def run(install, receipt):
    need(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("RUNNER_TEMP"),
         "isolated hosted Windows title proof only")
    runner=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    install,receipt=install.resolve(strict=True),receipt.absolute()
    diagnostic=runner/"mapid-w07b2a-diagnostic.json"
    previews={key:runner/f"mapid-w07b2a-owned-{key}.png" for key in ("recognized","late","last")}
    need(install==runner/"w07b2a-install"/NAME and receipt==runner/"mapid-w07b2a.json" and
         is_dir(install) and not any(os.path.lexists(p) for p in (receipt,diagnostic,*previews.values())),
         "bad title proof paths")
    runtime=install/"runtime"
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
    reader=ForegroundTitle(engine,oracle)
    verified=[]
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
                reason=f"launcher exited before title proof (status {code})"
                break
            seen=windows_for(pids)
            if seen and len(visible)<10:
                ident=tuple((w["pid"],w["type"],w["caption"]) for w in seen)
                if ident not in {tuple((w["pid"],w["type"],w["caption"]) for w in rec) for rec in visible}:
                    visible.append(seen)
            if any(w["type"]=="dialog" for w in seen):
                reason="owned launcher/runtime displayed a modal; no title proof"
                break
            hwnd,pid=reader.window(pids,launcher_pid)
            if hwnd is None:
                verified.clear()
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
                rank={"splash1":1,"splash2":2,"title":3}.get(scene,0)
                if rank>best_recognized_rank and reader.stash_preview("recognized",hwnd,pid):
                    best_recognized_rank=rank
                if (scene=="unrecognized" and (seen_splash2 or evidence["elapsed_ms"]>22_000) and
                    evidence["elapsed_ms"]-last_late_at>=10_000 and reader.stash_preview("late",hwnd,pid)):
                    last_late_at=evidence["elapsed_ms"]
            if best is None or evidence.get("matches",0)>=best.get("matches",0):
                best=evidence
            if not evidence.get("match"):
                verified.clear()
                continue
            if verified and verified[-1]["native_pid"]!=pid:
                verified.clear()
            verified.append(evidence)
            if complete(verified):
                break
        if last_foreground[0] is not None:
            reader.stash_preview("last",*last_foreground)
        job.stop()
    clean=all(is_dir(p) and file_bytes(p/OWNER)==OWNER_BYTES for p in (install,app,save))
    clean=clean and file_bytes(sentinel)==unrelated and not any(p.suffix.lower()==".rxdata" for p in save.iterdir())
    valid=complete(verified)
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
                 "passive_window_is_not_proof":True,"input_sent":False}
        output(diagnostic,details)
        raise RuntimeError("W07b2a not proved: "+json.dumps(details,ensure_ascii=True,separators=(",",":")))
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
    output(receipt,report)
    print(MARKER)


if __name__=="__main__":
    need(len(sys.argv)==3,"expected only title-install path and receipt")
    run(*(Path(i) for i in sys.argv[1:]))
