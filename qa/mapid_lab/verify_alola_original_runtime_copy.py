"""Run the proven Alola corridor only in a copy of the genuine hosted install."""
import json
import os
from hashlib import sha256
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import time
import zlib

from verify_alola_original_installer import BRANCH, OVERLAY, REPO, ROOT, identify_git
from verify_mapid_phase3 import verify_current
from scripts.mapid_windows import deployment as d
from scripts.official_rules.prepare_restore import Marshal,RubyString,dump
from server.ruby_marshal import loads

IDS=(6012,6036,6037)
PROBE="alola_route03_chain_windows.rb"
FENCE="alola_seam_iki_diagnose.rb"
MARKER="MAPID_ALOLA_NATIVE_ON_ORIGINAL_WINDOWS_994_QA_OK"
MESA_HASH="da0f71d9181b672c1918f3c342f11118c687f6059a46b16502845160733cc388"
COMPILED_MARK="# MAPID_PHYSICAL_RELEASE_PROVIDERS_BOUND"


def sha(p):
    with p.open("rb") as f:
        return d_hash(f)


def d_hash(f):
    digest=sha256()
    for chunk in iter(lambda:f.read(1024*1024),b""):
        digest.update(chunk)
    return digest.hexdigest()


def wrap_main(raw):
    stream=Marshal(raw)
    rows=stream.read()
    mains=[r for r in rows if r[1]==b"Main"]
    d.need(stream.i==len(raw) and len(mains)==1,"unrecognized installed script archive")
    row=mains[0]
    before=zlib.decompress(row[2]).decode("utf-8")
    d.need(before.count(COMPILED_MARK)==1 and "AlolaRoute03MeadowNative" not in before,
           "missing authentic prologue or duplicate test")
    hook="""# MAPID_PHYSICAL_RELEASE_PROVIDERS_BOUND
    begin
      load "Data/alola_route03_chain_windows.rb"
      AlolaRoute03MeadowNative.run
    rescue Exception => e
      File.binwrite("Data/alola-original-runtime-error.txt", e.full_message)
      exit! 1
    end
    exit
"""
    row[2]=RubyString(zlib.compress(before.replace(COMPILED_MARK,hook).encode("utf-8")))
    return b"\x04\x08"+dump(rows)


def add_in_copy(clone,pkg,files_out):
    code="""
from pathlib import Path
import sys
from alola_compiled_overlay_admission import inspect
from alola_route03_native_admission import itinerary
game,out=map(Path,sys.argv[1:])
files,receipt=inspect(game)
if sorted(files)!=["Data/Map6012.rxdata","Data/Map6036.rxdata","Data/Map6037.rxdata","Data/MapInfos.rxdata"]:
    raise ValueError("unexpected overlay paths")
for name,blob in files.items():
    with (out/Path(name).name).open("xb") as f:
        f.write(blob)
import json
steps=json.loads(itinerary())
(out/"itinerary.txt").write_bytes("".join(f"{k}={d}\\n" for k,d in sorted(steps.items())).encode("ascii"))
"""
    env={k:v for k,v in os.environ.items() if not any(x in k.upper() for x in ("TOKEN","SECRET"))}
    env["PYTHONPATH"]=os.pathsep.join(str(pkg/v) for v in (".","qa/mapid_lab","scripts/regions"))
    subprocess.run([sys.executable,"-B","-c",code,str(clone),str(files_out)],cwd=pkg,env=env,check=True,timeout=240)
    data=clone/"Data"
    d.need(set(x.name for x in files_out.iterdir())=={"Map6012.rxdata","Map6036.rxdata","Map6037.rxdata","MapInfos.rxdata","itinerary.txt"},
           "unexpected files in staging")
    names=[f"Map{mid}.rxdata" for mid in IDS]
    d.need(not any(os.path.lexists(data/n) for n in [*names,PROBE,FENCE,"blue-alola-route03-itinerary.txt","Map6038.rxdata"]),
           "overlay target already exists")
    for n in names:
        with (data/n).open("xb") as dst: dst.write((files_out/n).read_bytes())
    (data/"MapInfos.rxdata").write_bytes((files_out/"MapInfos.rxdata").read_bytes())
    with (data/"blue-alola-route03-itinerary.txt").open("xb") as out:
        out.write((files_out/"itinerary.txt").read_bytes())


