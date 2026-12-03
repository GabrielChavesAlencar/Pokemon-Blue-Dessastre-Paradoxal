"""Prove the actual Windows Continue choice in a disposable fully reindexed Kanto."""
import ctypes
from ctypes import wintypes
import hashlib
import json
import os
from pathlib import Path
import secrets
import sys
import time
import zlib

from kanto_remap_audit import ROOT,need
from kanto_reindexed_k06_native import MARKER as NATIVE
from scripts.official_rules.prepare_restore import Marshal,RubyString,dump
from windows_owned_job import OwnedWindowsJob,windows_for
from windows_load_menu import KeyboardRecord,InputRecord,InputPacket

MARKER="MAPID_KANTO_KR05A_CONTINUE_BUTTON_DINER_598_DISK_OK"

def inject(raw, *, migration=False):
    reader=Marshal(raw);rows=reader.read()
    main=[r for r in rows if r[1]==b"Main"]
    need(len(main)==1 and reader.i==len(raw),"bad native Main")
    text=zlib.decompress(main[0][2]).decode("utf8")
    anchor="    Game.set_up_system"
    need(text.count(anchor)==1 and "KantoReindexed" not in text,"expected original native bootstrap")
    added=anchor+'''
    begin
      load "Data/kanto_reindexed_continue.rb"
      KantoReindexedContinue.run
    rescue Exception => error
      File.binwrite(File.join(ENV.fetch("BLUE_MAPID_KR05A_ROOT"),"error.txt"),error.full_message)
      exit! 1
    end
    exit
'''
    if migration:
        added=added.replace("kanto_reindexed_continue.rb","integrated_save_migration.rb").replace(
            "KantoReindexedContinue.run","BlueMapIDIntegratedMigration.run")
    main[0][2]=RubyString(zlib.compress(text.replace(anchor,added).encode()))
    return b"\x04\x08"+dump(rows)

def physical_space(job,pid,game,save):
    physical_key(job,pid,game,save,vk=0x20,scancode=0x39)


def physical_key(job,pid,game,save, *, vk, scancode, extended=False, duration=.20, accepted=None):
    for root in (game,save.parent):
        need(not any(root.glob("keybindings.mkxp*")),"custom bindings present")
    win=ctypes.WinDLL("User32",use_last_error=True)
    win.GetForegroundWindow.restype=wintypes.HWND
    win.GetWindowThreadProcessId.argtypes=(wintypes.HWND,ctypes.POINTER(wintypes.DWORD))
    win.GetAsyncKeyState.argtypes=(ctypes.c_int,);win.GetAsyncKeyState.restype=wintypes.SHORT
    win.SendInput.argtypes=(wintypes.UINT,ctypes.POINTER(InputPacket),ctypes.c_int)
    win.SendInput.restype=wintypes.UINT
    need(ctypes.sizeof(InputPacket)==40,"unexpected INPUT packet")
    hwnd=win.GetForegroundWindow()
    def focus_check():
        current=win.GetForegroundWindow()
        owner=wintypes.DWORD()
        same_window=bool(current) and current==hwnd
        in_job=pid in job.pids()
        owned_window=bool(current and win.GetWindowThreadProcessId(current,ctypes.byref(owner))
                          and owner.value==pid)
        windows=windows_for({pid})
        dialog=any(x["type"]=="dialog" for x in windows)
        return same_window and in_job and owned_window and not dialog, {
            "same_hwnd": same_window, "pid_in_job": in_job, "foreground_is_game_pid": owned_window,
            "owned_dialog": dialog, "owned_windows": windows,
        }

    allowed, focus=focus_check()
    held=any(win.GetAsyncKeyState(k)&0x8000 for k in (vk,0x10,0x11,0x12,0x5B,0x5C))
    need(allowed and not held, f"native key refused before keydown: held={held}; focus={focus}")
    def press(flags):
        packet=InputPacket(1,InputRecord(keyboard=KeyboardRecord(0,scancode,8|flags|int(extended),0,0)))
        return win.SendInput(1,ctypes.byref(packet),ctypes.sizeof(packet))==1
    need(press(0),"native key down rejected")
    seen=False;owned=True;accepted_early=False
    try:
        until=time.monotonic()+duration
        while time.monotonic()<until:
            owned, focus=focus_check()
            if not owned:
                break
            seen |= bool(win.GetAsyncKeyState(vk)&0x8000)
            if seen and accepted is not None and accepted():
                accepted_early=True
                owned, focus=focus_check()
                break
            time.sleep(.015)
    finally:
        released=press(2)
        release_error=ctypes.get_last_error() if not released else 0
    need(seen and owned and released,
         f"physical key not witnessed: seen={seen}; owned={owned}; released={released}; "
         f"release_error={release_error}; screen_observed={accepted_early}; focus={focus}")

