"""Run a real native Kalos title/field proof against this job's compiled copy."""
import os
import json
from pathlib import Path
import secrets
import shutil
import sys
import time
import zlib

from scripts.mapid_windows.deployment import all_parents, plain, need
from scripts.official_rules.prepare_restore import Marshal, RubyString, dump
from server.ruby_marshal import loads
from hashlib import sha256, sha1

REF="refs/heads/qa/mapid-windows-kalos-r05-source"
PROVEN_START="a64072ed490ebe6da7171828b3aa065374d43dd4"
ENTRY="Data/blue-kalos-r04-walk.rb"
MANIFEST="Data/blue-kalos-win-r04-native-boot.txt"
VIOLA="Data/blue-kalos-r04-owned-viola.rb"
R05_WITNESS="Data/blue-kalos-r05-owned-walk.rb"
PASSIVE_HIT="Data/blue-kalos-r05-passive-hit.rb"
R05_PROVIDER="Data/blue-mapid-kalos-r05-stage/KalosCamphrier.rb"
R06_WITNESS="Data/blue-mapid-kalos-r06-walk-witness.rb"
OWNED_CHECKPOINT="Data/blue-mapid-kalos-owned-checkpoint.rb"
DGL="b000e06575f6aeef1b8a21ed9291b5ed57658fbb"


def stage_title(game,recipe,report,ids):
    # The adapter/guard is exactly the already piloted source-only contract.
    from scripts.mapid_windows.regional_start_stage import PLUGIN, SIGNATURE
    from qa.mapid_lab.physical_prologue_native_stage import append_verified_provider
    root=all_parents(Path(os.environ["GITHUB_WORKSPACE"])/"approved-kalos-start")
    import subprocess
    need(subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PROVEN_START,
         "Unapproved native title source")
    src=all_parents(root/"qa/mapid_lab")
    sys.path.insert(0,str(src))
    from kalos_windows_authenticated_start import render
    title_path=plain(game/PLUGIN/"TitleKanto.rb")
    runtime=plain(recipe/"scripts/mapid_windows/RegionalStartRuntime.rb")
    start_path=plain(game/PLUGIN/"RegionStart.rb")
    old_start=start_path.read_text(encoding="utf-8-sig")
    need("BlueMapIDLabWindows-v1" in old_start and "BlueMapIDLabRegionalStart" not in old_start,
         "Unexpected native base regional start")
    title,new_start=render(title_path.read_bytes(),runtime.read_bytes())
    title_path.write_bytes(title.encode("utf-8"))
    start_path.write_bytes((old_start.rstrip()+"\n"+new_start.rstrip()+"\n"+SIGNATURE+"\n").encode())
    append_verified_provider(game,report,ids,installed=True)
    plugin=all_parents(game/"Plugins/ZZZZ Blue MapID Kalos R04")
    guard=plain(recipe/"qa/mapid_lab/KalosWindowsStartSealExactReadback.rb").read_bytes().replace(b"\r\n",b"\n")
    digest=plain(recipe/"qa/mapid_lab/hoenn_physical_native_digest.rb").read_bytes().replace(b"\r\n",b"\n")
    need(sha1(f"blob {len(digest)}\0".encode()+digest).hexdigest()==DGL,
         "Native embedded digest source is not the reviewed implementation")
    for name,data in (("KalosWindowsStartSeal.rb",guard),
                      ("KalosWindowsDigest.rb",digest.replace(b"BlueMapIDHoennCandidateDigests",b"BlueMapIDHoennReleaseDigests"))):
        with plain(plugin/name).open("xb") as out:
            out.write(data)


