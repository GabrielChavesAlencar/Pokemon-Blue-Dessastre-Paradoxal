"""Generate one true native File A in a separate hosted fixture runtime."""
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess

from crash_recovery import file_bytes, is_dir, no_link
from native_modular_title import blob_sha
from verify_windows_launcher import OWNER, OWNER_BYTES
from windows_boot import DONOR, SCRIPT_SHA, need, patch
from windows_owned_job import OwnedWindowsJob
from windows_load_menu import PLUGIN, PLUGIN_SHA


SLOT = "File A.rxdata"
MAP = "Data/Map032.rxdata"
MAP_SHA = "1ca3054c074ca5e7be410734fdac2797dc9782b95a977907a179eef678e77270"
MARKER = "MAPID_W07B2C_WINDOWS_NATIVE_COLD_CONTINUE_OK"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def check_slot(save, expected=None):
    need(is_dir(save) and file_bytes(save/OWNER)==OWNER_BYTES,"not an exact owned save namespace")
    files={p.name for p in save.iterdir() if ".rxdata" in p.name.lower()}
    need(files==({SLOT} if expected else set()),"unexpected native Lab save slots or backup")
    if expected:
        need(sha(file_bytes(save/SLOT))==expected,"synthetic native slot changed")


def make_fixture(runtime, scratch, env, stage, nonce, *, overlay=None, w09_source=False):
    need(is_dir(scratch) and scratch.parent==Path(os.environ["RUNNER_TEMP"]).resolve(strict=True) and
         scratch.name.startswith("w07b2a-title-"),"outside runner synthetic scratch")
    donor=scratch/"fixture-runtime"
    profile=scratch/"fixture-profile"
    # Only the Git worktree source switches. All renderer/config/map data used
    # below still comes from the original runtime argument (the true install).
    repository=runtime
    git_options={}
    if w09_source:
        from windows_install_fixture_source import checkout_for_w09, clean_git_env
        need(overlay is not None,"W09 fixture repository needs native high overlay")
        repository=checkout_for_w09(runtime,DONOR)
        git_options["env"]=clean_git_env()
    subprocess.run(["git","-C",str(repository),"-c","core.longpaths=true","worktree","add",
                    "--detach",str(donor),DONOR],check=True,timeout=240,
                   stdout=subprocess.DEVNULL,stderr=subprocess.STDOUT,**git_options)
    profile.mkdir()
    for name in ("saves","appdata","localappdata"):
        (profile/name).mkdir()
    (profile/".blue-mapid-fixture-lease").write_bytes(nonce.encode("ascii"))
    engine=donor/"Game.exe"
    stock=donor/"Data/Scripts.rxdata"
    plugin=file_bytes(donor/PLUGIN)
    need(sha(file_bytes(engine))==stage["runtime"] and sha(file_bytes(stock))==SCRIPT_SHA and
         PLUGIN_SHA in {blob_sha(plugin),blob_sha(plugin.replace(b"\r\n",b"\n"))} and
         sha(file_bytes(donor/MAP))==sha(file_bytes(runtime/MAP))==MAP_SHA,"unaligned native generator donor")
    target=1000 if overlay else 32
    if overlay:
        overlay.mount(donor,disk=False)
    for dll, expected in stage["renderer"].items():
        need(dll in ("opengl32.dll","libglapi.dll","libgallium_wgl.dll"),"unknown renderer file")
        data=file_bytes(runtime/dll)
        need(sha(data)==expected,"renderer changed")
        (donor/dll).write_bytes(data)
    config=file_bytes(runtime/"mkxp.json").decode("utf-8")
    change,n=re.subn(r'(?m)^(\s*"dataPathApp": )"QA-Native-Title",',r'\1"QA-Native-Save-Generator",',config)
    need(n==1,"unrecognized generator application namespace")
    (donor/"mkxp.json").write_text(change,encoding="utf-8",newline="\n")
    stock.write_bytes(patch(file_bytes(stock),file_bytes(Path(__file__).with_name("native_continue_fixture.rb"))))
    generated_env={**env,"BLUE_MAPID_FIXTURE_ROOT":str(profile),"BLUE_MAPID_FIXTURE_NONCE":nonce,
                   "BLUE_MAPID_FIXTURE_MAP":str(target),
                   "APPDATA":str(profile/"appdata"),"LOCALAPPDATA":str(profile/"localappdata"),
                   "USERPROFILE":str(profile)}
    with (profile/"generator.log").open("xb") as log, OwnedWindowsJob() as job:
        pid=job.start(engine,donor,generated_env,log,())
        status=job.poll(110_000)
        if status is None:
            job.stop()
        need(status==0 and not job.pids(),"native file fixture generation did not exit cleanly")
    receipt=file_bytes(profile/"generated.txt").decode("ascii").split(",")
    need(receipt==[nonce,"File A",str(target),"12","16","Lab"+nonce[:4],"HAWLUCHA","21",
                   "serialized-A" if overlay else "original"],
         "generator receipt not from leased same-revision native run")
    folder=profile/"saves"
    native=folder/SLOT
    need(set(p.name for p in folder.iterdir())=={SLOT} and native.is_file() and no_link(native) and
         256<=native.stat().st_size<=4_000_000,"unexpected generated file")
    data=file_bytes(native)
    need(data[:2]==b"\x04\x08","invalid native save signature")
    if overlay:
        overlay.verify(donor,disk=False)
    return data,{"generation_pid":pid,"slot_sha256":sha(data),"slot":SLOT,
                 "map":target,"xy":[12,16],"party":[["HAWLUCHA",21]],"generated_with":"native Game.save safe=true",
                 "serialized_map_variant":receipt[-1],
                 **({"repository_origin":"pinned_preinstall_checkout"} if w09_source else {})}


def stage_fixture(roaming,save,data):
    # The directory must still be absent after separate fixture generation.
    # This is the only intentional write into the new launcher save root.
    need(save.parent.parent==roaming and is_dir(roaming) and
         not os.path.lexists(save.parent),"preexisting normal QA namespace")
    save.parent.mkdir()
    save.mkdir()
    need(is_dir(save.parent) and is_dir(save),"unsafe newly claimed save root")
    with (save/OWNER).open("xb") as marker:
        marker.write(OWNER_BYTES)
    with (save/SLOT).open("xb") as slot:
        slot.write(data)
    check_slot(save,sha(data))