def main():
    d.need(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("GITHUB_REPOSITORY")==REPO
           and os.getenv("RUNNER_ENVIRONMENT")=="github-hosted" and os.getenv("GITHUB_EVENT_NAME")=="push"
           and os.getenv("GITHUB_REF")==BRANCH and os.getenv("BLUE_MAPID_ALOLA_HOSTED_ADMISSION")=="1",
           "dedicated hosted Windows only")
    temp=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    rev=os.environ["GITHUB_SHA"]
    d.need(identify_git(ROOT)==rev and identify_git(ROOT/"overlay-audit")==OVERLAY,
           "expected authenticated checkout")
    report=temp/"alola-original-installer-report.json"
    admission=json.loads(report.read_bytes())
    d.need(admission["approved_test_revision"]==rev and admission["base_installed_in_hosted_qa"] and
           admission["input_maps"]==991 and admission["proposal_maps"]==994 and not admission["alola_installed"],
           "missing read-only authentic install receipt")
    dep=d.all_parents(Path(os.environ["LOCALAPPDATA"])/"BlueMapIDLabDeployment")
    current=verify_current(dep,rev)
    state=(dep/"state.json").read_bytes()
    installed=(dep/"versions"/rev/"runtime").resolve(strict=True)
    scratch=temp/"alola-native-actual"
    scratch.mkdir()
    clone=scratch/"game"
    # Copy only in the disposable hosted runner. No symlink, hardlink or junction
    # aliases back to the release tree; never mutate the installed version.
    shutil.copytree(installed,clone)
    files=scratch/"overlay"
    files.mkdir()
    add_in_copy(clone,ROOT/"overlay-audit",files)
    helpers=ROOT/"qa/mapid_lab/alola_original_runtime_helpers"
    data=clone/"Data"
    for part in (PROBE,FENCE):
        with (data/part).open("xb") as out:
            out.write((helpers/part).read_bytes())
    arc=data/"Scripts.rxdata"
    arc.write_bytes(wrap_main(arc.read_bytes()))
    renderer=temp/"blue-mapid-verified-mesa.7z"
    d.need(renderer.is_file() and sha(renderer)==MESA_HASH,"hosted renderer pin changed")
    mesa=scratch/"mesa"
    # The installed 7-Zip did not match slash-separated member filters.
    # Extract the digest-pinned archive into QA scratch; copy only these three DLLs.
    subprocess.run([str(Path(os.environ["ProgramFiles"])/"7-Zip/7z.exe"),"x",str(renderer),
                    f"-o{mesa}","-y","-bd"],check=True,timeout=120)
    # Match the known-good hosted installer and earlier native corridor:
    # OpenGL is required; these two companion DLLs vary by Mesa build.
    copied=[]
    for n in ("opengl32.dll","libglapi.dll","libgallium_wgl.dll"):
        source=mesa/"x64"/n
        target=clone/n
        d.need(not os.path.lexists(target),"unreviewed renderer in runtime copy")
        if not os.path.lexists(source):
            continue
        resolved=source.resolve(strict=True)
        d.need(resolved.is_relative_to(mesa.resolve(strict=True)) and resolved.is_file(),
               f"renderer member escapes QA scratch or is not a file: {n}")
        shutil.copy2(resolved,target)
        copied.append(n)
    d.need("opengl32.dll" in copied,"verified CI renderer missing")
    print("MAPID_ALOLA_QA_RENDERER_MEMBERS",",".join(copied),flush=True)
    profile=scratch/"profile"
    profile.mkdir()
    for sub in ("appdata","local","home","saves"): (profile/sub).mkdir()
    nonce=secrets.token_hex(12)
    env={k:v for k,v in os.environ.items() if not any(x in k.upper() for x in ("TOKEN","SECRET"))}
    env.update(APPDATA=str(profile/"appdata"),LOCALAPPDATA=str(profile/"local"),USERPROFILE=str(profile/"home"),
      ALSOFT_DRIVERS="null",GALLIUM_DRIVER="llvmpipe",BLUE_ALOLA_ROUTE03_NONCE=nonce,
      BLUE_ALOLA_ROUTE03_PHASE="route",BLUE_ALOLA_ROUTE03_PROFILE=str(profile))
    with (scratch/"native.log").open("xb") as out:
        result=subprocess.run([str(clone/"Game.exe")],cwd=clone,env=env,stdout=out,stderr=subprocess.STDOUT,
                              stdin=subprocess.DEVNULL,timeout=220)
    err=data/"alola-original-runtime-error.txt"
    marker=data/"blue-alola-route03-pass.txt"
    if err.is_file(): raise RuntimeError(err.read_text(encoding="utf-8")[-6500:])
    d.need(result.returncode==0 and marker.read_bytes()==f"{nonce},MAPID_ALOLA_ROUTE03_CHAIN_ACTION_NATIVE_OK,4,4,1,3,0".encode("ascii"),
           "no genuine action and return receipt")
    d.need(not any((profile/"saves").iterdir()) and (dep/"state.json").read_bytes()==state and verify_current(dep,rev)==current
           and len(loads((data/"MapInfos.rxdata").read_bytes()))==994,
           "native scratch not isolated or release pointer changed")
    proof={"marker":MARKER,"disposable_copy":True,"maps":994,"existing_maps":991,
           "native_action_crossings":4,"blocked_stops":4,"future_caps_closed":3,
           "save_writes":0,"original_install_unchanged":True,"normal_audio_verified":False,"published":False}
    with (temp/"alola-original-runtime-native.json").open("x",encoding="utf-8") as out:
        json.dump(proof,out,sort_keys=True)
    print(MARKER,json.dumps(proof,sort_keys=True),flush=True)


if __name__=="__main__":
    main()
