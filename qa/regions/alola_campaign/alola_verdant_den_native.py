"""Join real Verdant and Recon to Hala in the same native save-free session."""
from collections import deque
import struct
import zlib
import json
import os
from pathlib import Path
import secrets
import shutil

from alola_home_native import boot, inject, require, sha, snap
from alola_verdant_walk_native import cavern_and_steps
from alola_route02_verdant_native import route_and_steps
from alola_trainers_school import map_bytes
from al00_baseline import LAB, ROOT, check
from server.ruby_marshal import RubyObject, loads
from stage import serialize

CASE="ALOLA_AL01BA_NATIVE_GATED_ROUTE03_OK"
BASE="ALOLA_AL01G_STOCK_BASELINE_OK"
MEADOW="ALOLA_AL01BO_NATIVE_VERDANT_TO_MEADOW_OK"
SEAWARD="ALOLA_AL01BP_NATIVE_VERDANT_RECON_MEADOW_RETURN_OK"
HALA="ALOLA_AL01BQ_NATIVE_REAL_VERDANT_TO_HALA_OK"
REOPEN="ALOLA_AL01BR_NATIVE_MELEMELE_COLD_REOPEN_OK"
AUTO_REOPEN="ALOLA_AL01BS_NATIVE_MELEMELE_STEP_AUTOSAVE_OK"


def blank_probe_sprite(path):
    # App-owned transparent 4x4 spritesheet; no Kanto or Blue art is copied.
    def chunk(name, raw):
        return struct.pack(">I",len(raw))+name+raw+struct.pack(">I",zlib.crc32(name+raw))
    dims=32
    png=b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">2I5B",dims,dims,8,6,0,0,0))
    png+=chunk(b"IDAT",zlib.compress(bytes(dims*(1+dims*4))))+chunk(b"IEND",b"")
    with path.open("xb") as f:
        f.write(png)


def blank_map(size, valid_database_slot):
    w,h=size
    zero=[0]*(w*h)
    return map_bytes({"size":size}, (zero,zero,zero), valid_database_slot)


def meadow_candidate(game,frlg,r3,walls3,outside,ledger):
    import alola_melemele_meadow as meadow
    from alola_trainers_school import audit_palette
    row=next(x for x in ledger["maps"] if x["id"]==6036)
    require(row["key"]=="alola:usum:melemele_meadow" and row["state"]=="reference_only",
            "Meadow reference was replaced")
    plan=meadow.load_plan()
    layers,walls,_=meadow.geometry(plan)
    require(plan["anchors"]["route3_approach"]==[40,14] and (41,14) in walls,
            "Meadow reciprocal threshold no longer sealed")
    meadow.exact(frlg,plan,layers,walls)
    slots=loads((game/"Data/Tilesets.rxdata").read_bytes())
    audit_palette(game,slots,outside,plan,layers,walls)
    directions=((6,1,0),(8,0,-1),(4,-1,0),(2,0,1))
    dry=r3.ground_paths()-walls3
    dry={p for p in dry if not (12<=p[0]<=27 and 21<=p[1]<=23)}
    def between(origin,goal):
        q,prev=deque([origin]),{origin:None}
        while q and goal not in prev:
            x,y=q.popleft()
            for d,dx,dy in directions:
                nxt=x+dx,y+dy
                if nxt in dry and nxt not in prev:
                    prev[nxt]=((x,y),d)
                    q.append(nxt)
        require(goal in prev,"missing dry route 3 waypoint")
        out=[]
        while goal!=origin:
            before,d=prev[goal]
            out.append((d,*goal))
            goal=before
        return out[::-1]
    steps=between((9,14),(19,7))+between((19,7),(32,14))+between((32,14),(35,2))
    require(len(steps)==52 and len({step[1:] for step in steps})==52 and (35,0) in walls3 and
            (35,1) not in walls3,"certified northern flank or threshold changed")
    steps.append((8,35,1))
    with (game/"Data/alola-verdant-meadow-itinerary.csv").open("x",encoding="ascii") as f:
        f.writelines(",".join(map(str,row))+"\n" for row in steps)
    return meadow.map_bytes(plan,layers,outside)


