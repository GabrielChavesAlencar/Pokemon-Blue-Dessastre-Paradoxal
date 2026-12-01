"""Run only the Route 7 Snorlax case against a pinned GitHub Windows throwaway."""
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import zlib

from scripts.android.source_update import compiler_config, write_compiler_ini
from qa_k04_migration import save_namespace_valid
from prepare_restore import Marshal, RubyString, dump

MARKER="KALOS_R07_BRIDGE_POLICY_QA_OK:ESCAPE_DENIED_EFFECTIVE_FOE_KO_ROUNDTRIP_CAVE_SEALED"
FIXED_MARKER="KALOS_R07_AUTHORED_IDENTITY_QA_OK:SNORLAX_L45_ESCAPE_DENIED_KO_ROUNDTRIP_CAVE_SEALED"
STOCK_JOURNEY="27d8669a05baa58ee273b7bea4ebf3cc9f1158ba2b4478c4e5bf83d853b44489"
CANDIDATE_JOURNEY="14d8244e6dcc8adbc640a64ca4b15982660c450ef5f4151a0e052e4bf646d550"
STOCK_AUTHOR="b0ac8b133e6ef91a09974cb5fee8647a4ad47f2878c785ebb94bfb4357c660b5"
CANDIDATE_AUTHOR="498cdee06d7179198b4ee98bcbe8f84c57306a0a39abfc2c7ea96d35ea4b4415"
BRANCH=r"""    begin
      load "Data/kalos-r07-snorlax-qa.rb"
      KalosSnorlaxWindowsProof.run
    rescue Exception => e
      errors = []
      cursor = e
      4.times do
        break unless cursor
        errors << cursor.class.to_s + ":" + cursor.message.to_s[0, 600] + "\n" +
                  (cursor.backtrace || []).first(16).join("\n")
        cursor = cursor.cause
      end
      File.write("Data/kalos-r07-snorlax-error.txt", errors.join("\nCAUSE: "))
      exit! 1
    end
    exit
"""



def need(ok,reason):
    if not ok:
        raise ValueError(reason)


def physical_maps(base):
    return {p.name:sha256(p.read_bytes()).digest() for p in (base/"Data").glob("Map*.rxdata")}


def exact(path,digest):
    need(path.is_file() and not path.is_symlink(),"Not a direct candidate input: "+str(path.name))
    raw=path.read_bytes()
    received=sha256(raw).hexdigest()
    need(received==digest,f"Unexpected source checksum {path.name}: bytes={len(raw)} sha256={received} expected={digest}")
    print(f"R07_NATIVE_INPUT_PIN {path.name} bytes={len(raw)} sha256={received}",flush=True)
    return raw


def identity_overlay(stock,work,maps,candidate):
    fresh=work/"kalos-r07-snorlax-identity-overlay"
    need(not fresh.exists() and not fresh.is_symlink(),"Identity overlay must be fresh")
    exact(stock/"KalosRouteSeven.rb",STOCK_AUTHOR)
    script=exact(candidate/"KalosRouteSeven.rb",CANDIDATE_AUTHOR)
    fresh.mkdir()
    for name in (*maps,"MapInfos.rxdata","manifest.qa.json","steps.txt",
                 "KalosOpeningStory.rb","KalosPostViola.rb","KalosCamphrier.rb"):
        direct=stock/name
        need(direct.is_file() and not direct.is_symlink(),"Unexpected detached stage input")
        (fresh/name).write_bytes(direct.read_bytes())
    (fresh/"KalosRouteSeven.rb").write_bytes(script)
    return fresh


def mount(base,out,copy,maps,check, *, identity=False):
    shutil.copytree(base,copy)
    if identity:
        candidate=check.parent/"identity_candidate"
        plugin=copy/"Plugins/ZZZZ Blue Story and Presentation/Journey.rb"
        exact(plugin,STOCK_JOURNEY)
        newer=exact(candidate/"Journey.rb",CANDIDATE_JOURNEY)
        plugin.write_bytes(newer)
        old_cache=copy/"Data/PluginScripts.rxdata"
        need(old_cache.is_file() and not old_cache.is_symlink(),"Copied plugin cache not present")
        old_cache.unlink()  # Recompile the one change only in this scratch game.
    for n in maps:
        target=copy/"Data"/n
        need(not target.exists() and not target.is_symlink(),"QA MapID already occupied")
        shutil.copyfile(out/n,target)
    shutil.copyfile(out/"MapInfos.rxdata",copy/"Data/MapInfos.rxdata")
    namespace="Kalos R07 Snorlax QA Fixture"
    cfg=copy/"mkxp.json"
    cfg.write_text(compiler_config(cfg.read_text(encoding="utf-8-sig"),namespace),encoding="utf8")
    need(save_namespace_valid(copy,namespace),"Wrong save namespace")
    write_compiler_ini(copy)
    target=copy/"Data/Scripts.rxdata"
    rows=Marshal(target.read_bytes()).read()
    _,main=next((n,row) for n,row in enumerate(rows) if row[1]==b"Main")
    source=zlib.decompress(main[2]).decode("utf8")
    gate="    Game.set_up_system"
    need(source.count(gate)==1,"Unexpected original process entrypoint")
    main[2]=RubyString(zlib.compress(source.replace(gate,BRANCH+gate).encode("utf8")))
    target.write_bytes(b"\x04\x08"+dump(rows))
    shutil.copyfile(check,copy/"Data/kalos-r07-snorlax-qa.rb")
    for file in (base.parent/"world-source-mesa").rglob("*.dll"):
        if file.parent.name.lower()=="x64" and not (copy/file.name).exists():
            shutil.copyfile(file,copy/file.name)
    need((copy/"opengl32.dll").is_file(),"Pinned runner driver missing")


