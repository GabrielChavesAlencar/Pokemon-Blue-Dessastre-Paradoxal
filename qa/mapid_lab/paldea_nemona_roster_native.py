"""Read compiled Windows GameData with no map, constructs, battle or save."""
import hashlib
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import sys
import zlib

import paldea_cabo_poco as cabo
import paldea_a04k_nemona_detached as detached
from paldea_cabo_poco_native import prepare_kanto, KANTO_MARKER
from scripts.official_rules.prepare_restore import Marshal, RubyString, dump

BRANCH = "refs/heads/qa/mapid-pilot-paldea-cabo-poco"
MARKER = "MAPID_PALDEA_A04M_NEMONA_NATIVE_RESTORED_ROSTERS_OK"
PROBE = "paldea_nemona_roster_native.rb"
ROUTE = "blue-paldea-nemona-roster-native-route.dat"
PROFILE = "blue-paldea-nemona-roster-profile"
INDEX = "Data/MapInfos.rxdata"
ARCHIVE_LOCK = {
    "essentials":"1bea20fbf6e96a3d7a74eea15ee343533ec73f3e91e88af5eed6704b0b0f617d",
    "gen9":"1a12e96a48f790ac082b06e119c3422b00e7a12e59d5de218a02d67331881e85",
}
DIMS = {
    "QUAXLY": (["TORRENT"],["MOXIE"]),
    "SPRIGATITO": (["OVERGROW"],["PROTEAN"]),
    "FUECOCO": (["BLAZE"],["UNAWARE"]),
    "PAWMI": (["STATIC","NATURALCURE"],["IRONFIST"]),
}
TYPE = "PALDEAN_SV_NEMONA"


def inject(raw):
    stream=Marshal(raw)
    rows=stream.read()
    main=[item for item in rows if item[1]==b"Main"]
    cabo.need(len(main)==1 and stream.i==len(raw),"unexpected Game.exe Main archive")
    script=zlib.decompress(main[0][2]).decode("utf8")
    hook="    Game.set_up_system"
    cabo.need(script.count(hook)==1 and "PaldeaNemonaRosterNative" not in script,"unexpected proof hook")
    test='''    begin
      case ENV.fetch("BLUE_PALDEA_A04M_NEMONA_ROSTER_MODE")
      when "prepare"
        path = File.realpath(ENV.fetch("BLUE_PALDEA_A04M_NEMONA_ROSTER_PROFILE"))
        nonce = ENV.fetch("BLUE_PALDEA_A04M_NEMONA_ROSTER_NONCE")
        raise "Kanto prepare fixture is not isolated" unless File.basename(path).casecmp?("blue-paldea-nemona-roster-profile") &&
          nonce.match?(/\\A[0-9a-f]{24}\\z/) && !File.exist?("Data/Map8012.rxdata") && !File.exist?("Data/Map8002.rxdata")
        File.binwrite(File.join(path,"prepare.txt"), [nonce,"KANTO_ONLY_PRECOMPILE"].join(","))
      when "read-roster"
        load "Data/paldea_nemona_roster_native.rb"
        PaldeaNemonaRosterNative.run
      else
        raise "invalid Paldea sealed stage"
      end
    rescue Exception => error
      File.binwrite("Data/blue-paldea-nemona-roster-error.txt", error.full_message)
      exit! 1
    end
    exit
'''
    main[0][2]=RubyString(zlib.compress(script.replace(hook,test+hook).encode("utf8")))
    return b"\x04\x08"+dump(rows)


def probe_plan(story,gate):
    plan=detached.roster(story,gate)
    cfg=[TYPE,[[sp.encode("ascii"),[a.encode("ascii") for a in norm],[a.encode("ascii") for a in hidden]]
         for sp,(norm,hidden) in DIMS.items()],
         [[name.encode("ascii"),[[m["species"].encode("ascii"),m["level"],m["ability"].encode("ascii"),
            [a.encode("ascii") for a in m["moves"]],m["tera"].encode("ascii") if m["tera"] else None]
                                  for m in mons]] for name,mons in plan.items()]]
    cfg[0]=cfg[0].encode("ascii")
    return plan,cabo.serialize(cfg)


def expected_rows(plan):
    expected=[]
    for name,(normal,hidden) in DIMS.items():
        expected.append("|".join(("species",name,",".join(normal),",".join(hidden))))
    for starter,members in plan.items():
        for mon in members:
            expected.append("|".join(("party",starter,mon["species"],str(mon["level"]),
                            mon["ability"],"0",",".join(mon["moves"]),mon["tera"] or "-")))
    expected.append("type|"+TYPE)
    return expected


