"""After the native compiler succeeds, walk and cold-load a disposable save."""
import json
import os
import secrets
import shutil
import subprocess
import zlib

from scripts.mapid_windows.runtime_prepare import Marshal, RubyString, dump
from scripts.mapid_windows.deployment import need, plain
from scripts.regions.stage import serialize


def runtime_archive(raw, nonce):
    stream=Marshal(raw)
    rows=stream.read()
    mains=[r for r in rows if r[1]==b"Main"]
    need(len(mains)==1 and stream.i==len(raw),"no exact Main for disposable walk")
    row=mains[0]
    original=zlib.decompress(row[2]).decode("utf-8")
    # Exercise normal plugin/compiler startup and the release provider binding before the fixture.
    setup="    # MAPID_PHYSICAL_RELEASE_PROVIDERS_BOUND\n"
    compiler="    Compiler.main"
    need(original.count(setup)==1 and original.count(compiler)==1 and original.index(compiler)<original.index(setup),
         "the stock native startup anchors changed")
    replacement='''if ENV["BLUE_UNOVA_WALK_NONCE"] == "'''+nonce+'''"
  File.binwrite(File.join(ENV.fetch("BLUE_UNOVA_WALK_PROFILE"), "stage.txt"), "main")
  begin
    load "Data/blue-unova-walk-trial.rb"
  rescue Exception => e
    File.binwrite(File.join(ENV.fetch("BLUE_UNOVA_WALK_PROFILE"), "error.txt"), e.full_message)
    warn e.full_message
    STDERR.flush
    exit! 1
  end
  exit! 0
end
'''
    condition='ENV["BLUE_UNOVA_WALK_NONCE"] == "'+nonce+'"'
    original=original.replace(compiler,'    $DEBUG = false if '+condition+'\n'+compiler,1)
    original=original.replace(setup,setup+replacement,1)
    row[2]=RubyString(zlib.compress(original.encode("utf-8")))
    return b"\x04\x08"+dump(rows)


def prove_walk(game,tmp,mesa,edges):
    need({(e[0],e[3]) for e in edges}=={(4002,4078),(4078,4002)} and len(edges)==2,
         "unexpected real door projection")
    nonce=secrets.token_hex(16)
    profile=tmp/"unova-992-walk-disposable"
    profile.mkdir()
    for name in ("saves","roaming","local","home"):
        (profile/name).mkdir()
    config=[{b"source":a,b"event":i,b"threshold":list(xy),b"destination":b,b"arrival":list(dest)}
            for a,i,xy,b,dest,_ in edges]
    root=__import__("pathlib").Path(__file__).resolve().parent
    base=(root/"unova_lab_native_doors.rb").read_bytes().replace(b"\r\n",b"\n")
    marker=b"\nbegin\n  $DEBUG=false\n"
    need(base.count(marker)==1, "native helper entry changed")
    source=base.split(marker,1)[0]+b"\n"+(root/"unova_windows_agent_trial.rb").read_bytes()+b"\n"+(root/"unova_windows_starts_trial.rb").read_bytes()+b"\n"+(root/"unova_windows_gift_trial.rb").read_bytes()+b"\n"+(root/"unova_windows_walk_trial.rb").read_bytes()
    for path,raw in ((game/"Data/blue-unova-walk-trial.rb",source),(profile/"doors.dat",serialize(config))):
        with path.open("xb") as f:
            f.write(raw)
    script=plain(game/"Data/Scripts.rxdata")
    before=script.read_bytes()
    env={k:v for k,v in os.environ.items() if not any(x in k.upper() for x in ("TOKEN","SECRET"))}
    env.update(APPDATA=str(profile/"roaming"),LOCALAPPDATA=str(profile/"local"),USERPROFILE=str(profile/"home"),
               BLUE_UNOVA_WALK_PROFILE=str(profile),BLUE_UNOVA_WALK_NONCE=nonce,
               GALLIUM_DRIVER="llvmpipe",ALSOFT_DRIVERS="null")
    installed=[]
    try:
        for name in ("opengl32.dll","libglapi.dll","libgallium_wgl.dll"):
            dest=plain(game/name)
            need(not dest.exists(),"diagnostic renderer would overwrite a file")
            source=plain(mesa/"x64"/name)
            if source.is_file():
                shutil.copyfile(source,dest)
                installed.append(dest)
        need(any(x.name=="opengl32.dll" for x in installed),"verified Windows QA renderer absent")
        script.write_bytes(runtime_archive(before,nonce))
        for mode in ("start_decades","start_kanto","start_johto","start_hoenn","start_sinnoh","start_unova",
                     "agent","walk","cold","continue"):
            env["BLUE_UNOVA_WALK_MODE"]=mode
            path=profile/(mode+".log")
            try:
                with path.open("xb") as out:
                    proc=subprocess.Popen([str(game/"Game.exe")],cwd=game,env=env,stdin=subprocess.DEVNULL,
                                          stdout=out,stderr=subprocess.STDOUT)
                    try:
                        result=proc.wait(timeout=85)
                    except subprocess.TimeoutExpired:
                        try:
                            from windows_owned_job import windows_for
                            print("UNOVA_WINDOWS_WALK_WINDOWS",json.dumps(windows_for({proc.pid})),flush=True)
                        finally:
                            proc.kill()
                            proc.wait()
                        raise
            except subprocess.TimeoutExpired:
                last=profile/"stage.txt"
                phase=last.read_text(encoding="ascii") if last.is_file() else "before main"
                raise RuntimeError("Unova "+mode+" timed out at "+phase+"\n"+
                                   path.read_text(encoding="utf-8",errors="replace")[-7500:]) from None
            if result!=0:
                phase_path=profile/"stage.txt"
                error_path=profile/"error.txt"
                phase=phase_path.read_text(encoding="ascii") if phase_path.is_file() else "before main"
                detail=error_path.read_text(encoding="utf-8",errors="replace") if error_path.is_file() else ""
                raise RuntimeError(f"Unova {mode} status {result} at {phase}\n"+detail[:7500]+"\n"+
                                   path.read_text(encoding="utf-8",errors="replace")[-7500:])
            receipt=(profile/(mode+".txt")).read_text(encoding="ascii").splitlines()
            need(receipt and receipt[0]==nonce and receipt[1]==mode,"missing native walk or cold-reload receipt")
            files=list((profile/"saves").iterdir())
            if mode=="agent" or mode.startswith("start_"):
                need(not files,"regional start or agent travel unexpectedly wrote a save")
                continue
            need(len(files)==1 and files[0].name=="File A.rxdata", "unexpected trial save")
            if mode=="walk":
                expected=files[0].read_bytes()
            else:
                need(files[0].read_bytes()==expected,"cold boot or Continue rewrote the trial save")
        print("UNOVA_WINDOWS_SIX_DIRECT_STARTS_OK maps=992 starts=6 writes=0 profile_input=fixture",flush=True)
        print("UNOVA_WINDOWS_NATIVE_BIANCA_ROUNDTRIP_COLD_LOAD_OK maps=992 doors=2 saves=1 agent=0",flush=True)
        print("UNOVA_WINDOWS_NATIVE_CONTINUE_MENU_OK slot=File_A replay=0 agent=0",flush=True)
        print("UNOVA_WINDOWS_NATIVE_AGENT_ROUNDTRIP_OK cherryhill=9077 nuvema=4002 party=1 writes=0",flush=True)
    finally:
        script.write_bytes(before)
        for dest in installed:
            dest.unlink()