def run(base,out, *, identity=False):
    need(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and
         os.getenv("RUNNER_ENVIRONMENT")=="github-hosted","Hosted disposable Windows only")
    work=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    base,out=base.resolve(strict=True),out.resolve(strict=True)
    need(base==work/"BlueFontes" and out==work/"kalos-r07-snorlax-overlay","Untrusted QA scope")
    ids=list(json.loads((out/"manifest.qa.json").read_bytes())["ids"].values())
    need(len(ids)==len(set(ids))==21 and all(type(i) is int and 1<=i<=441 for i in ids),"Invalid QA map aliases")
    maps=tuple(f"Map{i:03d}.rxdata" for i in ids)
    existing=physical_maps(base)
    need(not set(maps)&existing.keys(),"QA alias would overwrite legacy map")
    source=Path(__file__).resolve().parent
    exact(out/"KalosRouteSeven.rb",STOCK_AUTHOR)
    original_plugin=base/"Plugins/ZZZZ Blue Story and Presentation/Journey.rb"
    exact(original_plugin,STOCK_JOURNEY)
    if identity:
        out=identity_overlay(out,work,maps,source/"identity_candidate")
    scope="kalos-r07-snorlax"+("-identity" if identity else "")
    expected=FIXED_MARKER if identity else MARKER
    proof,trace=out/"native-proof.txt",out/"stages.txt"
    for attempt in (1,2):
        need(not proof.exists(),"Unexpected stale QA proof")
        trace.unlink(missing_ok=True)
        copy=work/f"{scope}-throwaway-{attempt}"
        mount(base,out,copy,maps,source/"check_snorlax.rb",identity=identity)
        profile=work/f"{scope}-profile-{attempt}"
        profile.mkdir()
        env={**os.environ,"APPDATA":str(profile),"LOCALAPPDATA":str(profile),"KALOS_R07_OVERLAY":str(out)}
        error=copy/"Data/kalos-r07-snorlax-error.txt"
        with (profile/"engine.txt").open("wb") as log, subprocess.Popen(
            [str(copy/"Game.exe"),"debug"],cwd=copy,env=env,stdin=subprocess.DEVNULL,
            stdout=log,stderr=subprocess.STDOUT,
        ) as app:
            launched=time.monotonic()
            while app.poll() is None:
                duration=time.monotonic()-launched
                if duration>250 or (duration>80 and not trace.is_file()):
                    app.kill()
                    break
                time.sleep(0.5)
        body=trace.read_text("ascii") if trace.is_file() else "(native probe never started)"
        print(f"Snorlax Game.exe attempt {attempt}, exit {app.returncode}",flush=True)
        print(body[-4500:],flush=True)
        if error.is_file():
            print(error.read_text(encoding="utf8",errors="replace")[:10000],flush=True)
            raise RuntimeError("Native Snorlax scene aborted")
        if app.returncode==0 and proof.is_file() and proof.read_text("ascii")==expected:
            need(physical_maps(base)==existing,"Original installed map data changed")
            held=physical_maps(copy)
            need(all(held[n]==h for n,h in existing.items() if n!="MapInfos.rxdata"),"Prior map changed in fixture")
            need(not (copy/"Data/blue-kalos-route-seven-ready.txt").exists(),"Unexpected Route 7 readiness marker survived trial")
            exact(original_plugin,STOCK_JOURNEY)
            print(expected,flush=True)
            return
    raise RuntimeError("No authentic Snorlax receipt from either isolated attempt")


if __name__=="__main__":
    if sys.argv[3:] not in ([],["--identity"]):
        raise SystemExit("Unsupported Route 7 test scope")
    run(*map(Path,sys.argv[1:3]),identity=sys.argv[3:]==["--identity"])