def write_attested_manifest(game):
    required=sorted([f"Data/Map{mid}.rxdata" for mid in range(5000,5011)]+[
      "Data/MapInfos.rxdata","Data/Map5099.rxdata","Data/Map5109.rxdata",
      "Data/Tilesets.rxdata","Data/trainers.dat","Data/trainer_types.dat",
      "Data/PluginScripts.rxdata","Data/blue-kalos-opening-battle-ready.txt",
      "Graphics/Tilesets/QA_Kalos_Win_R04_Approved_V2.png",
      "Graphics/Tilesets/QA_Kalos_Win_R05_Approved_V3.png",R05_PROVIDER,
      "Data/Map5022.rxdata","Data/Map5071.rxdata","Data/Map5110.rxdata","Data/blue-kalos-post-viola-ready.txt"])
    known={"Data/trainer_types.dat":"c1bdfc1e46b991d2304d889ff28d2ffd04aa3297777eca3cff667a4592d239af",
           "Data/trainers.dat":"be0698519ec672aeedd5166a2f546c6aee87758cb11b322eee40a11f2d15defc"}
    if os.getenv("BLUE_MAPID_R06_WALK")=="1":
        from qa.mapid_lab.kalos_windows_r06_mount_scope import CANDIDATE, PROVIDER_SHA
        known.update(CANDIDATE)
        known[R05_PROVIDER]=PROVIDER_SHA
        required=sorted(set(required)|set(known))
    proven={rel:sha256(all_parents(game/rel).read_bytes()).hexdigest() for rel in required}
    need(all(proven[rel]==s for rel,s in known.items()),
         "Native trainer table differs from compile-only proof; refuse game boot")
    text="\n".join(["BLUE_KALOS_WIN_R05_NATIVE_BOOT_V1","legacy_doors=20","map_count=991",
                     *(f"{rel}={d}" for rel,d in proven.items())])+"\n"
    data=text.encode("ascii")
    with plain(game/MANIFEST).open("xb") as out:
        out.write(data)
    return sha256(data).hexdigest()


def inject(raw):
    mar=Marshal(raw)
    rows=mar.read()
    mains=[row for row in rows if row[1]==b"Main"]
    need(mar.i==len(raw) and len(mains)==1,"Unexpected native archive in title probe")
    row=mains[0]
    source=zlib.decompress(row[2]).decode("utf-8")
    anchor="    Game.set_up_system"
    need(source.count(anchor)==1 and "BlueKalosNativeWalk" not in source,"Native boot moved")
    hook=f'''
    begin
      load "{VIOLA}"
      load "{ENTRY}"
      load "{R05_PROVIDER}"
      load "{PASSIVE_HIT}" if ENV["BLUE_KALOS_FROAKIE_SECOND_POTION"] == "1"
      load "{R05_WITNESS}"
      load "{R06_WITNESS}" if ENV["BLUE_MAPID_R06_WALK"] == "1"
      load "{OWNED_CHECKPOINT}" if ENV["BLUE_MAPID_KALOS_CHECKPOINT"] == "save"
      BlueKalosNativeWalk.install
    rescue LoadError, SyntaxError, StandardError => e
      File.binwrite(File.join(ENV.fetch("BLUE_KALOS_WALK_PROOF"),"error.txt"),e.full_message)
      exit! 1
    end
'''
    row[2]=RubyString(zlib.compress(source.replace(anchor,anchor+hook).encode()))
    return b"\x04\x08"+dump(rows)


def route_config(raw):
    config=loads(raw)
    lookup={(d[b"source"],d[b"destination"]):d for d in config[b"doors"]}
    need(len(lookup)==20 and config[b"ids"]==list(range(5000,5011)) and config[b"spawn"]==[5000,2,1],
         "Legacy route config differs before real input")
    return lookup


