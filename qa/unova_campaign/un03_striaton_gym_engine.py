"""Run stock Game.exe collision code for three unindexed gym specimens in scratch."""
from hashlib import sha256
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
from tempfile import TemporaryDirectory

from source_inventory import ROOT, require
from stage import serialize
from un01_rival_source import REVISION
from un03_striaton_dreamyard_passability import map_objects, palette, LOCAL_TILESET_SLOT
from un03_striaton_dreamyard_preview import preview as territory_preview
from un03_dreamyard_tree_draft import drafts as dreamyard_drafts
from un01_bianca_blue_fallback import draft as bianca_fallback_draft
from un03_striaton_circuit_specimen import build_circuit
from un03_striaton_gym_floorplan import ENTRY, HEIGHT, LEADER_TALK, WIDTH, tile_open, walk
from un03_striaton_gym_native_geometry import geometry_variant
from windows_boot import patch

MARKER="UNOVA_UN01_BIANCA_AUTHORIAL_PALETTE_FALLBACK_NATIVE_UNINDEXED_ONLY"


def write(path,raw):
    with path.open("xb") as out:
        out.write(raw)


def prove():
    require(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and
            os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-unova-campaign-unified" and
            os.getenv("GITHUB_REPOSITORY")=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
            Path(os.environ["GITHUB_WORKSPACE"]).resolve(strict=True)==ROOT,"hosted Unova QA only")
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    game=tmp/"blue-unova-gym-stock"
    mesa=tmp/"blue-unova-gym-mesa"
    rev=subprocess.check_output(["git","-C",str(game),"rev-parse","HEAD"],text=True,timeout=20).strip()
    require(rev==REVISION and game.resolve(strict=True)==game and not game.is_symlink(),"unverified engine")
    index=game/"Data/MapInfos.rxdata"
    before=sha256(index.read_bytes()).hexdigest()
    items=game/"Data/items.dat"
    before_items=sha256(items.read_bytes()).hexdigest()
    existing_maps=sorted(p.name for p in (game/"Data").glob("Map*.rxdata"))
    require(len(existing_maps)==208,"expected 207 original maps plus their index")
    png,_,tiles=palette()
    states=map_objects({str(n):geometry_variant(n) for n in range(3)},png)
    owned=game/"QA_UnovaGymSpecimen"
    owned.mkdir()
    registry=json.loads((ROOT/"site/public/data/regions.json").read_bytes())
    require(registry["regions"]["UNOVA"]["milestones"][0]=="TRIO","central Unova milestone changed")
    def ruby_text(value):
        if isinstance(value,str):
            return value.encode("utf-8")
        if isinstance(value,list):
            return [ruby_text(v) for v in value]
        if isinstance(value,dict):
            return {ruby_text(k):ruby_text(v) for k,v in value.items()}
        return value
    write(owned/"blue-region-source.dat",serialize(ruby_text(registry)))
    write(owned/"blue-regions-source.rb",(ROOT/"scripts/battle_polish/Regions.rb").read_bytes())
    nonce=secrets.token_hex(16)
    trainer_data=json.loads(Path(__file__).with_name("un03_bw1_exact_moves.json").read_bytes())
    require(trainer_data["version"]=="BW1_WHITE","wrong source edition")
    gym_rows=[row for row in trainer_data["rows"] if row["battle"]=="GYM_1"]
    require({(r["starter"],r["actor"],r["source_trainer_id"]) for r in gym_rows}==
            {("SNIVY","CHILI",11),("OSHAWOTT","CILAN",12),("TEPIG","CRESS",13)} and len(gym_rows)==3,
            "wrong authored gym variants")
    values=[[r["starter"].encode(),r["actor"].encode(),[v.encode() for v in r["trainer_items"]],
             [[m["species"].encode(),m["level"],[v.encode() for v in m["moves"]],m["held_item"]]
              for m in r["party"]]] for r in gym_rows]
    write(owned/"bw1-rosters.dat",serialize(values))
    circuit_files,circuit=build_circuit(png,tiles)
    for name,raw in circuit_files.items():
        write(owned/("circuit-"+name),raw)
    write(owned/"layout.dat",serialize({b"nonce":nonce.encode(),b"circuit":circuit,
          b"entry":list(ENTRY),b"leader":list(LEADER_TALK),
          b"states":[[tile_open((x,y),n) for y in range(HEIGHT) for x in range(WIDTH)] for n in range(3)]}))
    write(owned/"tiles.dat",serialize(tiles))
    from author_sinnoh_playable_j10 import build_rxdata
    write(owned/"bianca-blue-room.dat",build_rxdata({**bianca_fallback_draft(),"tileset_id":LOCAL_TILESET_SLOT},png))
    _,territory=territory_preview()
    for name,scene in dreamyard_drafts(territory).items():
        write(owned/f"dreamyard-stage-{name}.dat",build_rxdata({**scene,"tileset_id":LOCAL_TILESET_SLOT},png))
    for n in range(3):
        # Names are intentionally not loadable by indexed Game_Map#setup.
        from un03_striaton_dreamyard_passability import LOCAL_TILESET_SLOT
        from author_sinnoh_playable_j10 import build_rxdata
        raw=build_rxdata({**geometry_variant(n),"tileset_id":LOCAL_TILESET_SLOT},png)
        require(states[str(n)].attrs["@width"]==WIDTH,"state roundtrip changed dimensions")
        write(owned/f"curtain-{n}.dat",raw)
    for name in ("opengl32.dll","libglapi.dll","libgallium_wgl.dll"):
        src=mesa/"x64"/name
        if src.is_file():
            write(game/name,src.read_bytes())
    require((game/"opengl32.dll").is_file(),"verified headless renderer not available")
    scripts=game/"Data/Scripts.rxdata"
    original=scripts.read_bytes()
    scripts.write_bytes(patch(original,Path(__file__).with_name("un03_striaton_gym_engine.rb").read_bytes()))
    with TemporaryDirectory(dir=tmp,prefix="blue-unova-gym-proof-") as d:
        profile=Path(d)
        for rel in ("appdata","localappdata","saves"):
            (profile/rel).mkdir()
        env={k:v for k,v in os.environ.items() if not any(s in k.upper() for s in ("TOKEN","SECRET","PASSWORD"))}
        env.update(APPDATA=str(profile/"appdata"),LOCALAPPDATA=str(profile/"localappdata"),
                   USERPROFILE=str(profile),BLUE_UNOVA_NATIVE_GYM=str(profile),BLUE_UNOVA_NATIVE_NONCE=nonce,
                   GALLIUM_DRIVER="llvmpipe",ALSOFT_DRIVERS="null")
        with (profile/"engine.log").open("xb") as log:
            result=subprocess.run([str(game/"Game.exe")],cwd=game,env=env,stdin=subprocess.DEVNULL,
                                  stdout=log,stderr=subprocess.STDOUT,timeout=110,check=False)
        proof=profile/"collision.txt"
        if result.returncode or not proof.is_file():
            err=profile/"error.txt"
            detail=err.read_text(encoding="utf-8",errors="replace")[-5000:] if err.is_file() else ""
            raise RuntimeError("native gym proof failed: "+detail+(profile/"engine.log").read_text(errors="replace")[-1800:])
        expected=walk(ENTRY,LEADER_TALK,2)
        cells=sum(map(len,circuit[b"masks"].values()))
        legs=":".join(str(row[-1]) for row in circuit[b"legs"])
        home=circuit[b"home"]
        require(proof.read_text(encoding="ascii").strip()==f"{nonce},2139,none:none:{expected},0,{cells},{legs},{home},3,6,12,6,13,1:1:1,2:1/2:1/2:1,3,3,hm:badge:event:pokemon:allowed:pokemon:region:hm,6,6,WATER:GRASS,8:4:5:14:10:13:24,7,25:25:31,1,4,4,1" and
                not any((profile/"saves").iterdir()),"gym native collision receipt or save scope changed")
    require(sha256(index.read_bytes()).hexdigest()==before and
            sha256(items.read_bytes()).hexdigest()==before_items and
            sorted(p.name for p in (game/"Data").glob("Map*.rxdata"))==existing_maps,
            "source map index or installed geography changed")
    scripts.write_bytes(original)
    print(MARKER,json.dumps({"version":"BW1_WHITE","native_species_members":6,"native_exact_moves":12,
                             "trainer_variants":3,"native_bag":True,"contract_milestones":6,
                             "denied_paths":13,"item_quantities":[1,1,1],"scratch_key_items":2,
                             "stock_catalog_unchanged":True,"c_gear_network":False,"scratch_trainer_types":3,"battles_executed":6,
                             "results_by_leader":{"CHILI":[2,1],"CILAN":[2,1],"CRESS":[2,1]},
                             "regional_trio_claims_in_memory":3,"crystal_delta_per_trial":1,
                             "native_decades_badges_unchanged":True,"cut_guard_checks":24,
                             "cut_engine_compatibility_checked":True,"native_plate_order":["WATER","GRASS"],
                             "native_plate_leg_steps":[8,4,5,14,10,13,24],"plates_installed":False,"detached_native_script_commands":7,
                             "accepted_plate_transitions":2,"mounted_event_triggers":0,"leader_commands_rejected_at_exit":6,
                             "postbattle_native_exit_walks":6,"postbattle_exit_steps":24,"dreamyard_native_paths":[25,25,31],
                             "native_dreamyard_tree_mandatory":True,"fennel_exterior_only":True,"bianca_blue_fallback_walk":[4,4,1],
                             "fallback_uses_only_existing_blue_palette":True,"existing_4078_replaced":False,"native_tree_event_installed":False,"campaign_balance_used":False,
                             "gym_cells":2139,"circuit_cells":cells,"legs":[row[-1] for row in circuit[b"legs"]],
                             "southern_return_steps":home,"circuit_still_unmounted":True,
                             "gym_variants":3,"open_walk_steps":expected,
                             "allocated_map_ids":0,"map_events_mounted":0,"engine_collision_tested":True,
                             "native_campaign_tested":False,"personal_saves":0,"published":False},sort_keys=True),flush=True)


if __name__=="__main__":
    prove()
