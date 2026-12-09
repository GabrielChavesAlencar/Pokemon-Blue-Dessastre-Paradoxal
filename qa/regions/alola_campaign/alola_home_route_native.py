"""Exercise exactly the Map6027 <-> Map6010 physical seam in hosted Windows."""
from collections import deque
import hashlib
import subprocess
import sys
import importlib.util
import json
import os
from pathlib import Path
import secrets
import shutil

from alola_home_native import boot, inject, require, sha, snap, validate_palette
from alola_home_compile import compile_source
from alola_starter_logic_native import blank_probe_sprite
from alola_home_layout import PATH
from al00_baseline import LAB, ROOT, check
from server.ruby_marshal import RubyObject, loads
from stage import serialize

CASE="ALOLA_AL01F_HOME_ROUTE01_NATIVE_ROUNDTRIP_OK"
BASE="ALOLA_AL01F_STOCK_BASELINE_OK"
STARTER="ALOLA_AL01BW_NATIVE_HOME_NEBBY_HANDOFF_OK"


def pinned_module(path):
    spec=importlib.util.spec_from_file_location(f"_alola_pinned_{path.stem}",path)
    require(spec is not None and spec.loader is not None,"pinned AP03b not found")
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.HERE=path.parent
    return mod


def route_in(game, runner):
    route=pinned_module(ROOT/"alola-route-fixture/qa/mapid_lab/alola_route01_stage.py")
    doc,kanto=route.layout()
    layers,blocked,path=route.terrain(doc)
    route.verify(doc,layers,blocked,path)
    w,h=doc["size"]
    floor={(x,y) for x,y in ((31,24),(32,24),(7,1))
           if 0<x<w-1 and 0<y<h-1 and (x,y) not in blocked}
    require(doc["anchors"]["home_outskirts_approach"]==[32,24]
            and doc["anchors"]["starter_grass"]==[11,18]
            and doc["anchors"]["iki_stairs"]==[7,1]
            and {(31,24),(32,24),(7,1)}<=floor
            and {(33,24),(7,0)}<=blocked, "R01 historical landmarks differ")
    output=runner/"alola-home-route01-detached"
    route.assemble(game,output,doc,kanto,layers,blocked)
    return (output/"Data/Map6010.rxdata").read_bytes(), {
        (x,y) for y in range(1,h-1) for x in range(1,w-1)
        if (x,y) not in blocked and (x,y) not in {(11,18),(32,24),(7,1),(8,5)}
    }


def trace(start,end,walkable):
    require(start in walkable and end in walkable,"walk endpoints outside authored floor")
    parents={start:None}
    fifo=deque([start])
    while fifo and end not in parents:
        p=fifo.popleft()
        for d,dx,dy in ((2,0,1),(4,-1,0),(6,1,0),(8,0,-1)):
            q=(p[0]+dx,p[1]+dy)
            if q in walkable and q not in parents:
                parents[q]=(p,d)
                fifo.append(q)
    require(end in parents,"the authored waypoints do not connect")
    result=[]
    while end!=start:
        p,d=parents[end]
        result.append((d,*end))
        end=p
    return list(reversed(result))


def starter_rows(room,floor,data):
    indoor={(x,y) for y,line in enumerate(room["grid"]) for x,tile in enumerate(line)
            if tile=="." and (x,y)!=(11,14)}
    bed=tuple(room["anchor"]["bedroom_spawn"])
    exit_pt=tuple(room["anchor"]["bedroom_exit"])
    require(bed==(4,3) and exit_pt==(6,6),"house spawn or only bedroom exit changed")
    house=trace(bed,exit_pt,indoor)+trace(exit_pt,(11,13),indoor)
    ret=trace((11,13),exit_pt,indoor)+trace(exit_pt,bed,indoor)
    route=trace((31,24),(11,19),floor)
    to_hau=trace((11,19),(7,5),floor)
    entry=trace((7,5),(31,24),floor)
    legs={"house":house,"house_return":ret,"field":route,"to_hau":to_hau,"field_return":entry}
    for label,rows in legs.items():
        require(0<len(rows)<=100,"invalid physical itinerary length")
        (data/f"alola-home-start-{label}.csv").write_text(
            "".join(",".join(map(str,row))+"\n" for row in rows),encoding="ascii")
    return sum(map(len,legs.values()))