def run(scratch,game,recipe,mesa,head,config):
    from qa.mapid_lab.native_title_retry import PreTitleWindowLost
    need(os.name=="nt" and os.environ["GITHUB_REF"]==REF and
         os.environ["RUNNER_ENVIRONMENT"]=="github-hosted" and os.environ["GITHUB_SHA"]==head,
         "Walk only in current hosted Windows QA")
    config=route_config(config)
    seal=write_attested_manifest(game)
    proof=all_parents(scratch/"kalos-r04-native-walk")
    proof.mkdir()
    prior=plain(game/"Data/Scripts.rxdata")
    scripts=prior.read_bytes()
    changes=[game/ENTRY,game/MANIFEST,game/VIOLA,game/R05_WITNESS]
    passive=os.environ.get("BLUE_KALOS_FROAKIE_SECOND_POTION")=="1"
    if passive:
        changes.append(game/PASSIVE_HIT)
    try:
        with plain(game/ENTRY).open("xb") as f:
            f.write(plain(recipe/"qa/mapid_lab/KalosWindowsNativeWalk.rb").read_bytes())
        with plain(game/VIOLA).open("xb") as f:
            f.write(plain(recipe/"qa/mapid_lab/KalosWindowsViolaAuthoredTeam.rb").read_bytes())
        with plain(game/R05_WITNESS).open("xb") as f:
            f.write(plain(recipe/"qa/mapid_lab/KalosWindowsR05WalkWitness.rb").read_bytes())
        if os.getenv("BLUE_MAPID_R06_WALK")=="1":
            with plain(game/R06_WITNESS).open("xb") as f:
                changes.append(game/R06_WITNESS)
                f.write(plain(recipe/"qa/mapid_lab/KalosWindowsR06WalkWitness.rb").read_bytes())
        if os.getenv("BLUE_MAPID_KALOS_CHECKPOINT")=="save":
            need(os.getenv("BLUE_MAPID_R06_WALK")=="1","checkpoint belongs only to the hosted R06 test")
            with plain(game/OWNED_CHECKPOINT).open("xb") as f:
                changes.append(game/OWNED_CHECKPOINT)
                f.write(plain(recipe/"qa/mapid_lab/KalosWindowsOwnedCheckpoint.rb").read_bytes())
        if passive:
            raw=plain(recipe/"qa/mapid_lab/KalosPassiveNativeHit.rb").read_bytes().replace(b"\r\n",b"\n")
            need(sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()=="ad4abbdccf393aa0493fa278cb70badc3823f8dc",
                 "Passive hit source differs from verified Ubuntu contract")
            with plain(game/PASSIVE_HIT).open("xb") as out:
                out.write(raw)
        prior.write_bytes(inject(scripts))
        for key in ("opengl32.dll","libglapi.dll","libgallium_wgl.dll"):
            src=plain(mesa/"x64"/key)
            if src.is_file():
                dest=plain(game/key)
                with dest.open("xb") as stream:
                    changes.append(dest)
                    stream.write(src.read_bytes())
        need(any(p.name=="opengl32.dll" for p in changes),"Missing verified gameplay renderer")
        for attempt in (1,2):
            app=all_parents(proof/f"attempt-{attempt}")
            app.mkdir()
            try:
                walk_process(game,app,seal,config)
                break
            except PreTitleWindowLost:
                if attempt!=1:
                    raise
                # Only the matched, already-released SDL loss before any menu or
                # Ruby exception can reopen a fresh owned process. No rebuild.
                old=all_parents(app.with_name(app.name+"-profile")/"saves")
                need(not any(old.iterdir()),"Unexpected save in pre-title restart")
                print("MAPID_KALOS_NATIVE_WALK_PRETITLE_RESTART",flush=True)
    finally:
        prior.write_bytes(scripts)
        for path in changes:
            deadline=time.monotonic()+8
            while True:
                try:
                    plain(path).unlink(missing_ok=True)
                    break
                except PermissionError:
                    if time.monotonic()>=deadline:
                        raise
                    time.sleep(.15)

