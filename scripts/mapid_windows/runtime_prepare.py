"""Prepare the installed Windows runtime without shipping test entry points."""
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import zlib

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/"qa/mapid_lab"),str(ROOT/"scripts/regions"),str(ROOT)]

from decades_9000_install import stage_decades, verify_compiled_decades
from integrated_gate_a_native import (compose, extend, stage_hoenn, stage_unova_witness,
                                      stage_kalos_witness)
from qa_k04_migration import ISOLATED_ORG, jsonc
from scripts.mapid_windows.deployment import all_parents, plain
from scripts.mapid_windows.runtime_kanto import prepare as prepare_kanto
from scripts.mapid_windows.regional_start_stage import prepare as prepare_regional_title
from scripts.official_rules.prepare_restore import Marshal, RubyString, dump

SAVE_ORG="Blue MapID Lab"
SAVE_APP="Windows Isolado"
MARKER="MAPID_SETUP_RUNTIME_COMPILED_NO_QA"
SCRIPT="Data/blue-mapid-setup-compile.rb"
RECEIPT="Data/blue-mapid-setup-compiled.txt"
ERROR="Data/blue-mapid-setup-compile-error.txt"
STAGE="Data/blue-mapid-setup-compile-stage.txt"


def need(ok, why):
    if not ok:
        raise RuntimeError(why)


NUVEMA_METADATA = True

def inject(raw, nonce, hoenn_qa=False, *, physical_ids=None, kalos_compile=False):
    if physical_ids is None:
        index_proof = 'load_data("Data/MapInfos.rxdata").size == 990'
        physical_compile = ""
    else:
        need(len(physical_ids)==991 and list(physical_ids)==sorted(set(physical_ids)) and
             all(type(mid) is int and 1<=mid<=10000 for mid in physical_ids) and 1074 in physical_ids,
             "unexpected physical prologue index proof")
        index_proof = 'load_data("Data/MapInfos.rxdata").keys.sort == [' + ",".join(map(str,physical_ids)) + ']'
        physical_compile = 'BlueMapIDCompileGeography.compile_elm_start("Data/blue-mapid-elm-metadata.txt")'
    mar=Marshal(raw)
    scripts=mar.read()
    main=[r for r in scripts if r[1]==b"Main"]
    need(mar.i==len(raw) and len(main)==1,"non-canonical runtime script archive")
    text=zlib.decompress(main[0][2]).decode("utf8")
    anchor="    Game.set_up_system"
    need(text.count(anchor)==1 and "BlueMapIDCompileGeography" not in text,
         "could not identify the post-compiler boundary")
    for anchor_text,label in (("PluginManager.runPlugins","plugins"), ("Compiler.main","compiler")):
        need(text.count(anchor_text)==1,"could not identify the native preparation phase: "+label)
        text=text.replace(anchor_text,f'File.binwrite("{STAGE}", "{label}")\n    '+anchor_text,1)
    verification = ('      load "Data/blue-mapid-hoenn-start-qa.rb"\n'
                    '      BlueMapIDHoennStartQA.prove("Data/blue-mapid-hoenn-start-metadata.txt")\n') if hoenn_qa else ""
    session = ""
    if kalos_compile:
        need(physical_ids is not None and not hoenn_qa, "Kalos compile QA must have the 991 prologue baseline")
        lab = "Data/blue-mapid-kalos-r04-native-stage"
        session = f'      load "{lab}/KalosWindowsNativeCompileOnly.rb"\n' + \
                  f'      BlueMapIDKalosNativeCompileOnly.apply!(counts,"{nonce}")\n'
    body=f'''    begin
      File.binwrite("{STAGE}", "geography")
      raise "wrong build context" unless ENV["BLUE_MAPID_SETUP_NONCE"] == "{nonce}"
      raise "compiler has not consumed request" if File.exist?("Data/blue-compile-request.txt")
      raise "invalid indexed maps" unless {index_proof}
      load "{SCRIPT}"
      counts = [
        BlueMapIDCompileGeography.compile_johto("Data/blue-mapid-ia02-johto-connections.txt"),
        BlueMapIDCompileGeography.compile_hoenn("Data/blue-mapid-ib04-hoenn-metadata.txt"),
        BlueMapIDCompileGeography.compile_hoenn_start("Data/blue-mapid-hoenn-start-metadata.txt"),
        BlueMapIDCompileGeography.compile_unova("Data/blue-mapid-ib04-unova-encounters.txt"),
        BlueMapIDCompileGeography.mount_kalos("Data/blue-mapid-ib04k-overlay").fetch("doors").size
      ]
      raise "unexpected compiled regions" unless counts == [42,2,2,1,20]
      {'BlueMapIDCompileGeography.compile_nuvema' if NUVEMA_METADATA else ''}
      {physical_compile}
{verification}{session}      File.binwrite("{RECEIPT}", "{nonce}," + counts.join(","))
    rescue Exception => e
      File.binwrite("{ERROR}",e.full_message)
      exit! 1
    end
    exit
'''
    main[0][2]=RubyString(zlib.compress(text.replace(anchor,body+anchor).encode("utf8")))
    return b"\x04\x08"+dump(scripts)


