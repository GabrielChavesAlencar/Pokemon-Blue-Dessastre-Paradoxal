"""Scratch-only native Nemona fight proof; no unlock, real rewards or saves."""
from copy import deepcopy
import re
from pathlib import Path
import subprocess
import hashlib
import os
import secrets
import shutil
import sys
import zlib

import paldea_a04k_nemona_detached as detached
import paldea_a04i_nemona_provenance as donor
import paldea_nemona_roster_native as roster_native
import paldea_cabo_poco as cabo
from build_johto_events import EVENT_CLASSES, command
from paldea_cabo_poco_native import prepare_kanto, KANTO_MARKER
from scripts.official_rules.prepare_restore import Marshal, RubyString, dump

CASES=[{"case":"fuecoco_win","starter":"FUECOCO","start_level":35,"selected_move":"EMBER","decision":1},{"case":"quaxly_loss","starter":"QUAXLY","start_level":5,"selected_move":"GROWL","decision":2},{"case":"sprigatito_win","starter":"SPRIGATITO","start_level":35,"selected_move":"LEAFAGE","decision":1}]
MARKER="MAPID_PALDEA_A04N_NEMONA_NATIVE_REAL_WIN_LOSS_TERA_GATE_CLOSED_OK"
ONE_CALL=b"PaldeaNemonaFightNative.on_touch_battle"
BRANCH="refs/heads/qa/mapid-pilot-paldea-cabo-poco"
PROFILE="blue-paldea-nemona-fight-profile"
PROBE="paldea_nemona_fight_native.rb"
ROUTE="blue-paldea-nemona-fight-native-route.dat"
ADAPTERS=("paldea_nemona_fight_native_owner_guard.rb",
          "paldea_nemona_fight_native_copied_adapters.rb",
          "paldea_nemona_fight_native_payout_witness.rb")
INDEX="Data/MapInfos.rxdata"
ROAD_MARKER="MAPID_PALDEA_A04O_NATIVE_LOS_PLATOS_NEMONA_TOUCH_RETURN_OK"
ROAD_DATA="blue-paldea-a04o-native-route.dat"
ROAD_HELPER="paldea_a04o_nemona_los_platos_native.rb"
ROAD_ENGINE="paldea_a04_roundtrip_native.rb"
NURSE_HELPERS=("paldea_a04p_los_platos_center_native.rb","paldea_a04p_los_platos_center.rb")
NURSE_MARKER="MAPID_PALDEA_A04R_NEMONA_RETURN_FREE_NURSE_OK"

def road_rows(route):
    def transfer(e):
        return [e[k] for k in ("source","destination","event_id","approach","cap","arrival",
                              "direction","arrive_facing")]
    cabo.need(route["town_seed"]==[27,11] and route["closed_cap_attempt"]==[8,28,1] and
              route["native_scene_touch"]==[2,28,2] and route["steps"]==102 and route["warps"]==2,
              "wrong frozen route evidence")
    rows=[route["town_out"],transfer(route["town_to_area"]),route["area_before_duel"],
          route["area_after_duel"],transfer(route["area_to_town"]),route["town_return"]]
    cabo.need([rows[i] for i in (1,4)]==[[8001,8012,3,[21,1],[21,0],[36,27],8,8],
                   [8012,8001,103,[36,27],[36,28],[21,1],2,2]]
              and [len(rows[i]) for i in (0,2,3,5)]==[16,34,33,16],"wrong signed compound roadmap")
    return rows

def verify_round_trip(path,nonce):
    want=f"{nonce},{ROAD_MARKER},104,2,2"
    cabo.need(path.read_text(encoding="ascii")==want,"missing exact nonce-bound native roundtrip")
    return {"marker":ROAD_MARKER,"native_steps":104,"physical_touch_transfers":2,
            "blocked_gate_attempts":2,"return_to":[8001,27,11]}