def stage_seaward_source(game):
    from alola_route03_chain_bridge_native import stage_recon_moves,stage_ride_pager
    # Only these isolated PBS records change; no unrelated campaign data is written.
    stage_recon_moves(game)
    stage_ride_pager(game)
    for name in ("alola_verdant_seaward_native.rb","alola_seaward_recon_contact_native.rb",
                 "alola_seaward_recon_battle_native.rb","alola_verdant_hala_joined_native.rb",
                 "alola_meadow_nebby_return_native.rb","alola_route03_hau_native.rb",
                 "alola_route03_kukui_native.rb","alola_hala_iki_trial_native.rb",
                 "alola_hala_reward_set_native.rb","alola_tauros_charge_native.rb"):
        shutil.copy2(Path(__file__).with_name(name),game/"Data"/name)
    blank_probe_sprite(game/"Graphics/Characters/AlolaNeutralReconQA.png")
    from hashlib import sha1
    for category,name,digest in (
        ("Characters","NPC_USUM_Hau.png","2b75a16b324c7c8b71e94c412dad19d780407381"),
        ("Trainers","ALOLAN_USUM_HAU.png","a0f2c19bef92e3d910dce4d18ea0640d123beb2e"),
        ("Characters","NPC_FRLG_Gentleman.png","589032fc7fe0f664b5bd376162591afb16b71795"),
    ):
        art=(game/"Graphics"/category/name).read_bytes()
        require(sha1(f"blob {len(art)}\0".encode("ascii")+art).hexdigest()==digest,
                "existing Kanto fallback or native Hau sprite was replaced")


def seaward_shape_and_steps(game):
    from alola_route03_chain_bridge_native import seaward_legs,bytes_for
    from alola_route03_native_admission import itinerary
    from alola_seaward_native_admission import admit, CAVE
    from build_johto_events import EVENT_CLASSES
    pair,report=admit(game)
    require(CAVE==6037 and report["checked_actions"]==2 and report["lower_cave_open"] is False,
            "wrong exact Seaward source pair")
    sealed=loads(pair[CAVE])
    events=sealed.attrs["@events"]
    require(set(events)=={901},"Seaward original geometry must have only the known return control")
    events.clear()
    data=game/"Data"
    for key,rows in zip(("out","back"),seaward_legs()):
        with (data/f"alola-verdant-seaward-{key}.csv").open("xb") as f:
            f.write(bytes_for(rows))
    meadow=json.loads(itinerary())
    with (data/"alola-verdant-meadow-controls.txt").open("x",encoding="ascii") as f:
        f.writelines(f"{key}={d}\n" for key,d in sorted(meadow.items()))
    return serialize(sealed,EVENT_CLASSES)


def joined_town_and_route(game,frlg):
    from alola_outskirts_walk_native import route_and_steps
    import alola_iki_stage as iki
    import alola_route03_route01_south_source as bridge
    layout=ROOT/"alola-layout-reference/qa/mapid_lab"
    route3=ROOT/"pinned-route03/qa/mapid_lab"
    _,legs=bridge.prepare(layout,route3,LAB/"extended_registry.json")
    require(legs[6010]==[(4,x,1) for x in range(15,6,-1)],"high ledge path changed")
    route,_=route_and_steps(game,frlg)
    doc=json.loads((route3/"alola_iki_layout.json").read_text(encoding="utf8"))
    require(doc["id"]==6000 and doc["south"]==[14,25] and doc["ceremonial_platform"]==[14,9],
            "Iki source approach changed")
    layers,walls=iki.cells(doc)
    require(not (walls & {(14,y) for y in range(9,26)}) and {(14,26),(14,0)}<=walls,
            "Iki plaza or Mahalo cap changed")
    data=game/"Data"
    slot=loads((data/"Map276.rxdata").read_bytes()).attrs["@tileset_id"]
    sheet=loads((data/"Tilesets.rxdata").read_bytes())[slot]
    art=sheet.attrs["@tileset_name"].decode("ascii")
    iki.audit_slots(sheet,(game/"Graphics/Tilesets"/(art+".png")).read_bytes(),layers,walls,doc)
    return route,bridge.school.map_bytes(doc,layers,slot)