def prove_continue(game,tmp):
    hook=game/"Data/kanto_reindexed_continue.rb";need(not hook.exists(),"stale observer")
    hook.write_bytes(Path(__file__).with_suffix(".rb").read_bytes())
    profile=tmp/"blue-mapid-kr05a-profile";profile.mkdir()
    for n in ("saves","home","roaming","local"):
        (profile/n).mkdir()
    slot=profile/"saves/File A.rxdata"
    nonce=secrets.token_hex(12)
    env={k:v for k,v in os.environ.items() if not any(x in k.upper() for x in ("TOKEN","SECRET","PASSWORD"))}
    env.update(BLUE_MAPID_KR04D_NONCE=nonce,BLUE_MAPID_KR05A_ROOT=str(profile),APPDATA=str(profile/"roaming"),
       LOCALAPPDATA=str(profile/"local"),USERPROFILE=str(profile/"home"),GALLIUM_DRIVER="llvmpipe",ALSOFT_DRIVERS="null")
    engine=game/"Game.exe"
    def die(why):
        p=profile/"error.txt"
        raise RuntimeError(why+("\n"+p.read_text(encoding="utf8",errors="replace")[-8000:] if p.is_file() else ""))
    with (profile/"seed.log").open("xb") as log,OwnedWindowsJob() as owned:
        seed_pid=owned.start(engine,game,{**env,"BLUE_MAPID_KR05A_PHASE":"seed"},log,())
        deadline=time.monotonic()+60
        while owned.poll(200) is None and time.monotonic()<deadline:
            pass
        if owned.poll(0)!=0:
            die("native anonymous seed failed")
    need((profile/"seeded.txt").read_text(encoding="ascii")==f"{nonce},File A,598,6,9" and slot.is_file(),
         "seed evidence missing")
    first=hashlib.sha256(slot.read_bytes()).hexdigest()
    with (profile/"continue.log").open("xb") as log,OwnedWindowsJob() as owned:
        pid=owned.start(engine,game,{**env,"BLUE_MAPID_KR05A_PHASE":"continue"},log,())
        need(pid!=seed_pid,"native cold process not distinct")
        stage=profile/"ready.txt"
        until=time.monotonic()+60
        while not stage.exists() and owned.poll(125) is None and time.monotonic()<until:
            pass
        if not stage.is_file() or stage.read_text(encoding="ascii")!=f"{nonce},native-load-menu,File A,0":
            die("did not reach original load menu")
        need(hashlib.sha256(slot.read_bytes()).hexdigest()==first and owned.poll(0) is None,
             "slot changed before selection")
        physical_space(owned,pid,game,slot)
        until=time.monotonic()+60
        while owned.poll(125) is None and time.monotonic()<until:
            pass
        if owned.poll(0)!=0 or not (profile/"success.txt").is_file():
            die("native Continue finished without checking remapped Diner")
    need((profile/"success.txt").read_text(encoding="ascii")==f"{nonce},{MARKER},598,6,9" and
         hashlib.sha256(slot.read_bytes()).hexdigest()==first,"cold Continue/save bytes differ")

def run(game,base,previous,receipt):
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve()
    game=game.resolve(strict=True);base=base.resolve(strict=True)
    branch = os.getenv("GITHUB_REF")
    integrated = branch == "refs/heads/feature/mapid-windows-integrado"
    need(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and
         (integrated or branch == "refs/heads/feature/mapid-blocos-regionais") and game==(ROOT/".blue-work/kanto-mapid-reindexed-182").resolve()
         and base==(ROOT/"game").resolve() and receipt.resolve().parent==tmp and not receipt.exists(),
         "native Continue is hosted Lab only")
    proof=json.loads(previous.read_text(encoding="utf8"))
    if integrated:
        need(previous.resolve().parent==tmp and proof["marker"]=="MAPID_INTEGRATED_IB03_ALL_990_NATIVE_LOADS_OK" and
             proof["maps_indexed"]==proof["native_map_loads"]==990 and
             proof["kalos_opening"]=={"legs":20,"maps":11,"returned_to":5000} and
             proof["unova_opening"]["legs"]==12 and len(proof["hoenn_dive"])>0,
             "need exact same-job integrated native receipt")
        from verify_fixture import loads
        data=game/"Data"
        infos=loads((data/"MapInfos.rxdata").read_bytes())
        need(len(infos)==990 and {276,347,349,598,1000,2002,3000,4000,5000}<=infos.keys(),
             "the integrated 990-map index is no longer mounted")
    else:
        need(proof["marker"]==NATIVE and proof["new_maps"]==[598,599,74,75],"need exact prior Celadon receipt")
    need(not (game/"Data/blue-compile-request.txt").exists() and (game/"Data/PluginScripts.rxdata").is_file(),
         "prior native pilot is not compiled")
    src=base/"Data/Scripts.rxdata";scripts=game/"Data/Scripts.rxdata"
    scripts.write_bytes(inject(src.read_bytes()))
    prove_continue(game,tmp)
    outcome="MAPID_INTEGRATED_CONTINUE_BASELINE_990_DINER_598_OK" if integrated else MARKER
    receipt.write_text(json.dumps({"marker":outcome,"integrated_990":integrated,"legacy_migration_tested":False,"slot":"File A","map":598,"xy":[6,9],"disk_only_event":912,
        "physical_space":True,"stock_load_menu":True,"title_intro_not_tested":True,"synthetic_slot_unchanged":True})+"\n",encoding="utf8")
    print(outcome)
if __name__=="__main__":
    run(*(Path(x) for x in sys.argv[1:]))