def stage_events(raw):
    m=cabo.loads(raw)
    before=deepcopy(m.attrs)
    e=m.attrs["@events"]
    touch=e[detached.TOUCH].attrs["@pages"][0]
    ops=touch.attrs["@list"]
    cabo.need([v.attrs["@code"] for v in ops]==[209,210,209,210,0],
              "the exact native motion has not been staged")
    touch.attrs["@list"]=ops[:-1]+[command(355,ONE_CALL),command(123,b"A",0),command(0)]
    quiet=detached.page("",8,0,True,[])
    quiet.attrs["@condition"].attrs["@self_switch_valid"]=True
    e[detached.TOUCH].attrs["@pages"].append(quiet)
    out=cabo.serialize(m,EVENT_CLASSES)
    readback=cabo.loads(out)
    cabo.need({k:v for k,v in readback.attrs.items() if k!="@events"}==
       {k:v for k,v in before.items() if k!="@events"} and
       readback.attrs["@events"][detached.ACTOR]==before["@events"][detached.ACTOR],
       "fight fixture modified terrain, metadata or real actor")
    return out


def case_rows(plan):
    cabo.need({r["starter"] for r in CASES}==set(plan) and len(CASES)==3,
         "all starter branches and both outcomes are required")
    rows=[]
    for c in CASES:
        party=plan[c["starter"]]
        rows.append([c["case"].encode("ascii"),c["starter"].encode("ascii"),c["start_level"],
         c["selected_move"].encode("ascii"),c["decision"],
         [[m["species"].encode("ascii"),m["level"],m["ability"].encode("ascii"),
          [x.encode("ascii") for x in m["moves"]],m["tera"].encode("ascii") if m["tera"] else None]
          for m in party]])
    return rows


def verify_observed(lines,case):
    label,r,count,tera,rewalk,deny,amount,wallet=lines
    turns=int(count)
    delta=int(amount)
    expected_delta=(270,) if case["decision"]==1 else (-40,0)
    cabo.need(label==case["case"] and int(r)==case["decision"] and turns>=1 and
        tera in ("PAWMI_ELECTRIC","PAWMI_NOT_SENT") and (int(r)==2 or tera=="PAWMI_ELECTRIC") and
        rewalk=="revisit_once" and deny=="cap_held_twice" and wallet=="wallet_restored" and
        delta in expected_delta,"wrong raw battle, Tera, revisit, cap or wallet evidence")
    return {"case":label,"native_decision":int(r),"commands":turns,"tera":tera,
            "second_touch_replayed":False,"gate_closed_before_and_after":True,
            "volatile_journey_payout":delta,"wallet_restored":True}

