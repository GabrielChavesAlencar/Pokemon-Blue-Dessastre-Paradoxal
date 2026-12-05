"""Parked hosted Windows bootstrap for the exact A03l house round trip."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import zlib

import paldea_a03l_player_home_native_stage as home
import paldea_cabo_poco as cabo
import paldea_nemona_fight_native as precompile
from paldea_cabo_poco_native import KANTO_MARKER, PILOT_REPOSITORY, kanto_prepare_runner, prepare_kanto
from scripts.official_rules.prepare_restore import Marshal, RubyString, dump

INDEX = home.INDEX
TARGETS = {8000,8027}
PREPARE_PROFILE = precompile.PROFILE
WALK_PROFILE = home.PROFILE
RUNTIME = "paldea_a03l_player_home_native_boot.rb"
PROBE = "paldea_a03l_player_home_native.rb"
WALK = "paldea_a04_roundtrip_native.rb"
ERROR = "Data/blue-paldea-nemona-fight-error.txt"  # exact predecessor hook
PREPARE = b"MAPID_PALDEA_A03L_KANTO_ONLY_WITH_MUSEUM_WITNESS"
OLD_DISPATCH = '''      when "battle"
        load "Data/paldea_nemona_fight_native.rb"
        PaldeaNemonaFightNative.run'''
NEW_DISPATCH = '''      when "home"
        load "Data/paldea_a04_roundtrip_native.rb"
        load "Data/paldea_a03l_player_home_native.rb"
        load "Data/paldea_a03l_player_home_native_boot.rb"
        PaldeaA03lHomeBoot.run'''


def inject(raw, fixture=None):
    """Reuse the validated A04ab compiler witness hook without any battle."""
    if fixture:
        fixture.verify_stock(raw)
    injected=precompile.inject(raw,academy=home.academy)
    stream=Marshal(injected)
    rows=stream.read()
    main=[item for item in rows if item[1]==b"Main"]
    cabo.need(len(main)==1 and stream.i==len(injected),"invalid A04ab injected archive")
    src=zlib.decompress(main[0][2]).decode("utf8")
    cabo.need(src.count(OLD_DISPATCH)==1 and src.count('!File.exist?("Data/Map8012.rxdata")')==1
              and src.count("KANTO_ONLY_PRECOMPILE")==1 and NEW_DISPATCH not in src,
              "A04ab bootstrap changed; no read-only Paldea precompile")
    dispatch=fixture.DISPATCH if fixture else NEW_DISPATCH
    src=src.replace(OLD_DISPATCH,dispatch).replace(
        '!File.exist?("Data/Map8012.rxdata")',
        'ENV.fetch("BLUE_PALDEA_HOME_8027_QA","0")=="1" && !File.exist?("Data/Map8000.rxdata") && !File.exist?("Data/Map8027.rxdata")'
    ).replace("KANTO_ONLY_PRECOMPILE",PREPARE.decode("ascii"))
    cabo.need("PaldeaNemonaFightNative.run" not in src and src.count(dispatch)==1,
              "unexpected fight dispatch retained")
    main[0][2]=RubyString(zlib.compress(src.encode("utf8")))
    return b"\x04\x08"+dump(rows)


def names(data):
    return {f"Data/{p.name}" for p in data.iterdir() if re.fullmatch(r"Map\d+\.rxdata",p.name,re.I)}


def verify_witness(raw,nonce):
    want=[nonce,home.MARKER,"106","4","6","2 floors","no_owner_change","no_save"]
    cabo.need(raw.decode("ascii").replace("\r\n","\n")=="\n".join(want)+"\n",
              "missing exact fresh native home proof")
    return {"steps":106,"native_transfers":4,"cold_refusals":6,"floor_components":2,
            "owner_unchanged":True,"save_files_written":0}


def check_game(game,prior,mesa,out,fixture=None):
    runner=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    expected=(cabo.ROOT/".blue-work/kanto-mapid-reindexed-178").resolve(strict=True)
    game=game.resolve(strict=True)
    cabo.need(kanto_prepare_runner(allow_home=fixture is None,allow_first_mom=fixture is not None and not hasattr(fixture,"CLAVELL_MODE"),
                                allow_clavell=fixture is not None and hasattr(fixture,"CLAVELL_MODE") and not hasattr(fixture,"EQUIPMENT_MODE"),
                                allow_equipment=fixture is not None and hasattr(fixture,"EQUIPMENT_MODE")) and
              os.getenv("GITHUB_REF")== (fixture.BRANCH if fixture else home.BRANCH) and
              os.getenv("GITHUB_REPOSITORY")==PILOT_REPOSITORY and os.getenv("RUNNER_ENVIRONMENT")=="github-hosted" and
              game==expected and game.is_relative_to(cabo.ROOT) and out.resolve().parent==runner and
              prior.resolve(strict=True).parent==runner and mesa.resolve(strict=True).parent==runner and
              not game.is_symlink() and not os.path.lexists(out),"only the exact clean hosted home runner is allowed")
    return runner,game


def build_profile(runner,name):
    profile=runner/name
    profile.mkdir()
    for part in ("appdata","local","home","saves"):
        (profile/part).mkdir()
    return profile


def launch(game,profile,nonce,mode,witness,expected_parser,attempts,fixture=None):
    env={k:v for k,v in os.environ.items() if not any(n in k.upper() for n in ("TOKEN","SECRET"))}
    env.update(APPDATA=str(profile/"appdata"),LOCALAPPDATA=str(profile/"local"),USERPROFILE=str(profile/"home"),
        BLUE_PALDEA_A04N_NEMONA_FIGHT_PROFILE=str(profile),BLUE_PALDEA_A04N_NEMONA_FIGHT_NONCE=nonce,
        BLUE_PALDEA_A04N_NEMONA_FIGHT_MODE=mode,BLUE_PALDEA_A04AB_ACADEMY="1" if mode=="prepare" else "0",
        BLUE_PALDEA_HOME_8027_QA="1",GALLIUM_DRIVER="llvmpipe",ALSOFT_DRIVERS="null")
    if fixture and mode=="home":
        env.update(BLUE_PALDEA_HOME_PROLOGUE_QA="1",BLUE_PALDEA_A03P_FIRST_MOM="0",BLUE_PALDEA_A03Q_CLAVELL="0",
                   BLUE_PALDEA_A03R_EQUIPMENT="0")
        mode_key=("BLUE_PALDEA_A03R_EQUIPMENT" if hasattr(fixture,"EQUIPMENT_MODE") else
                  "BLUE_PALDEA_A03Q_CLAVELL" if hasattr(fixture,"CLAVELL_MODE") else "BLUE_PALDEA_A03P_FIRST_MOM")
        env[mode_key]="1"
    for i in range(1,attempts+1):
        with (profile/f"process-{mode}-{i}.txt").open("xb") as log:
            p=subprocess.Popen([str(game/"Game.exe")],cwd=game,stdin=subprocess.DEVNULL,
                               stdout=log,stderr=subprocess.STDOUT,env=env)
            try:
                status=p.wait(timeout=300)
            except subprocess.TimeoutExpired:
                p.kill()
                p.wait()
                status="timeout"
        if (game/ERROR).is_file():
            raise RuntimeError((game/ERROR).read_text(encoding="utf8",errors="replace")[-9000:])
        tail=(profile/f"process-{mode}-{i}.txt").read_text(encoding="utf8",errors="replace")[-7000:]
        cabo.need(status==0,f"Game.exe {mode} failed ({status}):\n{tail}")
        if witness.is_file():
            cabo.need(not witness.is_symlink(),"symlink witness refused")
            return expected_parser(witness.read_bytes(),nonce),i
        cabo.need(i<attempts,f"Game.exe {mode} did not emit a nonce-bound witness:\n{tail}")
    raise AssertionError("unreachable launcher state")


def ready(game,profile):
    cabo.need((game/"Data/PluginScripts.rxdata").is_file() and
              not (game/"Data/blue-compile-request.txt").exists() and
              not any((profile/"saves").iterdir()),"compiler or save fence failed")


def prepare_marker(raw,nonce):
    cabo.need(raw==nonce.encode("ascii")+b","+PREPARE,"wrong Kanto-only precompile witness")


def run(game,prior,mesa,receipt,fixture=None):
    runner,game=check_game(game,prior,mesa,receipt,fixture)
    original=cabo.json_read(prior)
    cabo.need(original["marker"]==KANTO_MARKER and original["installed_in_sandbox"]==178,
              "missing validated 178-map Kanto predecessor")
    data=game/"Data"
    read=lambda rel:cabo.read(game,rel)
    scripts=data/"Scripts.rxdata"
    runtime_files=fixture.RUNTIME_FILES if fixture else (RUNTIME,PROBE,WALK)
    probe_files=(home.academy.COMPILER_PROBE,*runtime_files)
    for rel in (ERROR,home.ROUTE,*(f"Data/{n}" for n in probe_files),*(f"Data/Map{n}.rxdata" for n in TARGETS)):
        cabo.need(not os.path.lexists(game/rel),"existing home fixture or occupied physical map path")
    hotfix=read(fixture.FRONT_ACTION_PLUGIN) if fixture else None
    if fixture:
        fixture.verify_front_hotfix(hotfix)
    before_museum=home.academy.before_compile(read,original)
    compiled_hook=inject(read("Data/Scripts.rxdata"),fixture)
    scripts.write_bytes(compiled_hook)
    shutil.copy2(Path(__file__).with_name(home.academy.COMPILER_PROBE),data/home.academy.COMPILER_PROBE)
    for n in ("opengl32.dll","libglapi.dll","libgallium_wgl.dll"):
        dll=mesa/"x64"/n
        if dll.is_file():
            shutil.copy2(dll,game/n)
    cabo.need((game/"opengl32.dll").is_file(),"verified Mesa renderer is missing")
    compiler=build_profile(runner,PREPARE_PROFILE)
    nonce=secrets.token_hex(12)
    _,builds=launch(game,compiler,nonce,"prepare",compiler/"prepare.txt",prepare_marker,2)
    ready(game,compiler)
    witness_path=compiler/home.academy.COMPILER_WITNESS
    compiler_bytes=(home.academy.witness_bytes(cabo.read(compiler,witness_path.name),nonce)
                    if os.path.lexists(witness_path) else None)
    compiled_maps=names(data)
    prior_index=cabo.loads(read(INDEX))
    cabo.need(len(compiled_maps)==385 and len(prior_index)==385 and
              compiled_maps=={f"Data/Map{n:03d}.rxdata" for n in prior_index},
              "385-map compiled baseline does not match index ownership")
    conn=cabo.loads(read("Data/map_connections.dat"))
    cabo.need(type(conn) is list and all(type(row) is list and len(row)>=4 and
              not (TARGETS & {row[0],row[3]}) for row in conn),"scratch already connects an uninstalled map")
    j=lambda n:cabo.json_read(cabo.HERE/n)
    files,proof=home.stage(read,j("extended_registry.json"),j("paldea_lab_candidate.json"),
                       j("paldea_cabo_poco_layout.json"),before_museum,compiler_bytes)
    if fixture:
        files=fixture.with_mom(read,files)
    overlay_index=cabo.loads(files[INDEX])
    cabo.need(set(files)=={INDEX,home.ROUTE,*[f"Data/Map{n}.rxdata" for n in TARGETS]} and
              (set(overlay_index)-set(prior_index))==TARGETS and
              all(overlay_index[n]==v for n,v in prior_index.items()),"overlay changed a predecessor MapInfo")
    _,_,_,art=cabo.anchor_pallet(read,"installed",expected_open_id=8000)
    shared={"Data/Tilesets.rxdata","Data/PluginScripts.rxdata","Data/Scripts.rxdata",
            f"Graphics/Tilesets/{art}.png",proof["indoor_graphic"]}
    if fixture:
        cabo.need(read(fixture.FRONT_ACTION_PLUGIN)==hotfix,"compiler changed the verified Action hotfix source")
        shared.add(fixture.FRONT_ACTION_PLUGIN)
        if hasattr(fixture,"CLAVELL_MODE"):
            shared.add(fixture.CLAVELL_PNG)
    shared|={p.relative_to(game).as_posix() for p in data.glob("*.dat")}
    shared|={p.relative_to(game).as_posix() for p in (game/"PBS").rglob("*.txt")}
    fingerprint=lambda:{rel:hashlib.sha256(read(rel)).hexdigest() for rel in sorted(compiled_maps|shared)}
    stable=fingerprint()
    for rel,raw in files.items():
        (game/rel).write_bytes(raw)
    for n in runtime_files:
        shutil.copy2(Path(__file__).with_name(n),data/n)
    cabo.need(stable==fingerprint(),"scratch staging wrote a protected predecessor")
    renderer=build_profile(runner,fixture.PROFILE if fixture else WALK_PROFILE)
    witness=renderer/(fixture.WITNESS if fixture else "home-8027-ok.txt")
    observed,_=launch(game,renderer,secrets.token_hex(12),"home",witness,
                      fixture.verify_witness if fixture else verify_witness,1,fixture)
    ready(game,compiler)
    ready(game,renderer)
    cabo.need(stable==fingerprint() and names(data)==compiled_maps|{f"Data/Map{n}.rxdata" for n in TARGETS}
              and all(read(rel)==v for rel,v in files.items()),"native proof rewrote a map, index or shared input")
    with receipt.open("x",encoding="utf8") as f:
        json.dump({"marker":fixture.MARKER if fixture else home.MARKER,"map_ids":sorted(TARGETS),"precompile_attempts":builds,
                   "preserved_compiled_map_files":385,"unchanged_mapinfo_entries":385,
                   "museum_compiler_receipt":proof["museum"],"native":observed,
                   "checkpoint_or_owner_enabled":False,"published":False,"campaign_accepted":False},f,indent=2)
        f.write("\n")
    if fixture:
        print(fixture.MARKER,f"native evidence: {observed}; no starter or owner")
    else:
        print(home.MARKER,"native 106 steps, four door/stair touches, six cold refusals, no save or regional ownership change")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--prepare-kanto",type=Path)
    scene=p.add_mutually_exclusive_group()
    scene.add_argument("--first-mom",action="store_true")
    scene.add_argument("--clavell",action="store_true")
    scene.add_argument("--equipment-desk",action="store_true")
    p.add_argument("paths",type=Path,nargs="*")
    args=p.parse_args()
    fixture=None
    if args.first_mom:
        import paldea_a03p_first_mom_native_stage as fixture
    elif args.clavell:
        import paldea_a03q_clavell_native_stage as fixture
    elif args.equipment_desk:
        import paldea_a03r_equipment_native_stage as fixture
    if args.prepare_kanto is not None and not args.paths:
        cabo.need(os.getenv("GITHUB_REF")== (fixture.BRANCH if fixture else home.BRANCH),"wrong hosted home branch")
        prepare_kanto(args.prepare_kanto,allow_home=fixture is None,allow_first_mom=args.first_mom,
                      allow_clavell=args.clavell,allow_equipment=args.equipment_desk)
    elif args.prepare_kanto is None and len(args.paths)==4:
        run(*args.paths,fixture=fixture)
    else:
        p.error("choose only --prepare-kanto RECEIPT or GAME PRIOR MESA RECEIPT")


if __name__=="__main__":
    main()
