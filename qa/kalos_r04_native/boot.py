"""Run only the post-Viola case against a pinned GitHub Windows throwaway."""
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

MARKER="KALOS_R04_LUMIOSE_NATIVE_OK:VIOLA_BUG_8_TRANSFERS_LAB_FUTURE_GATES_CLOSED"
BRANCH=r"""    begin
      load "Data/kalos-r04-lumiose-qa.rb"
      KalosR04WindowsProof.run
    rescue Exception => e
      errors = []
      cursor = e
      4.times do
        break unless cursor
        errors << cursor.class.to_s + ":" + cursor.message.to_s[0, 600] + "\n" +
                  (cursor.backtrace || []).first(16).join("\n")
        cursor = cursor.cause
      end
      File.write("Data/kalos-r04-lumiose-error.txt", errors.join("\nCAUSE: "))
      exit! 1
    end
    exit
"""
FRAGMENTS=("trainers_kalos_opening.txt","trainer_types_kalos_opening.txt")


def need(ok,reason):
    if not ok:
        raise ValueError(reason)


def physical_maps(base):
    return {p.name:sha256(p.read_bytes()).digest() for p in (base/"Data").glob("Map*.rxdata")}


def mount(base,out,copy,maps,check):
    shutil.copytree(base,copy)
    for n in maps:
        target=copy/"Data"/n
        need(not target.exists() and not target.is_symlink(),"QA MapID already occupied")
        shutil.copyfile(out/n,target)
    shutil.copyfile(out/"MapInfos.rxdata",copy/"Data/MapInfos.rxdata")
    for n in FRAGMENTS:
        target=copy/"PBS"/n
        need(not target.exists() and not target.is_symlink(),"QA trainer fragment already installed")
        shutil.copyfile(out/"PBS"/n,target)
    namespace="Kalos R04 Lumiose QA Fixture"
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
    shutil.copyfile(check,copy/"Data/kalos-r04-lumiose-qa.rb")
    for file in (base.parent/"world-source-mesa").rglob("*.dll"):
        if file.parent.name.lower()=="x64" and not (copy/file.name).exists():
            shutil.copyfile(file,copy/file.name)
    need((copy/"opengl32.dll").is_file(),"Pinned runner driver missing")


def run(base,out):
    need(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and
         os.getenv("RUNNER_ENVIRONMENT")=="github-hosted","Hosted disposable Windows only")
    work=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    base,out=base.resolve(strict=True),out.resolve(strict=True)
    need(base==work/"BlueFontes" and out==work/"kalos-r04-lumiose-overlay","Untrusted QA scope")
    ids=list(json.loads((out/"manifest.qa.json").read_bytes())["ids"].values())
    need(len(ids)==len(set(ids))==14 and all(type(i) is int and 1<=i<=441 for i in ids),"Invalid QA map aliases")
    maps=tuple(f"Map{i:03d}.rxdata" for i in ids)
    existing=physical_maps(base)
    need(not set(maps)&existing.keys(),"QA alias would overwrite legacy map")
    source=Path(__file__).resolve().parent
    shutil.copyfile(source/"../kalos_r17_native/check_viola_battle.rb",out/"ViolaNativeShared.rb")
    proof,trace=out/"native-proof.txt",out/"stages.txt"
    for attempt in (1,2):
        need(not proof.exists(),"Unexpected stale QA proof")
        trace.unlink(missing_ok=True)
        copy=work/f"kalos-r04-lumiose-throwaway-{attempt}"
        mount(base,out,copy,maps,source/"check_r04.rb")
        profile=work/f"kalos-r04-lumiose-profile-{attempt}"
        profile.mkdir()
        env={**os.environ,"APPDATA":str(profile),"LOCALAPPDATA":str(profile),"KALOS_R04_OVERLAY":str(out)}
        error=copy/"Data/kalos-r04-lumiose-error.txt"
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
        print(f"R04 Game.exe attempt {attempt}, exit {app.returncode}",flush=True)
        print(body[-4500:],flush=True)
        if error.is_file():
            print(error.read_text(encoding="utf8",errors="replace")[:10000],flush=True)
            raise RuntimeError("Genuine R04 replay aborted")
        if app.returncode==0 and proof.is_file() and proof.read_text("ascii")==MARKER:
            need(physical_maps(base)==existing,"Original installed map data changed")
            held=physical_maps(copy)
            need(all(held[n]==h for n,h in existing.items() if n!="MapInfos.rxdata"),"Prior map changed in fixture")
            need(not (copy/"Data/blue-kalos-post-viola-ready.txt").exists(),"Unexpected release marker")
            print(MARKER,flush=True)
            return
    raise RuntimeError("No authentic R04/Lumiose receipt from either isolated attempt")


if __name__=="__main__":
    run(*map(Path,sys.argv[1:]))