def inject(raw,academy=None,respawn=None):
    stream=Marshal(raw)
    rows=stream.read()
    main=[item for item in rows if item[1]==b"Main"]
    cabo.need(len(main)==1 and stream.i==len(raw),"unexpected Game.exe Main archive")
    script=zlib.decompress(main[0][2]).decode("utf8")
    if respawn:
        for label,expected in respawn.STOCK_SCRIPTS.items():
            chunks=[row for row in rows if row[1]==label]
            cabo.need(len(chunks)==1 and hashlib.sha256(zlib.decompress(chunks[0][2])).hexdigest()==expected,
                      f"unsupported stock respawn script: {label.decode('ascii')}")
    hook="    Game.set_up_system"
    cabo.need(script.count(hook)==1 and "PaldeaNemonaFightNative" not in script,"unexpected proof hook")
    if academy:
        compiler=[item for item in rows if item[1]==b"Compiler_MapsAndEvents"]
        cabo.need(len(compiler)==1 and hashlib.sha256(zlib.decompress(compiler[0][2])).hexdigest()==
                  academy.COMPILER_EVENTS_SHA, "unsupported Map300 compiler source; sandbox remains sealed")
        step="    Compiler.main"
        cabo.need(script.count(step)==1 and academy.COMPILER_PROBE not in script,
                  "unexpected Map300 compiler observer hook")
        script=script.replace(step,'''    if ENV.fetch("BLUE_PALDEA_A04AB_ACADEMY","0")=="1" &&
        ENV.fetch("BLUE_PALDEA_A04N_NEMONA_FIGHT_MODE")=="prepare"
      begin
        load "Data/paldea_a04ab_museum_compiler_witness.rb"
        Compiler.main
      rescue Exception => error
        File.binwrite("Data/blue-paldea-nemona-fight-error.txt", error.full_message)
        exit! 1
      end
    else
      Compiler.main
    end''')
    test='''    begin
      case ENV.fetch("BLUE_PALDEA_A04N_NEMONA_FIGHT_MODE")
      when "prepare"
        path = File.realpath(ENV.fetch("BLUE_PALDEA_A04N_NEMONA_FIGHT_PROFILE"))
        nonce = ENV.fetch("BLUE_PALDEA_A04N_NEMONA_FIGHT_NONCE")
        raise "Kanto prepare fixture is not isolated" unless File.basename(path).casecmp?("blue-paldea-nemona-fight-profile") &&
          nonce.match?(/\\A[0-9a-f]{24}\\z/) && !File.exist?("Data/Map8012.rxdata")
        File.binwrite(File.join(path,"prepare.txt"), [nonce,"KANTO_ONLY_PRECOMPILE"].join(","))
      when "battle"
        load "Data/paldea_nemona_fight_native.rb"
        PaldeaNemonaFightNative.run
      else
        raise "invalid Paldea sealed stage"
      end
    rescue Exception => error
      File.binwrite("Data/blue-paldea-nemona-fight-error.txt", error.full_message)
      exit! 1
    end
    exit
'''
    main[0][2]=RubyString(zlib.compress(script.replace(hook,test+hook).encode("utf8")))
    return b"\x04\x08"+dump(rows)


