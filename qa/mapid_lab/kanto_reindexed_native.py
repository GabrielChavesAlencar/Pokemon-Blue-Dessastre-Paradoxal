"""Host the actual Kanto compiler and a native Lavender round trip in the MapID lab."""
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import zlib

from kanto_remap_audit import ROOT, need
from kanto_reindexed_build import MARKER as BUILDER
from scripts.official_rules.prepare_restore import Marshal,RubyString,dump

MARKER="MAPID_KANTO_KR04B_REINDEXED_178_NATIVE_LAVENDER_SEAM_AND_DOORS_OK"
FILES=("KantoNativeCheck.rb","KantoK03ENativeCheck.rb","KantoK05CityNativeCheck.rb")
HOOK='    Game.set_up_system'

def inject(raw):
    obj=Marshal(raw)
    rows=obj.read()
    main=[r for r in rows if r[1]==b"Main"]
    need(len(main)==1 and obj.i==len(raw),"unexpected Main script archive")
    script=zlib.decompress(main[0][2]).decode("utf8")
    need(script.count(HOOK)==1 and "KantoReindexedNative" not in script,"native proof injection point changed")
    harness='''    begin
      load "Data/KantoNativeCheck.rb"
      load "Data/KantoK03ENativeCheck.rb"
      load "Data/KantoK05CityNativeCheck.rb"
      load "Data/kanto_reindexed_native.rb"
      KantoReindexedNative.run
    rescue Exception => error
      File.write("Data/blue-mapid-kr04b-native-error.txt", error.full_message)
      exit! 1
    end
    exit
'''
    main[0][2]=RubyString(zlib.compress(script.replace(HOOK,harness+HOOK).encode("utf8")))
    return b"\x04\x08"+dump(rows)

def run(game, prior, mesa, receipt):
    runner=Path(os.environ["RUNNER_TEMP"]).resolve()
    game=game.resolve(strict=True)
    need(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("GITHUB_REF")==
         "refs/heads/feature/mapid-blocos-regionais" and game==(ROOT/".blue-work/kanto-mapid-reindexed-178").resolve()
         and receipt.resolve().parent==runner and not receipt.exists(),"wrong QA root")
    built=json.loads(prior.read_text(encoding="utf8"))
    need(built["marker"]==BUILDER and built["installed_in_sandbox"]==178,"wrong prior build")
    scripts=game/"Data/Scripts.rxdata"
    names={f:ROOT/"scripts/regions"/f for f in FILES}
    names["kanto_reindexed_native.rb"]=Path(__file__).with_suffix(".rb")
    proof=game/"Data/blue-mapid-kr04b-native.txt"
    error=game/"Data/blue-mapid-kr04b-native-error.txt"
    for p in [*(game/"Data"/f for f in names),proof,error]:
        need(not os.path.lexists(p),"proof files already present")
    for f,p in names.items():
        (game/"Data"/f).write_bytes(p.read_bytes())
    scripts.write_bytes(inject(scripts.read_bytes()))
    for f in ("opengl32.dll","libglapi.dll","libgallium_wgl.dll"):
        a=mesa/"x64"/f
        if a.is_file():
            shutil.copy2(a,game/f)
    need((game/"opengl32.dll").is_file(),"verified software renderer missing")
    profile=runner/"blue-mapid-kr04b-profile"; profile.mkdir()
    for p in ("appdata","local","home"):
        (profile/p).mkdir()
    nonce=secrets.token_hex(12)
    env={k:v for k,v in os.environ.items() if not any(c in k.upper() for c in ("TOKEN","SECRET"))}
    env.update(APPDATA=str(profile/"appdata"),LOCALAPPDATA=str(profile/"local"),USERPROFILE=str(profile/"home"),
       BLUE_MAPID_KR04_NONCE=nonce,GALLIUM_DRIVER="llvmpipe",ALSOFT_DRIVERS="null")
    rounds=[]
    for i in (1,2):
        with (profile/f"process-{i}.log").open("xb") as log:
            proc=subprocess.Popen([str(game/"Game.exe")],cwd=game,stdin=subprocess.DEVNULL,stdout=log,
                                  stderr=subprocess.STDOUT,env=env)
            try:
                status=proc.wait(timeout=140)
            except subprocess.TimeoutExpired:
                proc.kill();proc.wait();status="timeout"
        tail=(profile/f"process-{i}.log").read_text(encoding="utf8",errors="replace")[-7000:]
        rounds.append({"i":i,"status":status})
        if error.exists():
            raise RuntimeError(error.read_text(encoding="utf8",errors="replace")[-9000:])
        if proof.exists():
            need(status==0 and proof.read_text(encoding="ascii")==f"{nonce},{MARKER},348,352,353,352",
                 "wrong receipt for remapped native scope")
            break
        if i==2:
            raise RuntimeError(f"no native proof after compile and retry: {status}\n"+tail)
        need(status==0,"compiled process did not finish cleanly: "+tail)
    need((game/"Data/PluginScripts.rxdata").is_file() and not (game/"Data/blue-compile-request.txt").exists(),
         "native compiler did not finish the new build")
    receipt.write_text(json.dumps({"marker":MARKER,"runtime_maps":[348,352,353,352],"rounds":rounds,
                    "scope":"compiled 178 candidate with verified native R10–Lavender and Center round trip; not full playthrough/K06"},indent=2)+"\n",encoding="utf8")
    print(MARKER)

if __name__=="__main__":
    run(*(Path(x) for x in sys.argv[1:]))
