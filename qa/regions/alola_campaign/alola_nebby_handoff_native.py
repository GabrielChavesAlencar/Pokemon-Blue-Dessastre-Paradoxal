"""Observe Nebby rescue, native key item delivery and the return report in scratch."""
import struct
import zlib
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess

from alola_home_native import boot, inject, require, sha, snap
from alola_trainers_school import map_bytes
from al00_baseline import LAB, ROOT, check
from server.ruby_marshal import RubyObject, loads
from stage import serialize

CASE="ALOLA_AL01AN_NEBBY_HANDOFF_WINDOWS_OK"
SPEAROW="ALOLA_AL01AN_NATIVE_NEBBY_STONE_AND_HANDOFF_OK"
BATTLE="ALOLA_AL01I_FIRST_HAU_NATIVE_OUTCOMES_OK"
TRANSIT="ALOLA_AL01K_OWNED_MAHALO_ROUNDTRIP_OK"
BASE="ALOLA_AL01G_STOCK_BASELINE_OK"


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
    game=runner/"blue-alola-nebby-handoff-runtime"
    profile=runner/"blue-alola-nebby-handoff-profile"
    original=legacy/"game"
    receipt=runner/"blue-alola-nebby-handoff.json"
    require(not game.exists() and not profile.exists() and not receipt.exists(),"scratch already used")
    original_data=original/"Data"
    original_hash=snap(original_data)
    protected={n:sha(original_data/n) for n in ("MapInfos.rxdata","Tilesets.rxdata","Scripts.rxdata")}
    require(len(original_hash)==207,"Decades-only baseline mismatch")
    start=loads((original_data/"System.rxdata").read_bytes()).attrs["@start_map_id"]
    start_map=loads((original_data/f"Map{start:03}.rxdata").read_bytes())
    slot=start_map.attrs["@tileset_id"] # valid metadata pointer only; no tiles from it are placed
    require(type(start) is int and start in loads((original_data/"MapInfos.rxdata").read_bytes()),
            "Decades start map is not indexed")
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
        import hashlib
        raw=(game/rel).read_bytes()
        content=hashlib.sha1(f"blob {len(raw)}\0".encode("ascii")+raw).hexdigest()
        require(len(raw)==n and content==want,"stock Hau sprite identity changed")
    blank_probe_sprite(game/"Graphics/Characters/AlolaNeutralQASprite.png")
    for name in ("alola_mahalo_transit_native.rb","alola_nebby_rescue.rb","alola_iki_transit_native.rb","alola_first_hau_native.rb","alola_starter_native.rb","alola_starter_logic_native.rb","alola_starter_delivery.rb",
                 "alola_starter_transaction.rb","alola_starter_event.rb","alola_first_hau_gate.rb"):
        shutil.copy2(Path(__file__).with_name(name),data/name)
    ap06=(ROOT/"alola-hau-fixture/qa/mapid_lab").resolve(strict=True)
    shutil.copy2(ap06/"alola_hau_scaler_exemption.rb",data/"alola_hau_scaler_exemption.rb")
    for role,file in (("campaign","Campaign.rb"),("story","Story.rb")):
        rel=Path("Plugins/ZZZZ Blue Story and Presentation")/file
        source=(original/rel).read_bytes().replace(b"\r\n",b"\n")
        local=game/rel
        require(local.read_bytes().replace(b"\r\n",b"\n")==source,"baseline scaler differs")
        call=f'STDOUT.binmode; STDOUT.write AlolaHauScalerSourceProbe.preview(:{role},STDIN.binmode.read)'
        t=subprocess.run(["ruby","-r",str(ap06/"alola_hau_scaler_source_probe.rb"),"-e",call],
                         input=source,capture_output=True)
        require(t.returncode==0 and len(t.stdout)>len(source),
                "pinned AP06 scaler adapter did not match: "+t.stderr.decode("utf8","replace")[-2000:])
        local.write_bytes(t.stdout)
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
                 b"          !(defined?(AlolaNebbyBattleProbe) && AlolaNebbyBattleProbe.keep_fixed_spearow?(self,args))\n")
    require(source.count(old_guard) == 1, "pinned Journey WildTeams anchor changed")
    local.write_bytes(source.replace(old_guard, new_guard, 1))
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
    require(set(stock)==set(original_hash) and len(old)==207 and not ({6000,6010,6027,6028,6029}&set(old)),
            "an existing owner would be replaced")
    ledger=read_json(LAB/"alola_lab_candidate.json")
    refs={row["id"]:row for row in ledger["maps"]}
    require(refs[6028]["key"]=="alola:usum:mahalo_trail" and refs[6028]["state"]=="reference_only"
            and all("plank_bridge" not in row["key"] for row in ledger["maps"]),
            "Mahalo is not the existing trail reference or bridge reservation changed")
    iki=read_json(ap06/"alola_iki_layout.json")
    trail=read_json(ap06/"alola_mahalo_layout.json")
    require(iki["size"]==[29,27] and iki["north"]==[14,1] and iki["south"]==[14,25]
            and iki["future_ports"]["north"]=="alola:usum:mahalo_trail"
            and trail["id"]==6028 and trail["size"]==[26,31]
            and trail["anchors"]["iki_approach"]==[18,29]
            and trail["anchors"]["plank_bridge_approach"]==[13,1]
            and all(not port["enabled"] for port in trail["ports"].values()),
            "AP04/AP06 reference coordinates changed")
    payloads={6027:blank_map([22,16],slot),6010:blank_map([34,29],slot),
              6000:blank_map(iki["size"],slot),6028:blank_map(trail["size"],slot)}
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
    checked={}
    for species in ("ROWLET",):
        checked[species]={}
        for outcome in ("win",):
            phase=f"hau_{species.lower()}_{outcome}"
            case=profile/phase
            for d in ("appdata","local","home","saves"):
                (case/d).mkdir(parents=True)
            local=dict(env,APPDATA=str(case/"appdata"),LOCALAPPDATA=str(case/"local"),
                       USERPROFILE=str(case/"home"),BLUE_ALOLA_HOME6027_PROFILE=str(case),
                       BLUE_ALOLA_STARTER=species,BLUE_ALOLA_HAU_TARGET=outcome)
            boot(game,case,phase,f"{nonce},{BATTLE},{species},{outcome}",local,1)
            seam_proof=data/f"alola-mahalo-transit-{phase}.txt"
            require(seam_proof.read_text(encoding="ascii")==
                    f"{nonce},{TRANSIT},{species},{outcome},4,1", "owned crossing/cold control missing")
            proof=data/f"alola-nebby-handoff-{phase}.txt"
            row=proof.read_text(encoding="ascii").split(",")
            require(row[:-1]==f"{nonce},{SPEAROW},1,4,KEENEYE,LEER,PURSUIT,6,3,1,1".split(",")
                    and row[-1] in {"compiled","memory_fixture"},"reward or Hala handoff missing")
            stone_origin=row[-1]
            require(not any((case/"saves").iterdir()),"battle case wrote a save")
            print(f"ALOLA_AL01AN_NATIVE_CASE_OK {species} {outcome}",flush=True)
            checked[species][outcome]=True
    require(snap(data)=={**stock,**issued} and loads(infos.read_bytes())==index
            and sha(data/"Tilesets.rxdata")==original_palette and not any((profile/"saves").iterdir()),
            "maps, palette or baseline saves changed unexpectedly")
    require(snap(original_data)==original_hash and
            all(sha(original_data/k)==v for k,v in protected.items()),"original harness changed")
    receipt.write_text(json.dumps({"marker":CASE,"cases":checked,"native_battles":2,"spearow_native_battles":1,"scratch_stone_granted":True,"scratch_stone_definition":stone_origin,"native_hala_handoff":1,"native_sequence_actions":6,"native_shake_commands":3,"neutral_choreography":True,"bridge_cutscene_installed":False,"cold_controls":1,"native_transfers":4,
        "old_maps":len(stock),"preserved":True,"saves":0,"iki_qa_returned":True,"mahalo_qa_returned":True,"bridge_active":False,"iki_published":False,
        "terrain_tested":False,"installed":False},sort_keys=True)+"\n",encoding="utf8")
    print(receipt.read_text(encoding="utf8"))
    print(CASE)


if __name__=="__main__":
    main()