def report_kalos_startup_fault(job,pid,game,proof):
    """Read only a scoped Application Error record for our disposable game."""
    import base64
    import re
    import subprocess
    import json
    from qa.mapid_lab.native_startup_fault import EVENT_QUERY, is_native_startup_fault
    status=job.poll(0)
    if (not is_native_startup_fault(status) or os.name!="nt" or
        os.getenv("GITHUB_ACTIONS")!="true" or os.getenv("RUNNER_OS")!="Windows" or
        os.getenv("RUNNER_ENVIRONMENT")!="github-hosted" or os.getenv("GITHUB_REF")!=REF or
        os.getenv("GITHUB_REPOSITORY")!="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" or
        os.getenv("BLUE_KALOS_WALK_READ_WER")!="1" or not isinstance(pid,int) or pid<=0):
        return
    cache=Path(os.environ["LOCALAPPDATA"]).resolve(strict=True)/"BlueMapIDLabSetupCache"
    game=game.resolve(strict=True)
    proof=proof.resolve(strict=True)
    base=game.parent
    if (base.parent!=cache or re.fullmatch(r"recipe-[0-9a-f]{32}",base.name) is None or
        game!=base/"run" or proof.parent!=base/"scratch"/"kalos-r04-native-walk" or
        proof.name not in ("attempt-1","attempt-2") or
        any((proof/name).exists() for name in ("title.txt","title.txt.tmp","error.txt"))):
        return
    env={k:v for k,v in os.environ.items()
         if not any(term in k.upper() for term in ("TOKEN","PASSWORD","SECRET"))}
    env.update(BLUE_MAPID_QA_FAULT_EXE=str(plain(game/"Game.exe")),
               BLUE_MAPID_QA_FAULT_PID=str(pid))
    print("MAPID_KALOS_NATIVE_APP_EVENT_QUERY exit=0xc0000094",proof.name,flush=True)
    encoded=base64.b64encode(("& {\n"+EVENT_QUERY+"\n}\nexit 0\n").encode("utf-16le")).decode("ascii")
    for attempt in range(3):
        try:
            # Installer child intentionally receives a minimal PATH.
            win=Path(os.environ.get("SystemRoot","C:/Windows"))
            powershell=win/"System32"/"WindowsPowerShell"/"v1.0"/"powershell.exe"
            p=subprocess.run([str(powershell),"-NoProfile","-NonInteractive","-EncodedCommand",encoded],
                             env=env,stdin=subprocess.DEVNULL,capture_output=True,
                             encoding="utf-8",errors="replace",timeout=10,check=False)
        except (subprocess.SubprocessError,OSError,UnicodeError) as exc:
            print("MAPID_KALOS_NATIVE_APP_EVENT_UNAVAILABLE",type(exc).__name__,flush=True)
            return
        if p.returncode:
            stderr=p.stderr.lower()
            known=("accessdenied","unauthorizedaccess","parsererror","unexpectedtoken","securityexception")
            result=next((mark for mark in known if mark in stderr),"other")
            print("MAPID_KALOS_NATIVE_APP_EVENT_UNAVAILABLE powershell_exit",p.returncode,result,flush=True)
            return
        if p.stdout.strip():
            try:
                event=json.loads(p.stdout)
                module=event["module"]
                offset=event["fault_offset"]
                if (event["event_id"]==1000 and event["pid"]==pid and event["code"]=="0xc0000094" and
                    re.fullmatch(r"[A-Za-z0-9._ -]{1,96}",module) and
                    re.fullmatch(r"(?:0x)?[a-fA-F0-9]{1,16}",offset)):
                    print("MAPID_KALOS_NATIVE_APP_EVENT_1000",module,offset,flush=True)
                    return
            except (KeyError,TypeError,ValueError):
                pass
            print("MAPID_KALOS_NATIVE_APP_EVENT_UNAVAILABLE invalid_record",flush=True)
            return
        if attempt<2:
            time.sleep(2)
    print("MAPID_KALOS_NATIVE_APP_EVENT_UNAVAILABLE no_matching_event",flush=True)