def main():
    require(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and
            os.getenv("RUNNER_ENVIRONMENT")=="github-hosted" and
            os.getenv("GITHUB_REPOSITORY")=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
            os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-alola-campaign-unified",
            "runner/branch only; no personal data")
    read_json=lambda p:json.loads(p.read_text(encoding="utf8"))
    check(read_json(LAB/"alola_lab_candidate.json"),read_json(LAB/"extended_registry.json"))
    runner=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    legacy=(ROOT/"alola-native-harness").resolve(strict=True)
    require(legacy.parent==ROOT,"bad checkout")
    game=runner/"blue-alola-verdant-den-runtime"
    profile=runner/"blue-alola-verdant-den-profile"
    original=legacy/".blue-work/kanto-mapid-reindexed-178"
    frlg=(legacy/".blue-work/frlg-source/Essentials FRLG").resolve(strict=True)
    require(frlg.is_relative_to(legacy),"unexpected FRLG path")
    receipt=runner/"blue-alola-verdant-den.json"
    require(not game.exists() and not profile.exists() and not receipt.exists(),"scratch already used")
    original_data=original/"Data"
    original_hash=snap(original_data)
    protected={n:sha(original_data/n) for n in ("MapInfos.rxdata","Tilesets.rxdata","Scripts.rxdata")}
    require(len(original_hash)==385,"Kanto-staged baseline mismatch")
    start=loads((original_data/"System.rxdata").read_bytes()).attrs["@start_map_id"]
    start_map=loads((original_data/f"Map{start:03}.rxdata").read_bytes())
    slot=start_map.attrs["@tileset_id"] # valid metadata pointer only; no tiles from it are placed
    require(type(start) is int and start in loads((original_data/"MapInfos.rxdata").read_bytes()),
            "Decades start map is not indexed")
    shutil.copytree(original,game)
    data=game/"Data"
    require(snap(data)==original_hash,"initial staged copy differs")
    for d in ("appdata","local","home","saves"):
        (profile/d).mkdir(parents=True)
    for renderer in ("opengl32.dll","libglapi.dll","libgallium_wgl.dll"):
        src=runner/"blue-alola-home6027-mesa/x64"/renderer
        if src.is_file():
            shutil.copy2(src,game/renderer)
    require((game/"opengl32.dll").is_file(),"no checked Windows renderer")
    shutil.copy2(Path(__file__).with_suffix(".rb"),data/"alola_home_native.rb")
    shutil.copy2(Path(__file__).with_name("alola_melemele_save_native.rb"),data/"alola_melemele_save_native.rb")
    shutil.copy2(legacy/"qa/mapid_lab/alola_seam_iki_diagnose.rb",data/"alola_seam_iki_diagnose.rb")
    blank_probe_sprite(game/"Graphics/Characters/AlolaNeutralQASprite.png")
    stage_seaward_source(game)
    for name in ("alola_starter_native.rb","alola_starter_logic_native.rb","alola_starter_delivery.rb",
                 "alola_starter_transaction.rb","alola_starter_event.rb"):
        shutil.copy2(Path(__file__).with_name(name),data/name)
    contract = read_json(Path(__file__).with_name("alola_verdant_source_contract.json"))
    require(contract["reference_id"] == 6032 and contract["active"] is False,
            "unexpected Verdant activation")
    shutil.copy2(Path(__file__).with_name("alola_verdant_source_contract.json"),
                 data/"alola_verdant_source_contract.json")
    # Change only the verified wild-team initializer in the disposable copy.
    journey = Path("Plugins/ZZZZ Blue Story and Presentation/Journey.rb")
    source = (original/journey).read_bytes().replace(b"\r\n", b"\n")
    local = game/journey
    require(local.read_bytes().replace(b"\r\n", b"\n") == source,
            "stock Journey scaler differs")
    old_guard = (b"  module WildTeams\n    def initialize(*args)\n"
                 b"      if BlueCampaign.active? && (args[4].nil? || Array(args[4]).empty?)\n")
    new_guard = (b"  module WildTeams\n    def initialize(*args)\n"
                 b"      if BlueCampaign.active? && (args[4].nil? || Array(args[4]).empty?) &&\n"
                 b"          !(defined?(AlolaVerdantDenProbe) && AlolaVerdantDenProbe.keep_fixed_den?(self,args))\n")
    require(source.count(old_guard) == 1, "pinned Journey WildTeams anchor changed")
    local.write_bytes(source.replace(old_guard, new_guard, 1))
    def once(source, needle, replacement):
        require(source.count(needle)==1, "pinned grunt scaler anchor changed")
        return source.replace(needle, replacement, 1)
    for layer,file in (("campaign","Campaign.rb"),("story","Story.rb")):
        path = Path("Plugins/ZZZZ Blue Story and Presentation")/file
        src = (original/path).read_bytes().replace(b"\r\n", b"\n")
        local = game/path
        require(local.read_bytes().replace(b"\r\n", b"\n")==src,"stock grunt scaler differs")
        first = b"  module Teams\n    def initialize(*args)\n"
        hook = ("      fixed_alola_verdant=defined?(AlolaVerdantDenProbe) && "
                "AlolaVerdantDenProbe.keep_fixed_grunt?(:"+layer+",self,args)\n").encode("ascii")
        src = once(src, first, first+hook)
        if layer=="campaign":
            src = once(src,b"      if BlueCampaign.active? && args[4] && !Array(args[4]).empty?\n",
                       b"      if !fixed_alola_verdant && BlueCampaign.active? && args[4] && !Array(args[4]).empty?\n")
            src = once(src,b"      BlueTrainerMoves.apply(self) if BlueCampaign.active? && trainerBattle?\n",
                       b"      BlueTrainerMoves.apply(self) if !fixed_alola_verdant && BlueCampaign.active? && trainerBattle?\n")
        else:
            src = once(src,b"        if @blue_story_cap\n",
                       b"        if @blue_story_cap && !fixed_alola_verdant\n")
        local.write_bytes(src)
    scripts=data/"Scripts.rxdata"
    scripts.write_bytes(inject(scripts.read_bytes()))
    nonce=secrets.token_hex(12)
    save_mode=os.getenv("BLUE_ALOLA_MELEMELE_SAVE","0")
    require(save_mode in ("0","1","auto"),"unknown save QA mode")
    save_check=save_mode!="0"
    cold_marker=AUTO_REOPEN if save_mode=="auto" else REOPEN
    env={k:v for k,v in os.environ.items() if not any(w in k.upper() for w in ("TOKEN","SECRET"))}
    env.update(APPDATA=str(profile/"appdata"),LOCALAPPDATA=str(profile/"local"),USERPROFILE=str(profile/"home"),
               BLUE_ALOLA_HOME6027_PROFILE=str(profile),BLUE_ALOLA_HOME6027_NONCE=nonce,
               BLUE_ALOLA_STOCK_MAP=str(start),GALLIUM_DRIVER="llvmpipe",ALSOFT_DRIVERS="null")
    boot(game,profile,"baseline",f"{nonce},{BASE},{start}",env,2)
    stock=snap(data)
    infos=data/"MapInfos.rxdata"
    old=loads(infos.read_bytes())
    original_palette=sha(data/"Tilesets.rxdata")
    require(set(stock)==set(original_hash) and len(old)==385 and
            not ({6000,6001,6010,6011,6012,6027,6030,6032,6036,6037}&set(old)),
            "an existing map owner would be replaced")
    ledger=read_json(LAB/"alola_lab_candidate.json")
    refs={row["id"]:row for row in ledger["maps"]}
    require(refs[6032]["key"]=="alola:usum:verdant_cavern" and
            refs[6032]["state"]=="reference_only","Verdant reference changed")
    route, route_rows = route_and_steps(game,frlg)
    require(sum(row[0] for row in route_rows)==116 and len(route_rows)==118,
            "Route 2 itinerary differs from its native receipt")
    (data/"alola-route02-verdant.txt").write_text(
        "".join(",".join(map(str,row))+"\n" for row in route_rows),encoding="ascii")
    from alola_route02_route03_boundary import ENDS, r3
    require(ENDS[6012]["approach"]==[1,14] and ENDS[6011]["approach"]==[22,1],
            "reviewed Route 3 seam differs")
    plan3=r3.load_plan()
    layers3,walls3,_=r3.geometry(plan3)
    r3.exact(frlg,plan3,layers3,walls3)
    outside=loads((data/"Map276.rxdata").read_bytes()).attrs["@tileset_id"]
    r3.audit_palette(game,loads((data/"Tilesets.rxdata").read_bytes()),outside,plan3,layers3,walls3)
    route3=r3.map_bytes(plan3,layers3,outside)
    require(set((x,14) for x in range(1,10)).isdisjoint(walls3) and (0,14) in walls3,
            "Route 3 entry path or western cap changed")
    meadow=meadow_candidate(game,frlg,r3,walls3,outside,ledger)
    seaward=seaward_shape_and_steps(game)
    # Keep the proved south-to-cave leg; from the cave return to the distinct
    # northern checkpoint (not back to the southern start).
    negatives=[i for i,row in enumerate(route_rows) if row[0]==0]
    a,b=negatives
    forward=route_rows[:b+1]
    between=route_rows[a+1:b]
    coords=[(22,1),*((row[2],row[3]) for row in between)]
    back=[(1,10-row[1],*coords[i]) for i,row in reversed(list(enumerate(between)))]
    through=forward+back
    route_steps=sum(row[0] for row in through)
    require(0<route_steps<116 and route_steps+174+8<300,"blocked route itinerary changed")
    (data/"alola-route02-verdant.txt").write_text(
        "".join(",".join(map(str,row))+"\n" for row in through),encoding="ascii")
    cave, anchors, legs = cavern_and_steps(game,frlg,segmented=True)
    roles = ("ilima_reward","first","second","grunt","final","totem","exit")
    require(len(legs)==len(roles) and len(anchors)==len(roles)+1,"broken landmarks")
    plan = []
    for role,anchor,steps in zip(roles,anchors[1:],legs):
        plan.append(",".join(map(str,("end",role,*anchor))))
        plan.extend(",".join(map(str,("step",direction,x,y))) for _,direction,x,y in steps)
    (data/"alola-verdant-physical.txt").write_text("\n".join(plan)+"\n",encoding="ascii")
    route1,iki=joined_town_and_route(game,frlg)
    payloads={6027:blank_map([22,16],slot),6000:iki,6010:route1,6011:route,6012:route3,6032:cave,6036:meadow,6037:seaward}
    index=dict(old)
    issued={}
    for offset,(mid,blob) in enumerate(sorted(payloads.items()),1):
        result=data/f"Map{mid:03}.rxdata"
        with result.open("xb") as out:
            out.write(blob)
        issued[result.name.casefold()]=sha(result)
        index[mid]=RubyObject("RPG::MapInfo",{"@name":f"[Alola QA] {mid}".encode("ascii"),
          "@parent_id":0,"@order":max(v.attrs["@order"] for v in old.values())+offset,
          "@expanded":False,"@scroll_x":0,"@scroll_y":0})
    infos.write_bytes(serialize(index))
    require(loads(infos.read_bytes())==index,"baseline MapInfos changed")
    cases = {}
    for edition in ("ULTRA_SUN","ULTRA_MOON"):
        side=edition.lower()
        phase=f"verdant_{side}"
        case=profile/phase
        for directory in ("appdata","local","home","saves"):
            (case/directory).mkdir(parents=True)
        local=dict(env,APPDATA=str(case/"appdata"),LOCALAPPDATA=str(case/"local"),
                   USERPROFILE=str(case/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(case),
                   # The reused Hala/Tauros witnesses write the Route 3 proof format.
                   BLUE_ALOLA_ROUTE03_NONCE=nonce,BLUE_ALOLA_VERDANT_EDITION=edition,
                   BLUE_ALOLA_MELEMELE_SAVE=save_mode)
        opponent=tuple(contract["variants"][edition]["den_first"])
        require(tuple(contract["variants"][edition]["den_second"])==opponent,
                "source roster differs between the first two dens")
        grunt=tuple(contract["team_skull"])
        final=tuple(contract["variants"][edition]["den_final"])
        totem=tuple(contract["variants"][edition]["totem"])
        ally=tuple(contract["variants"][edition]["ally"])
        proof=",".join(map(str,(nonce,CASE,edition,*opponent,*grunt,*final,*totem,*ally,5,5,1,1,2,174,route_steps,3,3,2,8,0)))
        try:
            boot(game,case,phase,proof,local,1,timeout=420)
        except RuntimeError:
            diagnostic_paths = (
                data/f"alola-verdant-{phase}.trace", data/"alola-home6027-error.txt",
                case/f"{phase}-0.log", game/"errorlog.txt", game/"Error.log")
            for diagnostic in diagnostic_paths:
                if diagnostic.is_file():
                    print(f"--- {diagnostic.name} ---", flush=True)
                    print(diagnostic.read_text(encoding="utf8",errors="replace")[-10000:], flush=True)
            raise
        require(len(list((case/"saves").iterdir()))==int(save_check),"unexpected disposable slot count")
        mark=(data/f"alola-verdant-meadow-{side}.txt").read_text(encoding="ascii")
        require(mark==",".join(map(str,(nonce,MEADOW,edition,53,1,1,1,6036,40,14,0))),
                "the native Verdant result did not reach Meadow")
        challenge="Dulse" if edition=="ULTRA_SUN" else "Soliera"
        mark=(data/f"alola-verdant-recon-{side}.txt").read_text(encoding="ascii")
        require(mark==",".join(map(str,(nonce,SEAWARD,edition,challenge,2,1,82,58,2,3,6036,40,14,0))),
                "native Recon defeat/retry or physical Meadow return not proved")
        starter="ROWLET" if edition=="ULTRA_SUN" else "LITTEN"
        mark=(data/f"alola-real-verdant-hala-{side}.txt").read_text(encoding="ascii")
        require(mark==",".join(map(str,(nonce,HALA,edition,starter,challenge,2,1,1,1,1,1,53,3,6000,14,9,0))),
                "actual Verdant did not reach native Hala, Tauros and rewards")
        print(f"{HALA} CASE {edition}", flush=True)
        if save_check:
            candidate,=tuple((case/"saves").iterdir())
            require(candidate.is_file() and not candidate.is_symlink(),"save is not a file")
            original_digest=sha(candidate)
            reopen=",".join(map(str,(nonce,cold_marker,edition,starter,6000,14,9,1,1,1)))
            boot(game,case,f"reopen_{side}",reopen,local,1,timeout=150)
            require(tuple((case/"saves").iterdir())==(candidate,) and sha(candidate)==original_digest,
                    "cold boot modified or duplicated the disposable save")
            print(f"{cold_marker} CASE {edition}", flush=True)
        cases[edition] = {"verified_opponent":opponent,"verified_grunt":grunt,"verified_final_den":final,
                          "verified_totem":totem,"verified_sos_ally":ally,
                          "battles":5,"denials":5,"native_cave_steps":174,"native_route_steps":route_steps,"native_warps":3,"blocked_probes":3,
                          "route3_refusals":2,"native_route3_steps":8,"native_sos_victories":1,
                          "native_normalium_granted":1,"prize_denials":2,"native_r03_to_meadow_steps":53,
                          "native_meadow_actions":1,"meadow_forged_refusals":1,
                          "recon_battles":2,"recon_wins":1,"recon_losses":1,"recon_duplicate_refusals":1,
                          "meadow_roundtrip_steps":82,"seaward_roundtrip_steps":58,"seaward_qa_actions":2,
                          "hau_battles":1,"hala_battles":2,"hala_win":True,
                          "native_normalium_and_fightinium":True,"native_ride_pager":True,
                          "native_tauros_charge":True,"post_meadow_walk_steps":53,
                          "post_meadow_native_actions":3}
    require(snap(data)=={**stock,**issued} and loads(infos.read_bytes())==index
            and sha(data/"Tilesets.rxdata")==original_palette and not any((profile/"saves").iterdir()),
            "maps, palette or baseline saves changed unexpectedly")
    require(snap(original_data)==original_hash and
            all(sha(original_data/k)==v for k,v in protected.items()),"original harness changed")
    receipt.write_text(json.dumps({"marker":HALA,"prior_seaward_marker":SEAWARD,"prior_meadow_marker":MEADOW,
        "prior_trial_marker":CASE,"native_battles":20,"native_sos_victories":2,"grunt_trainer_type_authentic":False,"cases":cases,
        "old_maps":len(stock),"preserved":True,"saves":len(cases) if save_check else 0,
        "cold_reopen_marker":cold_marker if save_check else None,"automatic_save_tested":save_mode=="auto","verdant_reference":6032,
        "terrain_tested":True,"native_qa_doors":9,"meadow_same_session":True,"meadow_auto_save_suspended":True,
        "meadow_live":False,"recon_replayed":True,"recon_witness_returned":True,"hala_verdant_fixture_replaced":True,
        "route_and_hala_same_process":True,"installed":False,"route_3_opened_in_qa":True,"route_3_live_access":False,"reward_granted":True,"reward_definition":"compiled"},
        sort_keys=True)+"\n",encoding="utf8")
    print(receipt.read_text(encoding="utf8"))
    print(HALA)
    if save_check:
        print(cold_marker)


if __name__=="__main__":
    main()
