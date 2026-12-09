"""Connect the actual Verdant victory through Route 3 to the Meadow landing."""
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
    shutil.copy2(legacy/"qa/mapid_lab/alola_seam_iki_diagnose.rb",data/"alola_seam_iki_diagnose.rb")
    blank_probe_sprite(game/"Graphics/Characters/AlolaNeutralQASprite.png")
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
    payloads={6027:blank_map([22,16],slot),6010:blank_map([34,29],slot),6011:route,6012:route3,6032:cave,6036:meadow}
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
                   BLUE_ALOLA_VERDANT_EDITION=edition)
        opponent=tuple(contract["variants"][edition]["den_first"])
        require(tuple(contract["variants"][edition]["den_second"])==opponent,
                "source roster differs between the first two dens")
        grunt=tuple(contract["team_skull"])
        final=tuple(contract["variants"][edition]["den_final"])
        totem=tuple(contract["variants"][edition]["totem"])
        ally=tuple(contract["variants"][edition]["ally"])
        proof=",".join(map(str,(nonce,CASE,edition,*opponent,*grunt,*final,*totem,*ally,5,5,1,1,2,174,route_steps,3,3,2,8,0)))
        try:
            boot(game,case,phase,proof,local,1)
        except RuntimeError:
            diagnostic_paths = (
                data/f"alola-verdant-{phase}.trace", data/"alola-home6027-error.txt",
                case/f"{phase}-0.log", game/"errorlog.txt", game/"Error.log")
            for diagnostic in diagnostic_paths:
                if diagnostic.is_file():
                    print(f"--- {diagnostic.name} ---", flush=True)
                    print(diagnostic.read_text(encoding="utf8",errors="replace")[-10000:], flush=True)
            raise
        require(not any((case/"saves").iterdir()),"Verdant den wrote a save")
        mark=(data/f"alola-verdant-meadow-{side}.txt").read_text(encoding="ascii")
        require(mark==",".join(map(str,(nonce,MEADOW,edition,53,1,1,1,6036,40,14,0))),
                "the native Verdant result did not reach Meadow")
        print(f"{CASE} CASE {edition}", flush=True)
        cases[edition] = {"verified_opponent":opponent,"verified_grunt":grunt,"verified_final_den":final,
                          "verified_totem":totem,"verified_sos_ally":ally,
                          "battles":5,"denials":5,"native_cave_steps":174,"native_route_steps":route_steps,"native_warps":3,"blocked_probes":3,
                          "route3_refusals":2,"native_route3_steps":8,"native_sos_victories":1,
                          "native_normalium_granted":1,"prize_denials":2,"native_r03_to_meadow_steps":53,
                          "native_meadow_actions":1,"meadow_forged_refusals":1}
    require(snap(data)=={**stock,**issued} and loads(infos.read_bytes())==index
            and sha(data/"Tilesets.rxdata")==original_palette and not any((profile/"saves").iterdir()),
            "maps, palette or baseline saves changed unexpectedly")
    require(snap(original_data)==original_hash and
            all(sha(original_data/k)==v for k,v in protected.items()),"original harness changed")
    receipt.write_text(json.dumps({"marker":MEADOW,"prior_trial_marker":CASE,"native_battles":10,"native_sos_victories":2,"grunt_trainer_type_authentic":False,"cases":cases,
        "old_maps":len(stock),"preserved":True,"saves":0,"verdant_reference":6032,
        "terrain_tested":True,"native_qa_doors":4,"meadow_same_session":True,"meadow_auto_save_suspended":True,
        "meadow_live":False,"recon_replayed":False,"hala_verdant_fixture_replaced":False,"route_3_opened_in_qa":True,"route_3_live_access":False,"reward_granted":True,"reward_definition":"compiled","installed":False},
        sort_keys=True)+"\n",encoding="utf8")
    print(receipt.read_text(encoding="utf8"))
    print(MEADOW)


if __name__=="__main__":
    main()
