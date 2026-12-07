"""After the native compiler succeeds, walk and cold-load a disposable save."""
import json
import os
import secrets
import shutil
import subprocess
import zlib

from scripts.mapid_windows.runtime_prepare import Marshal, RubyString, dump
from scripts.mapid_windows.deployment import need, plain


def runtime_archive(raw, nonce):
    stream=Marshal(raw)
    rows=stream.read()
    mains=[r for r in rows if r[1]==b"Main"]
    need(len(mains)==1 and stream.i==len(raw),"no exact Main for disposable walk")
    row=mains[0]
    original=zlib.decompress(row[2]).decode("utf-8")
    # The fixture never executes the stock main branch or accesses personal saves.
    replacement='''if ENV["BLUE_UNOVA_WALK_NONCE"] == "'''+nonce+'''"
  load "Data/blue-unova-walk-trial.rb"
  exit
end
'''
    row[2]=RubyString(zlib.compress((replacement+original).encode("utf-8")))
    return b"\x04\x08"+dump(rows)


def prove_walk(game,tmp,mesa,edges):
    need({(e[0],e[3]) for e in edges}=={(4002,4078),(4078,4002)} and len(edges)==2,
         "unexpected real door projection")
    nonce=secrets.token_hex(16)
    profile=tmp/"unova-992-walk-disposable"
    profile.mkdir()
    for name in ("saves","roaming","local","home"):
        (profile/name).mkdir()
    config=[dict(source=a,event=i,threshold=xy,destination=b,arrival=dest) for a,i,xy,b,dest,_ in edges]
    root=__import__("pathlib").Path(__file__).resolve().parent
    base=(root/"unova_lab_native_doors.rb").read_bytes().replace(b"\r\n",b"\n")
    marker=b"\nbegin\n  $DEBUG=false\n"
    need(base.count(marker)==1, "native helper entry changed")
    source=base.split(marker,1)[0]+b"\n"+(root/"unova_windows_walk_trial.rb").read_bytes()
    for path,raw in ((game/"Data/blue-unova-walk-trial.rb",source),(profile/"doors.json",json.dumps(config).encode())):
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
        for mode in ("walk","cold"):
            env["BLUE_UNOVA_WALK_MODE"]=mode
            path=profile/(mode+".log")
            with path.open("xb") as out:
                proc=subprocess.run([str(game/"Game.exe")],cwd=game,env=env,stdin=subprocess.DEVNULL,
                                    stdout=out,stderr=subprocess.STDOUT,timeout=140)
            need(proc.returncode==0,path.read_text(encoding="utf-8",errors="replace")[-7500:])
            receipt=(profile/(mode+".txt")).read_text(encoding="ascii").splitlines()
            need(receipt and receipt[0]==nonce and receipt[1]==mode,"missing native walk or cold-reload receipt")
            files=list((profile/"saves").iterdir())
            need(len(files)==1 and files[0].name=="File A.rxdata", "unexpected trial save")
            if mode=="walk":
                expected=files[0].read_bytes()
            else:
                need(files[0].read_bytes()==expected,"cold load rewrote or modified the trial save")
        print("UNOVA_WINDOWS_NATIVE_BIANCA_ROUNDTRIP_COLD_LOAD_OK maps=992 doors=2 saves=1 agent=0",flush=True)
    finally:
        script.write_bytes(before)
        for dest in installed:
            dest.unlink()