def run(game,prior,mesa,receipt,road_test=False,nurse_test=False,south_gate_test=False,
        academy_test=False,respawn_test=False):
    gate=academy=respawn=None
    cabo.need(not respawn_test or (road_test and nurse_test and not (south_gate_test or academy_test)),
              "isolated stock respawn requires only the completed native Los Platos itinerary")
    if respawn_test:
        import paldea_a04ac_los_platos_respawn as respawn
    cabo.need(not academy_test or south_gate_test,"Academy proof requires the proven south route")
    if academy_test:
        import paldea_a04ab_academy_stage as academy
    if south_gate_test:
        import paldea_a04z_mesagoza_south_gate as gate
    cabo.need(not south_gate_test or not (road_test or nurse_test),"south gate and the earlier town route are separate fixtures")
    runner=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    game=game.resolve(strict=True)
    receipt=receipt.resolve()
    cabo.need(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and (not (gate or respawn) or (os.getenv("GITHUB_REPOSITORY")=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal"
                           and os.getenv("RUNNER_ENVIRONMENT")=="github-hosted"))
         and os.getenv("GITHUB_REF")==(respawn.BASE if respawn else academy.BASE if academy else gate.BASE if gate else BRANCH)
         and game==(cabo.ROOT/".blue-work/kanto-mapid-reindexed-178").resolve()
         and receipt.parent==runner and not os.path.lexists(receipt),"runner/branch-only sealed proof")
    original=cabo.json_read(prior)
    cabo.need(original["marker"]==KANTO_MARKER and original["installed_in_sandbox"]==178,
              "missing exact Kanto predecessor")
    data=game/"Data"
    ids=gate.IDS|{8031} if academy else gate.IDS if gate else {8012,8001} if road_test else {8012}
    cabo.need(not nurse_test or road_test,"nurse must use the verified roundtrip")
    dependencies=ADAPTERS+((ROAD_HELPER,ROAD_ENGINE) if road_test else ())+(
        NURSE_HELPERS if nurse_test else ()) + ((gate.PROBE,ROAD_ENGINE) if gate else ()) + (
        (academy.PROBE,) if academy else ()) + ((respawn.PROBE,) if respawn else ())
    error=data/"blue-paldea-nemona-fight-error.txt"
    for path in (data/PROBE,data/ROUTE,data/ROAD_DATA,error,data/"paldea_nemona_motion_native.rb",*(data/n for n in dependencies),*(data/f"Map{n}.rxdata" for n in ids)):
        cabo.need(not os.path.lexists(path),"old native fixture or occupied map path")
    read_file=lambda rel:cabo.read(game,rel)
    if academy:
        compilation_probe=data/academy.COMPILER_PROBE
        cabo.need(not os.path.lexists(compilation_probe),
                  "existing Museum compiler observer")
        academy_before=academy.before_compile(read_file,original)
    scripts=data/"Scripts.rxdata"
    scripts.write_bytes(inject(scripts.read_bytes(),academy=academy,respawn=respawn))
    if academy:
        shutil.copy2(Path(__file__).with_name(academy.COMPILER_PROBE),compilation_probe)
    for s in ("opengl32.dll","libglapi.dll","libgallium_wgl.dll"):
        dll=mesa/"x64"/s
        if dll.is_file():
            shutil.copy2(dll,game/s)
    cabo.need((game/"opengl32.dll").is_file(),"verified renderer is missing")
    profile=runner/PROFILE
    profile.mkdir()
    for key in ("appdata","local","home","saves"):
        (profile/key).mkdir()
    nonce=secrets.token_hex(12)
    env={k:v for k,v in os.environ.items() if not any(t in k.upper() for t in ("TOKEN","SECRET"))}
    env.update(APPDATA=str(profile/"appdata"),LOCALAPPDATA=str(profile/"local"),
        USERPROFILE=str(profile/"home"),BLUE_PALDEA_A04N_NEMONA_FIGHT_PROFILE=str(profile),
        BLUE_PALDEA_A04N_NEMONA_FIGHT_NONCE=nonce,GALLIUM_DRIVER="llvmpipe",ALSOFT_DRIVERS="null",
        BLUE_PALDEA_A04O_WALK="1" if road_test else "0",
        BLUE_PALDEA_A04R_WITH_NURSE="1" if nurse_test else "0",
        BLUE_PALDEA_A04Z_SOUTH_GATE="1" if gate else "0",
        BLUE_PALDEA_A04AB_ACADEMY="1" if academy else "0",
        BLUE_PALDEA_A04AC_RESPAWN="1" if respawn else "0")

    def execute(mode,witness,expected,attempts,case=None):
        for i in range(1,attempts+1):
            filename=profile/f"process-{mode}-{case or 'base'}-{i}.txt"
            with filename.open("xb") as log:
                p=subprocess.Popen([str(game/"Game.exe")],cwd=game,stdin=subprocess.DEVNULL,
                    stdout=log,stderr=subprocess.STDOUT,env={**env,"BLUE_PALDEA_A04N_NEMONA_FIGHT_MODE":mode,
                        "BLUE_PALDEA_A04N_NEMONA_FIGHT_CASE":case or ""})
                try:
                    status=p.wait(timeout=300)
                except subprocess.TimeoutExpired:
                    p.kill()
                    p.wait()
                    status="timeout"
            if error.exists():
                raise RuntimeError(error.read_text(encoding="utf8",errors="replace")[-9000:])
            tail=filename.read_text(encoding="utf8",errors="replace")[-7000:]
            cabo.need(status==0,f"Game.exe {mode} failed ({status}):\n{tail}")
            if witness.exists():
                got=witness.read_text(encoding="ascii")
                if case:
                    cabo.need(got.splitlines()[:2]==expected,"wrong real battle proof nonce or marker")
                    return got.splitlines()[2:]
                cabo.need(got==expected,"wrong sealed precompile receipt")
                return i
            cabo.need(i<attempts,f"Game.exe did not emit {mode} evidence:\n{tail}")

    def clean():
        cabo.need((data/"PluginScripts.rxdata").is_file() and
             not (data/"blue-compile-request.txt").exists() and
             not any((profile/"saves").iterdir()),"compiler failed or save isolation changed")

    builds=execute("prepare",profile/"prepare.txt",f"{nonce},KANTO_ONLY_PRECOMPILE",2)
    clean()
    print("MAPID_PALDEA_A04N_KANTO_COMPILED_WITHOUT_ACTOR",flush=True)
    if academy:
        witness=profile/academy.COMPILER_WITNESS
        compiler_write=(academy.witness_bytes(cabo.read(profile,academy.COMPILER_WITNESS),nonce)
                        if os.path.lexists(witness) else None)
    pose,story,gate_config,area,reg,catalog=detached.local_inputs()
    old_index,_,_,art=cabo.anchor_pallet(read_file,"installed",expected_open_id=8012)
    expected_absent={8000,8001,8002,8012,8013,8014,8028,8029,8031}
    cabo.need(not expected_absent & old_index.keys(),"only the closed Area One actor context is allowed")
    donor_checkout=cabo.ROOT/"game"
    donor_spec=donor.local_inputs()
    checkout_revision=subprocess.check_output(["git","-C",str(donor_checkout),"rev-parse","HEAD"],text=True).strip()
    cabo.need(checkout_revision==donor_spec["commit"],"no exact pinned stock Decades checkout")
    donor_assets=donor.audit(donor_spec,lambda item:subprocess.check_output(
          ["git","-C",str(donor_checkout),"cat-file","blob",item["git_blob"]]))
    active_sprite_paths={row["path"] for row in donor_assets["verified_roles"]
                         if row["role"] in ("overworld_4x4","battle_portrait")}
    for row in donor_assets["verified_roles"]:
        if row["path"] in active_sprite_paths:
            donor.verify_digest(read_file(row["path"]),row)
    out,evidence=detached.compose(read_file,"installed",pose,donor_assets,story,gate_config,area,reg,catalog)
    ground,_=detached.binding.handoff.closed.area.prepare(read_file,"installed",area,reg,catalog)
    staged={INDEX:ground[INDEX],"Data/Map8012.rxdata":stage_events(out)}
    road=None
    if road_test:
        import paldea_a04o_nemona_los_platos as combined
        prior_battle=cabo.json_read(cabo.HERE/"paldea_a04n_a04o_verified_receipt.json")
        if nurse_test:
            import paldea_a04r_los_platos_compound as compound
            earlier=[cabo.json_read(cabo.HERE/f"paldea_a04r_{n}_prior_receipt.json") for n in ("road","nurse")]
            staged,road=compound.compose(read_file,"installed",prior_battle,*earlier)
        else:
            staged,road=combined.compose(read_file,"installed",prior_battle)
        area_events=cabo.loads(staged["Data/Map8012.rxdata"]).attrs["@events"]
        original_events=cabo.loads(stage_events(out)).attrs["@events"]
        cabo.need(all(area_events[i]==original_events[i] for i in (detached.ACTOR,detached.TOUCH)),
                  "compound route changed the witnessed exact rival")
    if gate:
        staged=gate.stage(read_file,staged,reg,catalog)
    if academy:
        staged,museum_art,museum_proof=academy.stage(read_file,staged,reg,catalog,
                                                   academy_before,compiler_write)
    final_index=cabo.loads(staged[INDEX])
    cabo.need(set(final_index)==set(old_index)|ids and all(final_index[k]==v for k,v in old_index.items()),
              "fixture changed compiled index records")
    checks=[pose["gate_approach"],pose["closed_gate"],pose["player_point"],pose["candidate_actor_steps"]]
    scenarios=case_rows(detached.roster(story,gate_config))
    cabo.need(cabo.json_read(cabo.ROOT/".blue-work/official-rules/references.json")==roster_native.ARCHIVE_LOCK,
         "no authenticated official rules roots for the actual battle")

    def known_maps():
        return {f"Data/{p.name}" for p in data.iterdir() if re.fullmatch(r"Map[0-9]+\.rxdata",p.name,re.I)}

    old_maps=known_maps()
    cabo.need(len(old_maps)==385,"wrong 207 Decades + 178 Kanto compiled baseline")
    connections="Data/map_connections.dat"
    conn=cabo.loads(cabo.read(game,connections))
    cabo.need(isinstance(conn,list) and all(isinstance(row,list) and len(row)>=4 and
        not (ids & set((row[0],row[3]))) for row in conn),"a target already has real connections")
    adapter_sources={f"Plugins/ZZZZ Blue Story and Presentation/{name}"
                     for name in ("Campaign.rb","Story.rb")}
    for runtime in adapter_sources:
        raw=cabo.read(game,runtime)
        original=cabo.read(cabo.ROOT,"scripts/battle_polish/"+Path(runtime).name)
        cabo.need(raw.replace(b"\r\n",b"\n")==original.replace(b"\r\n",b"\n"),
                  "compiled Journey adapter source differs from checked-in source")
    if nurse_test:
        active_sprite_paths.add(compound.HEAL_SPRITE)
    share={*adapter_sources,connections,"Data/Tilesets.rxdata",f"Graphics/Tilesets/{art}.png",*active_sprite_paths}
    if academy:
        share.add(museum_art)
    share|={p.relative_to(game).as_posix() for p in data.glob("*.dat")}
    share|={p.relative_to(game).as_posix() for p in (game/"PBS").rglob("*.txt")}
    fingerprint=lambda: {rel:hashlib.sha256(cabo.read(game,rel)).hexdigest()
                         for rel in sorted(old_maps|share)}
    before=fingerprint()
    for name,raw in staged.items():
        (game/name).write_bytes(raw)
    cabo.need(fingerprint()==before,"terrain staging wrote protected maps or palette")
    shutil.copy2(Path(__file__).with_suffix(".rb"),data/PROBE)
    shutil.copy2(Path(__file__).with_name("paldea_nemona_motion_native.rb"),data/"paldea_nemona_motion_native.rb")
    for name in dependencies:
        shutil.copy2(Path(__file__).with_name(name),data/name)
    if road:
        trail=road_rows(road["route"])
        if respawn:
            respawn.check_route(trail)
        (data/ROAD_DATA).write_bytes(cabo.serialize(trail))
    (data/ROUTE).write_bytes(cabo.serialize([checks,scenarios]))
    print("MAPID_PALDEA_A04N_EXACT_FIGHT_STAGED_IN_SCRATCH",flush=True)
    observed=[]
    gate_proofs=[]
    academy_proofs=[]
    selected=CASES[:2] if gate else CASES[:1] if road_test else CASES
    for c in selected:
        label=c["case"]
        lines=execute("battle",profile/f"result-{label}.txt",[nonce,MARKER],1,case=label)
        observed.append(verify_observed(lines,c))
        if gate:
            value=(profile/f"south-{label}.txt").read_text(encoding="ascii")
            gate_proofs.append(gate.verify_witness(value,nonce,c))
        if academy:
            value=(profile/f"academy-{label}.txt").read_text(encoding="ascii")
            academy_proofs.append(academy.verify_witness(value,nonce,c))
        clean()
        cabo.need(fingerprint()==before and known_maps()==old_maps|{f"Data/Map{i}.rxdata" for i in ids} and
              all(cabo.read(game,name)==raw for name,raw in staged.items()),
              "battle touched protected engine tables, terrain, actor commands or index")
    physical_route=verify_round_trip(profile/"roundtrip-ok.txt",nonce) if road_test else None
    nurse_result=None
    if nurse_test:
        ns=(profile/"battle-nurse-ok.txt").read_text(encoding="ascii").split(",")
        cabo.need(len(ns)==5 and ns[:2]==[nonce,NURSE_MARKER] and int(ns[2])==2 and ns[3:]==["1","1"],
                  "did not confirm free healing of two real PP spent by the same Fuecoco")
        nurse_result={"declines":1,"accepts":1,"spent_in_native_duel_pp_restored":2,
                      "fixed_actor_event_id":201,"other_services_or_respawn":False}
    if respawn:
        result=respawn.verify(cabo.read(profile,"los-platos-respawn-ok.txt").decode("ascii"),nonce)
    if gate:
        cabo.need([r["decision"] for r in gate_proofs]==[1,2],"both native outcomes must authorize the same QA-only passage")
    import json
    if academy:
        cabo.need(len(academy_proofs)==2,"both witnessed battles must retain the closed-school roundtrip")
    with receipt.open("x",encoding="utf8") as out:
        json.dump({"marker":respawn.MARKER if respawn else academy.MARKER if academy else gate.MARKER if gate else NURSE_MARKER if nurse_test else ROAD_MARKER if road_test else MARKER,
            **({"stock_respawn":result} if respawn else {}),
            **({"native_academy_roundtrips":academy_proofs,"academy_static_walk_predecessor":"A04aa",
                "museum_compiler_receipt":museum_proof,
                "school_scene_started":False,"treasure_hunt_started":False,"academy_reserved_maps_installed":0}
               if academy else {}),
            **({"native_south_gate_roundtrips":gate_proofs,"fixture_transfers":4,"installed_external_links":0,
                "campaign_starter_integrated":False,"other_city_caps_remained_closed":True} if gate else {}),
            "native_battles":observed,**({"native_healing_after_same_battle":nurse_result,
            "base_native_runs":road["base_native_runs"],"exact_town_events":road["exact_local_map8001_events"]} if nurse_test else {}),
            **({"route":physical_route,"source_a04n":road["a04n"],"campaign_starter_integrated":False,
                "external_portals_activated":0,"proof_only_internal_touch_tiles":6} if road_test else {}),
            "compiled_maps_preserved":len(old_maps),
            "save_files_written":0,"portals_activated":0 if not road_test else 6,"campaign_advanced":False,
            "same_exact_native_actor":True,"permanent_rewards_awarded":False,"official_rules_pins":roster_native.ARCHIVE_LOCK,
            "verified_sprite_hashes":{v["role"]:v["sha256"] for v in donor_assets["verified_roles"]}},
             out,indent=2)
        out.write("\n")
    if respawn:
        print(respawn.MARKER,"physical departure, temporary depleted party, native point/heal/return, no save or regional policy",flush=True)
    elif academy:
        print(academy.MARKER,"two 92-step Academy walks, four Academy touches, six closed-door refusals, no school or save",flush=True)
    elif gate:
        print(gate.MARKER,"two completed native cases, four physical touch transfers, six closed-cap denials, no saves",flush=True)
    elif nurse_test:
        print(NURSE_MARKER,"104 steps, 2 native roads, Nemona/Tera and two real PP restored free after return",flush=True)
    elif road_test:
        print(ROAD_MARKER,"104 steps, 2 genuine road transfers, 2 cap denials and Tera; no external route",flush=True)
    else:
        print(MARKER, "3 branches, authentic raw win/loss and Tera; no transfer",flush=True)


if __name__=="__main__":
    if len(sys.argv)==3 and sys.argv[1]=="--prepare-kanto":
        prepare_kanto(Path(sys.argv[2]), allow_a04z=True, allow_academy=True, allow_respawn=True)
    elif len(sys.argv)==6 and sys.argv[1]=="--los-platos-stock-respawn-only":
        run(*(Path(arg) for arg in sys.argv[2:]),road_test=True,nurse_test=True,respawn_test=True)
    elif len(sys.argv)==6 and sys.argv[1]=="--mesagoza-academy-only":
        run(*(Path(arg) for arg in sys.argv[2:]),south_gate_test=True,academy_test=True)
    elif len(sys.argv)==6 and sys.argv[1]=="--mesagoza-south-only":
        run(*(Path(arg) for arg in sys.argv[2:]),south_gate_test=True)
    elif len(sys.argv)==6 and sys.argv[1] in ("--los-platos","--los-platos-with-nurse"):
        run(*(Path(arg) for arg in sys.argv[2:]),road_test=True,nurse_test=sys.argv[1]=="--los-platos-with-nurse")
    else:
        run(*(Path(arg) for arg in sys.argv[1:]))