def iki_mahalo(game,runner,data):
    pinned=ROOT/"alola-route-fixture/qa/mapid_lab"
    # The branch can already have loaded its own Iki module through another
    # builder. Mahalo imports HERE from Iki, so bind the exact pinned pair.
    iki=pinned_module(pinned/"alola_iki_stage.py")
    prior_iki=sys.modules.get("alola_iki_stage")
    sys.modules["alola_iki_stage"]=iki
    try:
        mahalo=pinned_module(pinned/"alola_mahalo_stage.py")
        village,donor=iki.plans()
        mountain,donor2=mahalo.load_plan()
        require(donor==donor2==276 and village["south"]==[14,25] and village["north"]==[14,1],
                "the approved palette or Iki approaches changed")
        _,walls=iki.cells(village)
        require(not walls & {(14,y) for y in range(1,26)} and {(14,0),(14,26)}<=walls,
                "Iki stairs or perimeter changed")
        layers,blocked,tread=mahalo.draw(mountain)
        mahalo.verify(mountain,layers,blocked,tread)
        require(mountain["anchors"]["iki_approach"]==[18,29] and
                mountain["anchors"]["plank_bridge_approach"]==[13,1],
                "Mahalo approach changed or an unowned bridge opened")
        anchors=[(18,28),(10,22),(10,16),(11,14),(16,13),(16,9),(13,1)]
        dry=tread-{(18,29)}
        require({(11,13),(11,14),(10,14),(9,14),(9,15),(12,14),(13,14),(13,15),(14,14),(15,14)}<=dry,
                "the provisional Lillie stage is outside the proved Mahalo tread")
        pairs=list(zip(anchors,anchors[1:]))
        lillie_at=tuple(mountain["anchors"]["lillie_approach"])
        require(lillie_at==(11,14) and lillie_at in anchors[1:-1],"Lillie staging anchor changed")
        split=anchors.index(lillie_at)
        lillie=sum((trace(x,y,dry) for x,y in pairs[:split]),[])
        out=sum((trace(x,y,dry) for x,y in pairs[split:]),[])
        require(lillie[-1][1:]==lillie_at and out[-1][1:]==anchors[-1],
                "the two Mahalo legs do not reach their authored landmarks")
        back=sum((trace(y,x,dry) for x,y in reversed(pairs)),[])
        for title,rows in (("mahalo_lillie",lillie),("mahalo_out",out),("mahalo_back",back)):
            require(0<len(rows)<=100,"invalid Mahalo itinerary")
            (data/f"alola-home-start-{title}.csv").write_text(
                "".join(",".join(map(str,row))+"\n" for row in rows),encoding="ascii")
        out_iki=runner/"blue-alola-home-iki-detached"
        out_mahalo=runner/"blue-alola-home-mahalo-detached"
        iki.build(game,out_iki,village,donor)
        mahalo.export_overlay(game,out_mahalo,mountain,donor,layers,blocked)
        return {6000:(out_iki/"Data/Map6000.rxdata").read_bytes(),
                6028:(out_mahalo/"Data/Map6028.rxdata").read_bytes()},len(lillie)+len(out)+len(back)
    finally:
        if prior_iki is None:
            sys.modules.pop("alola_iki_stage",None)
        else:
            sys.modules["alola_iki_stage"]=prior_iki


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
    source=(legacy/".blue-work/frlg-source/Essentials FRLG").resolve(strict=True)
    require(legacy.parent==ROOT and source.is_relative_to(legacy),"bad checkout/source")
    game=runner/"blue-alola-home-r01-runtime"
    profile=runner/"blue-alola-home-r01-profile"
    original=legacy/".blue-work/kanto-mapid-reindexed-178"
    receipt=runner/"blue-alola-home-r01-native.json"
    require(not game.exists() and not profile.exists() and not receipt.exists(),"scratch already used")
    original_data=original/"Data"
    original_hash=snap(original_data)
    protected={n:sha(original_data/n) for n in ("MapInfos.rxdata","Tilesets.rxdata","Scripts.rxdata")}
    require(len(original_hash)==385 and "map278.rxdata" in original_hash,"baseline mismatch")
    shutil.copytree(original,game)
    data=game/"Data"
    for d in ("appdata","local","home","saves"):
        (profile/d).mkdir(parents=True)
    for renderer in ("opengl32.dll","libglapi.dll","libgallium_wgl.dll"):
        src=runner/"blue-alola-home6027-mesa/x64"/renderer
        if src.is_file():
            shutil.copy2(src,game/renderer)
    require((game/"opengl32.dll").is_file(),"no checked Windows renderer")
    shutil.copy2(Path(__file__).with_suffix(".rb"),data/"alola_home_native.rb")
    shutil.copy2(legacy/"qa/mapid_lab/alola_seam_iki_diagnose.rb",data/"alola_seam_iki_diagnose.rb")
    for rel,n,want in [
        ("Graphics/Characters/NPC_USUM_Hau.png",7731,"2b75a16b324c7c8b71e94c412dad19d780407381"),
        ("Graphics/Trainers/ALOLAN_USUM_HAU.png",2419,"a0f2c19bef92e3d910dce4d18ea0640d123beb2e")
    ]:
        raw=(game/rel).read_bytes()
        content=hashlib.sha1(f"blob {len(raw)}\0".encode("ascii")+raw).hexdigest()
        require(len(raw)==n and content==want,"stock Hau sprite identity changed")
    blank_probe_sprite(game/"Graphics/Characters/AlolaNeutralQASprite.png")
    for name in ("alola_starter_native.rb","alola_starter_logic_native.rb","alola_starter_delivery.rb",
                 "alola_starter_transaction.rb","alola_starter_event.rb","alola_first_hau_gate.rb","alola_first_hau_native.rb",
                 "alola_nebby_handoff_native.rb","alola_nebby_rescue.rb"):
        shutil.copy2(Path(__file__).with_name(name),data/name)
    ap06=(ROOT/"alola-route-fixture/qa/mapid_lab").resolve(strict=True)
    shutil.copy2(ap06/"alola_hau_scaler_exemption.rb",data/"alola_hau_scaler_exemption.rb")
    for role,file in (("campaign","Campaign.rb"),("story","Story.rb")):
        rel=Path("Plugins/ZZZZ Blue Story and Presentation")/file
        scaler_bytes=(original/rel).read_bytes().replace(b"\r\n",b"\n")
        local=game/rel
        require(local.read_bytes().replace(b"\r\n",b"\n")==scaler_bytes,"baseline scaler differs")
        call=f'STDOUT.binmode; STDOUT.write AlolaHauScalerSourceProbe.preview(:{role},STDIN.binmode.read)'
        t=subprocess.run(["ruby","-r",str(ap06/"alola_hau_scaler_source_probe.rb"),"-e",call],
                         input=scaler_bytes,capture_output=True)
        require(t.returncode==0 and len(t.stdout)>len(scaler_bytes),
                "pinned AP06 scaler adapter did not match: "+t.stderr.decode("utf8","replace")[-2000:])
        local.write_bytes(t.stdout)
    # Change only the verified wild-team initializer in the disposable copy.
    journey = Path("Plugins/ZZZZ Blue Story and Presentation/Journey.rb")
    wild_source = (original/journey).read_bytes().replace(b"\r\n", b"\n")
    local = game/journey
    require(local.read_bytes().replace(b"\r\n", b"\n") == wild_source,
            "stock Journey scaler differs")
    old_guard = (b"  module WildTeams\n    def initialize(*args)\n"
                 b"      if BlueCampaign.active? && (args[4].nil? || Array(args[4]).empty?)\n")
    new_guard = (b"  module WildTeams\n    def initialize(*args)\n"
                 b"      if BlueCampaign.active? && (args[4].nil? || Array(args[4]).empty?) &&\n"
                 b"          !(defined?(AlolaNebbyBattleProbe) && AlolaNebbyBattleProbe.keep_fixed_spearow?(self,args))\n")
    require(wild_source.count(old_guard) == 1, "pinned Journey WildTeams anchor changed")
    local.write_bytes(wild_source.replace(old_guard, new_guard, 1))
    scripts=data/"Scripts.rxdata"
    scripts.write_bytes(inject(scripts.read_bytes()))
    nonce=secrets.token_hex(12)
    env={k:v for k,v in os.environ.items() if not any(w in k.upper() for w in ("TOKEN","SECRET"))}
    env.update(APPDATA=str(profile/"appdata"),LOCALAPPDATA=str(profile/"local"),USERPROFILE=str(profile/"home"),
               BLUE_ALOLA_HOME6027_PROFILE=str(profile),BLUE_ALOLA_HOME6027_NONCE=nonce,
               BLUE_ALOLA_STOCK_MAP="278",BLUE_ALOLA_JOINED_NEBBY="1",GALLIUM_DRIVER="llvmpipe",ALSOFT_DRIVERS="null")
    boot(game,profile,"baseline",f"{nonce},{BASE},278",env,2)
    stock=snap(data)
    infos=data/"MapInfos.rxdata"
    old=loads(infos.read_bytes())
    original_palette=sha(data/"Tilesets.rxdata")
    require(set(stock)==set(original_hash) and len(old)==385 and not ({6000,6010,6027,6028,6029}&set(old)),
            "an existing owner would be replaced")
    room_doc=read_json(PATH)
    require(room_doc["anchor"]["front_door_approach"]==[11,14] and
            room_doc["grid"][13][11]=="." and room_doc["grid"][15][11]=="#", "home anchor mismatch")
    route,floor=route_in(game,runner)
    steps=starter_rows(room_doc,floor,data)
    payloads={6027:compile_source(source,room_doc,validate_palette(data,source),return_bytes=True),6010:route}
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
    boot(game,profile,"seam",f"{nonce},{CASE},6027,6010,2,3",env,1)
    portals,mahalo_steps=iki_mahalo(game,runner,data)
    for offset,(mid,blob) in enumerate(sorted(portals.items()),3):
        dest=data/f"Map{mid:03}.rxdata"
        with dest.open("xb") as handle:
            handle.write(blob)
        issued[dest.name.casefold()]=sha(dest)
        index[mid]=RubyObject("RPG::MapInfo",{"@name":f"[Alola QA] {mid}".encode("ascii"),
          "@parent_id":0,"@order":max(v.attrs["@order"] for v in old.values())+offset,
          "@expanded":False,"@scroll_x":0,"@scroll_y":0})
    infos.write_bytes(serialize(index))
    for species in ("ROWLET","LITTEN","POPPLIO"):
        for outcome in ("win","loss"):
            phase=f"home_starter_{species.lower()}_{outcome}"
            case=profile/phase
            for d in ("appdata","local","home","saves"):
                (case/d).mkdir(parents=True)
            local=dict(env,APPDATA=str(case/"appdata"),LOCALAPPDATA=str(case/"local"),
                       USERPROFILE=str(case/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(case),
                       BLUE_ALOLA_STARTER=species,BLUE_ALOLA_HAU_TARGET=outcome)
            walked=steps+58+(mahalo_steps if outcome=="win" else 0)
            crossings=6 if outcome=="win" else 4
            proof=",".join(map(str,(nonce,STARTER,species,outcome,walked,crossings,6027,4,3,0)))
            boot(game,case,phase,proof,local,1,timeout=240)
            nebby=data/f"alola-nebby-handoff-{phase}.txt"
            if outcome=="win":
                fields=nebby.read_text(encoding="ascii").split(",")
                expected=f"{nonce},ALOLA_AL01AN_NATIVE_NEBBY_STONE_AND_HANDOFF_OK,1,4,KEENEYE,LEER,PURSUIT,6,3,1,1"
                require(fields[:-1]==expected.split(",") and fields[-1] in ("compiled","memory_fixture"),
                        "Spearow, rescue, unique stone or Iki handoff receipt did not match")
            else:
                require(not nebby.exists(),"Iki-only control produced a Nebby reward")
            require(not any((case/"saves").iterdir()),"the first Hau round trip wrote a save")
            print(f"{STARTER} CASE {species} {outcome}",flush=True)
    require(snap(data)=={**stock,**issued} and loads(infos.read_bytes())==index
            and sha(data/"Tilesets.rxdata")==original_palette and not any((profile/"saves").iterdir()),
            "maps, palette or saves changed unexpectedly after native test")
    require(snap(original_data)==original_hash and
            all(sha(original_data/k)==v for k,v in protected.items()),"original harness changed")
    receipt.write_text(json.dumps({"marker":CASE,"native_warps":2,"caps":3,"old_maps":len(stock),
        "preserved":True,"save_files":0,"event_persisted":False,"installed":False,
        "starter_event_tested":True,"starter_marker":STARTER,"native_steps_per_starter":steps,
        "starters":["ROWLET","LITTEN","POPPLIO"],"physical_start":True,"first_hau_battles":6,"iki_cases":6,"mahalo_winner_cases":3,
        "mahalo_native_steps":mahalo_steps,"plank_bridge_open":False,
        "native_nebby_rescues":3,"native_iki_handoffs":3,"permanent_stone_catalog_changed":False},sort_keys=True)+"\n",encoding="utf8")
    print(receipt.read_text(encoding="utf8"))
    print(CASE)
    print(STARTER)


if __name__=="__main__":
    main()