def run(game,prior,mesa,receipt):
    runner=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    game=game.resolve(strict=True)
    receipt=receipt.resolve()
    cabo.need(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("GITHUB_REF")==BRANCH
         and game==(cabo.ROOT/".blue-work/kanto-mapid-reindexed-178").resolve()
         and receipt.parent==runner and not os.path.lexists(receipt),"runner/branch-only sealed proof")
    original=cabo.json_read(prior)
    cabo.need(original["marker"]==KANTO_MARKER and original["installed_in_sandbox"]==178,
              "missing exact Kanto predecessor")
    data=game/"Data"
    error=data/"blue-paldea-nemona-roster-error.txt"
    for path in (data/PROBE,data/ROUTE,error,data/"Map8012.rxdata",data/"Map8002.rxdata"):
        cabo.need(not os.path.lexists(path),"old native fixture or occupied map path")
    scripts=data/"Scripts.rxdata"
    scripts.write_bytes(inject(scripts.read_bytes()))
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
        USERPROFILE=str(profile/"home"),BLUE_PALDEA_A04M_NEMONA_ROSTER_PROFILE=str(profile),
        BLUE_PALDEA_A04M_NEMONA_ROSTER_NONCE=nonce,GALLIUM_DRIVER="llvmpipe",ALSOFT_DRIVERS="null")

    def execute(mode,witness,expected,attempts):
        for i in range(1,attempts+1):
            filename=profile/f"process-{mode}-{i}.txt"
            with filename.open("xb") as log:
                p=subprocess.Popen([str(game/"Game.exe")],cwd=game,stdin=subprocess.DEVNULL,
                    stdout=log,stderr=subprocess.STDOUT,env={**env,"BLUE_PALDEA_A04M_NEMONA_ROSTER_MODE":mode})
                try:
                    status=p.wait(timeout=240)
                except subprocess.TimeoutExpired:
                    p.kill()
                    p.wait()
                    status="timeout"
            if error.exists():
                raise RuntimeError(error.read_text(encoding="utf8",errors="replace")[-9000:])
            tail=filename.read_text(encoding="utf8",errors="replace")[-7000:]
            cabo.need(status==0,f"Game.exe {mode} failed ({status}):\n{tail}")
            if witness.exists():
                raw=witness.read_text(encoding="ascii")
                if isinstance(expected,str):
                    cabo.need(raw==expected,"wrong sealed proof receipt")
                else:
                    cabo.need(raw.splitlines()[0:2]==expected,"wrong roster observer prefix")
                return i
            cabo.need(i<attempts,f"Game.exe did not emit {mode} evidence:\n{tail}")

    def clean():
        cabo.need((data/"PluginScripts.rxdata").is_file() and
             not (data/"blue-compile-request.txt").exists() and
             not any((profile/"saves").iterdir()),"compiler failed or save isolation changed")

    builds=execute("prepare",profile/"prepare.txt",f"{nonce},KANTO_ONLY_PRECOMPILE",2)
    clean()
    print("MAPID_PALDEA_A04M_KANTO_COMPILED_WITHOUT_ACTOR",flush=True)
    state=cabo.json_read(cabo.ROOT/".blue-work/installation.json")
    cabo.need(state["officialRules"] is True and Path(state["game"]).resolve()==(cabo.ROOT/"game").resolve() and
         cabo.json_read(cabo.ROOT/".blue-work/official-rules/references.json")==ARCHIVE_LOCK,
         "no lock for freshly restored official Essentials and Gen9 sources")
    pose,story,gate,area,reg,catalog=detached.local_inputs()
    del pose,area,reg,catalog
    plan,xb=probe_plan(story,gate)
    def stock_fingerprint():
        recorded=[p for folder in ("Data","PBS") for p in (game/folder).rglob("*")
                  if p.is_file() and p.relative_to(game).as_posix() not in {f"Data/{PROBE}",f"Data/{ROUTE}"}]
        return {p.relative_to(game).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in recorded}
    maps=[p for p in data.iterdir() if re.fullmatch(r"Map[0-9]+\.rxdata",p.name,re.I)]
    cabo.need(len(maps)==385 and not (data/"Map8012.rxdata").exists() and not (data/"Map8002.rxdata").exists(),
       "expected clean compiled Decades/Kanto only")
    before=stock_fingerprint()
    relevant={"Data/species.dat","Data/moves.dat","Data/abilities.dat","Data/trainer_types.dat","Data/types.dat"}
    # Verify still-used filenames from Essentials v21.1 GameData constants.
    cabo.need(relevant<=before.keys(),"compiled species, moves, abilities or trainer types missing")
    shutil.copy2(Path(__file__).with_suffix(".rb"),data/PROBE)
    (data/ROUTE).write_bytes(xb)
    witness=profile/"roster.txt"
    execute("read-roster",witness,[nonce,MARKER],1)
    clean()
    cabo.need(before==stock_fingerprint(),"the roster probe wrote or dropped compiled/PBS bytes")
    rows=witness.read_text(encoding="ascii").splitlines()[2:]
    cabo.need(rows==expected_rows(plan),"unexpected or partial native roster row")
    import json
    with receipt.open("x",encoding="utf8") as out:
        json.dump({"marker":MARKER,"verified_starter_options":sorted(plan),"native_roster_rows":rows,
                  "archive_pins":ARCHIVE_LOCK,"compiled_table_hashes":{k:before[k] for k in sorted(relevant)},
                  "precompile_attempts":builds,"protected_maps":385,"protected_data_and_pbs":len(before),
                  "battle_started":False,"paldea_map_mounted":False,"save_written":False},out,indent=2)
        out.write("\n")
    print(MARKER,"4 species, 3 teams, 6 roster slots; no battle",flush=True)


if __name__=="__main__":
    if len(sys.argv)==3 and sys.argv[1]=="--prepare-kanto":
        prepare_kanto(Path(sys.argv[2]))
    else:
        run(*(Path(arg) for arg in sys.argv[1:]))