def isolate_mkxp(game):
    path=plain(game/"mkxp.json")
    doc=jsonc(path.read_text(encoding="utf-8-sig"))
    need(doc.get("dataPathOrg")==ISOLATED_ORG and
         isinstance(doc.get("dataPathApp"),str) and
         not any(k in doc for k in ("preloadScript","gameFolder","execName")),
         "unexpected stock save namespace or executable override")
    doc.update(dataPathOrg=SAVE_ORG,dataPathApp=SAVE_APP,windowTitle="Blue MapID Lab")
    path.write_text(json.dumps(doc,ensure_ascii=False,indent=2)+"\n",encoding="utf8")


def run_native(game,tmp,mesa,*,physical_ids=None,unova_trial_ids=None,unova_trial_option=None,kalos_compile=False):
    if kalos_compile:
        need(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and
             os.getenv("RUNNER_ENVIRONMENT")=="github-hosted" and
             os.getenv("GITHUB_REPOSITORY")=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
             os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-windows-kalos-r04-native-compile" and
             physical_ids is not None and unova_trial_ids is None and mesa is not None,
             "Native Kalos compile is restricted to its own disposable workflow")
    need(unova_trial_option is None or unova_trial_ids is not None,"native Unova test switch without scope")
    if unova_trial_ids is not None:
        need(os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("RUNNER_ENVIRONMENT")=="github-hosted" and
             os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-unova-windows-consolidated" and
             os.getenv("GITHUB_REPOSITORY")=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
             physical_ids is not None, "the separate Unova compiler must run only on hosted Windows")
    data=game/"Data"
    scripts=plain(data/"Scripts.rxdata")
    prior=scripts.read_bytes()
    nonce=secrets.token_hex(16)
    receipt=game/RECEIPT
    err=game/ERROR
    profile=tmp/"blue-mapid-setup-build-profile"
    profile.mkdir()
    env={k:v for k,v in os.environ.items() if not any(t in k.upper() for t in ("TOKEN","SECRET"))}
    for k,d in {"APPDATA":"roaming","LOCALAPPDATA":"local","USERPROFILE":"home"}.items():
        (profile/d).mkdir()
        env[k]=str(profile/d)
    env["BLUE_MAPID_SETUP_NONCE"]=nonce
    installed_mesa=[]
    if mesa is not None:
        need(os.getenv("GITHUB_ACTIONS")=="true","renderer fixture is CI-only")
        for name in ("opengl32.dll","libglapi.dll","libgallium_wgl.dll"):
            dest=plain(game/name)
            need(not os.path.lexists(dest),"would replace existing renderer")
            src=all_parents(mesa/"x64"/name)
            if src.is_file():
                shutil.copyfile(src,dest)
                installed_mesa.append(dest)
        need(any(x.name=="opengl32.dll" for x in installed_mesa),"verified CI renderer missing")
        env.update(GALLIUM_DRIVER="llvmpipe",ALSOFT_DRIVERS="null")
    hoenn_qa = (os.getenv("GITHUB_ACTIONS") == "true" and
                os.getenv("GITHUB_REF") == "refs/heads/qa/mapid-hoenn-start-metadata")
    probe = plain(game / "Data/blue-mapid-hoenn-start-qa.rb")
    if hoenn_qa:
        need(not os.path.lexists(probe), "Hoenn proof path already exists")
    try:
        if hoenn_qa:
            source = ROOT / "qa/mapid_lab"
            with probe.open("xb") as out:
                out.write((source / "integrated_gate_b_hoenn.rb").read_bytes())
                out.write(b"\n")
                out.write((source / "hoenn_start_native.rb").read_bytes())
        built=inject(prior,nonce,hoenn_qa,physical_ids=physical_ids,kalos_compile=kalos_compile)
        if unova_trial_ids is not None:
            from qa.mapid_lab.unova_windows_trial_compile import expand_compiler_archive
            from qa.mapid_lab.unova_windows_trial_scope import OPTION
            built=expand_compiler_archive(built,physical_ids,unova_trial_ids,unova_trial_ids,nonce=nonce,opt_in=OPTION if unova_trial_option is None else unova_trial_option)
        scripts.write_bytes(built)
        for i in range(2):
            log=profile/("engine-"+str(i)+".log")
            with log.open("xb") as stream:
                proc=subprocess.Popen([str(game/"Game.exe")],cwd=game,env=env,stdin=subprocess.DEVNULL,
                                      stdout=stream,stderr=subprocess.STDOUT)
                try:
                    status=proc.wait(timeout=420)
                except subprocess.TimeoutExpired:
                    if os.getenv("GITHUB_ACTIONS")=="true":
                        from windows_owned_job import windows_for
                        print("MAPID_SETUP_COMPILE_WINDOWS",json.dumps(windows_for({proc.pid})),flush=True)
                    proc.kill()
                    proc.wait()
                    stage=game/STAGE
                    phase=stage.read_text(encoding="ascii") if stage.is_file() else "before Ruby Main"
                    detail=log.read_text(encoding="utf8",errors="replace")[-8000:]
                    raise RuntimeError("native compile timed out in "+phase+"\n"+detail) from None
            need(not err.is_file(),err.read_text(encoding="utf8",errors="replace")[-6500:] if err.is_file()
                 else "native compile refused")
            need(status==0,"native compile failed: "+log.read_text(encoding="utf8",errors="replace")[-5000:])
            if receipt.is_file():
                break
        need(receipt.is_file() and receipt.read_text(encoding="ascii")==nonce+",42,2,2,1,20" and
             (data/"PluginScripts.rxdata").is_file() and not (data/"blue-compile-request.txt").exists(),
             "native compile receipt was not completed")
        if kalos_compile:
            payload=plain(game/"Data/blue-mapid-kalos-r04-native-proof.txt").read_text(encoding="ascii").strip().split(",")
            need(payload[:4]==[nonce,"991","20","218"] and payload[-2:]==["2","12"],
                 "Native same-process Kalos compiler proof lacks the current nonce")
        if hoenn_qa:
            print("MAPID_HOENN_START_FIELDS_OK ids=2000,2004 prior_records=unchanged "
                  "negative_controls=3 dive=2002,2003,2002 xy=10,3",flush=True)
    finally:
        scripts.write_bytes(prior)
        if hoenn_qa:
            probe.unlink(missing_ok=True)
        for p in installed_mesa:
            p.unlink()
    need(scripts.read_bytes()==prior, "temporary Main bootstrap was not restored")