def walk_process(game,proof,seal,config):
    from qa.mapid_lab.windows_owned_job import OwnedWindowsJob, windows_for
    from qa.mapid_lab.hoenn_physical_native import HoennOpening, wait
    from qa.mapid_lab.native_title_retry import safe_pre_title
    from qa.mapid_lab.kanto_reindexed_continue import physical_key
    home=all_parents(proof.with_name(proof.name+"-profile"))
    home.mkdir()
    env={key:val for key,val in os.environ.items() if not any(t in key.upper() for t in ("TOKEN","SECRET","PASSWORD"))}
    for key in ("APPDATA","LOCALAPPDATA","USERPROFILE"):
        path=home/key.lower()
        path.mkdir()
        env[key]=str(path)
    saves=all_parents(home/"saves")
    saves.mkdir()
    nonce=secrets.token_hex(16)
    env.update(BLUE_KALOS_BOOT_SHA256=seal,BLUE_KALOS_WALK_NONCE=nonce,
               BLUE_KALOS_WALK_PROOF=str(proof),BLUE_KALOS_WALK_SAVE=str(saves),
               GALLIUM_DRIVER="llvmpipe",ALSOFT_DRIVERS="null")
    with (proof/"native.log").open("xb") as log, OwnedWindowsJob() as job:
        pid=job.start(game/"Game.exe",game,env,log,())
        opening=HoennOpening(job,pid,game,saves,proof,nonce)
        try:
            safe_pre_title(wait,job,pid,game,opening.slot,proof,nonce,"New Game")
            need(opening.checkpoint("title_ready",seconds=25)=="native_load_scene_updating",
                 "Native load scene did not finish drawing")
            time.sleep(.45)

            def began_region_flow():
                return any(opening.cue(mark) is not None for mark in (
                    "region_flow_enter","region_menu","native_title_choice","region_flow_return"))

            for pulse in range(2):
                if began_region_flow():
                    break
                need(opening.cue("title_ready")=="native_load_scene_updating",
                     "Do not send a key when the original tile selector isn't confirmed")
                physical_key(job,pid,game,opening.slot,vk=0x20,scancode=0x39,
                             duration=.31 if pulse==0 else .43,accepted=began_region_flow)
                deadline=time.monotonic()+2
                while time.monotonic()<deadline and not began_region_flow():
                    opening.check_process()
                    time.sleep(.08)
            opening.checkpoint("region_flow_enter",seconds=15)
            index=int(opening.checkpoint("region_menu",seconds=170))
            need(index==6,"Ordinary Kalos slot is not the original sixth offset")
            opening.checkpoint("region_menu_cursor_0")
            time.sleep(.25)
            for target in range(1,index+1):
                opening.press(2,duration=.12)
                need(opening.checkpoint(f"region_menu_cursor_{target}",seconds=10)==str(target),
                     "No observed cursor movement to the exact native target")
            # Use Confirm only after the actual native cursor visibly reached Kalos.
            opening.press()
            need(opening.checkpoint("authenticated_region_request",seconds=25)=="KALOS,true,index=6",
                 "Live menu did not send the exact Kalos request")
            opening.checkpoint("character",seconds=80)
            opening.name()
            opening.checkpoint("identity",seconds=40)
            need(opening.checkpoint("initial",seconds=80)=="5000,2,1,2,empty","Wrong authentic bedroom")
            opening.checkpoint("field_ready")

            def cross(src,dst):
                door=config[(src,dst)]
                opening.walk_to(src,door[b"event"],"touch")
                wait_map(dst,door[b"arrival"])

            def wait_map(mid,xy):
                deadline=time.monotonic()+12
                previous=None
                # Read-only requests provide current map without starting any map event.
                while time.monotonic()<deadline:
                    data=opening.request(mid,0,"touch")
                    previous=data["position"]
                    if previous==[mid,*xy]:
                        return
                raise RuntimeError(f"Unexpected native arrival {previous} instead of {mid},{xy}")

            def chain(ids):
                for left,right in zip(ids,ids[1:]):
                    cross(left,right)

            chain([5000,5001,5002,5003,5004])
            opening.walk_to(5004,101,"use")
            opening.checkpoint("physical_starter_menu",seconds=50)
            deadline=time.monotonic()+30
            nudged=False
            while opening.cue("starter_choices_visible") is None and time.monotonic()<deadline:
                opening.check_process()
                if opening.cue("starter_prompt_pausing") and not nudged:
                    physical_key(job,pid,game,opening.slot,vk=0x20,scancode=0x39,
                                 duration=.18,accepted=lambda: opening.cue("starter_choices_visible") is not None)
                    nudged=True
                time.sleep(.08)
            need(opening.checkpoint("starter_choices_visible",seconds=5)=="4","Original four Aquacorde options not visible")

            probe=os.environ.get("BLUE_KALOS_AQUACORDE_FROAKIE")=="1"
            need(opening.checkpoint("starter_cursor_0")=="0","Wrong physical Aquacorde starting cursor")
            for expected in range(1,3 if probe else 2):
                opening.press(2,duration=.12)
                need(opening.checkpoint(f"starter_cursor_{expected}",seconds=10)==str(expected),
                     "No verified physical cursor movement")
            opening.press()
            need(opening.checkpoint("starter_choice",seconds=10)==("2" if probe else "1"),"Wrong menu selection")
            opening.checkpoint("starter_confirm_froakie" if probe else "starter_confirm_fennekin",seconds=10)
            chosen="FROAKIE" if probe else "FENNEKIN"
            need(opening.checkpoint("starter",seconds=35,advance=True)==f"{chosen},5,5004","Unexpected physical starter")
            if probe:
                fields=opening.checkpoint("froakie_metadata",seconds=7).split("|")
                need(len(fields)==10 and fields[:3]==["FROAKIE","5","5004"] and
                     not any(saves.iterdir()) and not opening.cue("probe_forbidden"),
                     "Unexpected metadata/saves/combat in Froakie-only probe")
                species,lvl,mid,ability,growth,exp,limits,stats,moves,learnset=fields
                stats=list(map(int,stats.split(",")))
                limits=list(map(int,limits.split(",")))
                live=[]
                for row in moves.split(";"):
                    move,pp,total,kind,category,power,accuracy=row.split(",")
                    live.append({"move":move,"pp":int(pp),"total_pp":int(total),"type":kind,
                                 "category":int(category),"power":int(power),"accuracy":int(accuracy)})
                need(len(stats)==7 and stats[0]==stats[1] and len(limits)==4 and
                     int(exp)==limits[0] and len({v["move"] for v in live})==len(live) and
                     all(v["pp"]==v["total_pp"]>0 for v in live),"Invalid native metadata")
                learnset=[[int(l),m] for l,m in (row.split(",") for row in learnset.split(";") if row)]
                evidence=dict(species=species, level=int(lvl), map=int(mid), ability=ability, growth=growth,
                              experience=int(exp), experience_levels_5_to_8=limits, stats=stats, moves=live,
                              early_learnset=learnset, cursor=2, menu_options=4, stage="physical_aquacorde_gift",
                              save_files=0, battle=False, purchase=False, r04=False, r05=False, r06=False,
                              installed=False, published=False)
                print("MAPID_WINDOWS_KALOS_FROAKIE_NATIVE_AQUACORDE_PROBE_OK "+
                      json.dumps(evidence,ensure_ascii=True,sort_keys=True),flush=True)
                if os.environ.get("BLUE_KALOS_FROAKIE_DUEL")!="1":
                    return
                actual=[(row["move"],row["total_pp"]) for row in live]
                need(actual==[("GROWL",40),("POUND",35),("WATERGUN",25)],"Exact previous starter data changed")
            opening.checkpoint("letter_received",seconds=50,advance=True)
            chain([5004,5003,5002,5001])
            opening.walk_to(5001,101,"use")
            opening.checkpoint("mother_letter",seconds=50,advance=True)
            print(f"MAPID_WINDOWS_KALOS_R04_NATIVE_OPENING_WALK_OK spawn=5000,2,1,2 starter={chosen},5,5004 letter=5001",flush=True)
            chain([5001,5002,5003,5004,5005,5006,5007,5008,5010])
            opening.walk_to(5010,211,"use")
            opening.checkpoint("viola_npc",seconds=40,advance=True)
            if probe:
                from qa.mapid_lab.kalos_windows_r05_native_walk import SycamoreCommands
                need(opening.checkpoint("froakie_viola_zero")=="0","Viola Potion scope changed")
                result=SycamoreCommands(opening,phase="viola").play()
            else:
                result=opening.play_rival()
            need(result in ("defeat","victory"),"Unrecognized native battle outcome")
            opening.checkpoint("viola_observed")
            for receipt in ("viola_expected_at_start","viola_native_level_up"):
                observed=opening.cue(receipt)
                if observed is not None:
                    print("MAPID_WINDOWS_KALOS_VIOLA_NATIVE_ATTESTED",receipt,observed,flush=True)
            for move_receipt in sorted(proof.glob("viola_selected_move_*.txt")):
                print("MAPID_WINDOWS_KALOS_VIOLA_LEGAL_MOVE",plain(move_receipt).read_text(encoding="utf-8",errors="replace").split(",")[-1],flush=True)
            win=result=="victory"
            if not win:
                opening.checkpoint("viola_rejected",seconds=50,advance=True)
            if win:
                opening.checkpoint("viola_receipt",seconds=50,advance=True)
                cross(5010,5008)
                from qa.mapid_lab.kalos_windows_r04_r06_candidate_join import portal
                ret,_,_,args=portal(loads(plain(game/"Data/Map5109.rxdata").read_bytes()),5008)
                need(args[2:4]==[15,1],"Approved native return destination changed")
                for src,event,dst,landing in [(5008,4,5109,[15,54]),(5109,ret,5008,[15,1])]:
                    opening.walk_to(src,event,"touch")
                    wait_map(dst,landing)
            print("MAPID_WINDOWS_KALOS_R04_NATIVE_WALK_BATTLE_OK "+str(result)
                  +" r04_reciprocal="+str(int(win))+" existing_doors=20 maps=991"
                  +" fake_badge=0 installed=0 published=0",flush=True)
            if win:
                from qa.mapid_lab.kalos_windows_r05_native_walk import after_viola
                after_viola(opening,job,pid,game,proof,nonce,cross,wait_map)
        except Exception:
            print("MAPID_KALOS_NATIVE_WALK_STOP",windows_for({pid}),flush=True)
            try:
                report_kalos_startup_fault(job,pid,game,proof)
            except (OSError,ValueError) as failure:
                print("MAPID_KALOS_NATIVE_APP_EVENT_UNAVAILABLE",type(failure).__name__,flush=True)
            for tap in sorted(proof.glob("viola_species_trace_*.txt")):
                print("MAPID_KALOS_VIOLA_NATIVE_SPECIES_TRACE",plain(tap).read_text(encoding="utf-8",errors="replace")[-2300:],flush=True)
            for shop_tap in sorted(proof.glob("r05_shop_trace_*.txt")):
                print("MAPID_WINDOWS_KALOS_R05_POTION_NATIVE_UI_TRACE",plain(shop_tap).read_text(encoding="utf-8",errors="replace")[:720],flush=True)
            for shop_receipt in sorted(proof.glob("r05_potion_*_v*.txt")):
                print("MAPID_WINDOWS_KALOS_R05_NATIVE_SHOP_RECEIPT",shop_receipt.stem,plain(shop_receipt).read_text(encoding="utf-8",errors="replace")[:420],flush=True)
            for cue in ("r05_potion_top_waiting.txt","r05_potion_shop.txt","r05_potion_top_buy.txt","r05_potion_stock_visible.txt",
                        "r05_potion_stock_chosen.txt","r05_potion_quantity.txt","r05_potion_confirm.txt","r05_potion_paid.txt",
                        "r05_potion_stock_exit.txt","r05_potion_top_exit.txt","r05_potion_shop_closed.txt",
                        "r05_potion_battle_chosen.txt","r05_potion_native_heal.txt","r05_before_partner_closed.txt","sycamore_actual_roster.txt","sycamore_real_win.txt",
                        "sycamore_partner_cursor0.txt","sycamore_new_party_member.txt","sycamore_route5_open.txt",
                        "legacy_r01_retouch.txt","starter_choices_visible.txt","starter_cursor_0.txt","starter_cursor_1.txt","starter_cursor_2.txt","starter_choice.txt",
                        "starter_confirm_froakie.txt","froakie_metadata.txt","probe_forbidden.txt",
                        "starter_confirm_fennekin.txt","starter.txt","bootstrap.txt","title.txt","title_ready.txt","native_title_choice.txt",
                        "region_flow_enter.txt","region_titles_enter.txt","region_reseal_enter.txt","region_reseal_return.txt",
                        "region_titles_complete.txt","region_dialog_entry.txt","region_prompt_draw.txt",
                        "region_prompt_pausing.txt","region_menu_controller.txt","region_menu.txt","native_region_choice.txt",
                        "region_flow_return.txt","authenticated_region_request.txt","viola_expected_at_start.txt",
                        "viola_native_level_up.txt","viola_observed.txt","error.txt","native.log"):
                found=plain(proof/cue)
                if found.is_file():
                    result=found.read_text(encoding="utf-8",errors="replace")[-3500:]
                    print("MAPID_KALOS_NATIVE_WALK_DIAGNOSTIC",cue,result,flush=True)
            raise