def prepare(tmp, *, mesa=None):
    game=all_parents(ROOT/".blue-work/kanto-mapid-reindexed-182").resolve(strict=True)
    tmp=all_parents(Path(tmp)).resolve(strict=True)
    compose(game,tmp)
    index,mounted=extend(game,tmp)
    need(len(index)==990,"unexpected runtime index")
    prepare_kanto(game,tmp/"blue-mapid-pilot-former.json")
    stage_hoenn(game,tmp,witness=False,start_metadata=True)
    stage_unova_witness(game,tmp,witness=False)
    stage_kalos_witness(game,tmp,mounted,witness=False)
    stage_decades(ROOT, game, tmp)
    prepare_regional_title(game)
    return finish_prepared(game,tmp,mesa=mesa)


def finish_prepared(game,tmp,*,mesa=None,physical_ids=None,kalos_compile=False):
    isolate_mkxp(game)
    # Structural K06 QA creates one literal, non-save sentinel. Never publish it,
    # and never remove any other file from a saves directory.
    from k06_approach_migration import SAVE as K06_SENTINEL
    sentinel=all_parents(game/K06_SENTINEL)
    discarded=plain(tmp/"blue-mapid-k06-synthetic-sentinel.txt")
    need(sentinel.is_file() and sentinel.read_bytes()==b"test save marker; not actual game data"
         and not os.path.lexists(discarded), "unexpected K06 synthetic staging witness")
    with discarded.open("xb") as out:
        out.write(sentinel.read_bytes())
    sentinel.unlink()
    need(not any(sentinel.parent.iterdir()),"unexpected file in the staged save directory")
    sentinel.parent.rmdir()
    # Persist the approved in-game event handlers, not the playthrough probes.
    plugin=game/"Plugins/ZZZZ MapID Lab Unova"
    plugin.mkdir()
    (plugin/"meta.txt").write_text("Name = Blue MapID Lab Unova\nVersion = 1.0\nEssentials = 21.1\n",
                                   encoding="utf8")
    (game/"Data/blue-mapid-ur03-story.rb").rename(plugin/"Story.rb")
    with (game/SCRIPT).open("xb") as out:
        out.write((ROOT/"scripts/mapid_windows/CompileGeography.rb").read_bytes())
    (game/"Data/blue-compile-request.txt").write_bytes(b"compile")
    native_path=game
    if tmp==ROOT.parent/"scratch" and ROOT.parent.name.startswith("recipe-"):
        # mkxp uses a legacy filesystem path limit before Ruby starts on Windows.
        # Temporarily move the same tree closer to LocalAppData; no second copy.
        native_path=plain(ROOT.parent/"run")
        need(not os.path.lexists(native_path),"short native build path already occupied")
        os.rename(game,native_path)
    try:
        for rel in ("Game.exe","Game.ini","mkxp.json","Data/Scripts.rxdata"):
            need(plain(native_path/rel).is_file(),"native input missing: "+rel)
        run_native(native_path,tmp,mesa,physical_ids=physical_ids,kalos_compile=kalos_compile)
        verify_compiled_decades(native_path / "Data", nuvema_metadata=NUVEMA_METADATA,physical_ids=physical_ids)
    finally:
        if native_path!=game:
            os.rename(native_path,game)
    empty_save=plain(game/"saves")
    if empty_save.exists():
        need(empty_save.is_dir() and not any(empty_save.iterdir()),
             "nonempty saves folder refused; no save is removed")
        empty_save.rmdir()
    for rel in (SCRIPT,RECEIPT,STAGE,"Data/blue-mapid-ia02-johto-connections.txt",
                "Data/blue-mapid-ib03-index.txt","Data/blue-mapid-ib04-hoenn-metadata.txt",
                "Data/blue-mapid-hoenn-start-metadata.txt",
                "Data/blue-mapid-ib04-unova-encounters.txt"):
        plain(game/rel).unlink()
    shutil.rmtree(plain(game/"Data/blue-mapid-ib04k-overlay"))
    need(not any((game/"Data").glob("blue-mapid-ib04*")) and
         not (game/"Data/blue-mapid-ia02.rb").exists(),"playthrough artifacts leaked into runtime")
    if physical_ids is not None:
        plain(game/"Data/blue-mapid-elm-metadata.txt").unlink()
    print(MARKER,f"maps={991 if physical_ids is not None else 990} johto_edges=42 hoenn_records=4"
                 " unova_tables=1 kalos_doors=20 installed=0",flush=True)
    return game


if __name__=="__main__":
    tmp,mesa=(Path(p).resolve(strict=True) for p in sys.argv[1:])
    need(os.getenv("GITHUB_ACTIONS")=="true" and
         os.getenv("GITHUB_REF")=="refs/heads/feature/mapid-windows-integrado" and
         tmp==Path(os.environ["RUNNER_TEMP"]).resolve(strict=True),
         "only the disposable Windows workflow may invoke this verification")
    prepare(tmp,mesa=mesa)
