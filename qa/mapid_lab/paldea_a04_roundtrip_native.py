"""Hosted Windows A04d proof of six real reciprocal touch events (disposable)."""
from collections import deque
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import sys
import zlib

import paldea_cabo_poco as cabo
import paldea_a04_reciprocal_scratch as seam
from paldea_cabo_poco_native import prepare_kanto, KANTO_MARKER
from scripts.official_rules.prepare_restore import Marshal, RubyString, dump

BRANCH="refs/heads/qa/mapid-pilot-paldea-cabo-poco"
MARKER="MAPID_PALDEA_A04_NATIVE_SIX_TOUCH_ROUNDTRIP_OK"
PROBE="paldea_a04_roundtrip_native.rb"
ROUTE="blue-paldea-a04-roundtrip-native-route.dat"
PROFILE="blue-paldea-a04-roundtrip-profile"
INDEX=seam.INDEX
REGIONS=seam.IDS
SEED=(8012,16,26)
# Transfer keys (source map, event ID) plus explicit out-and-back checks of
# every unrelated cap. Start and finish at the exact same physical seed.
ITINERARY=(
    ("cross",8012,2),
    ("cross",8001,1),
    ("block",8012,(28,50),(28,51)),
    ("block",8012,(50,47),(51,47)),
    ("cross",8012,1),
    ("cross",8001,3),
    ("block",8012,(28,1),(28,0)),
    ("cross",8012,3),
    ("cross",8001,2),
)
EXPECTED=(248,3,6)  # Sealed by the exact hosted FRLG mask before dispatch.


def make_route(files,passage,edges):
    atlas={i:seam.engine.unpack_map(files[f"Data/Map{i}.rxdata"])[1:] for i in REGIONS}
    lookup={(e["source"],e["event_id"]):e for e in edges}
    caps={i:{tuple(e["cap"]) for e in edges if e["source"]==i} for i in REGIONS}
    ident,*at=SEED
    at=tuple(at)
    output=[]

    def local(goal):
        goal=tuple(goal)
        shape,data=atlas[ident]
        paths={at:[]}
        todo=deque([at])
        while todo:
            x,y=pos=todo.popleft()
            if pos==goal:
                return paths[pos]
            for d,(dx,dy,*_) in seam.engine.MASK.items():
                dest=x+dx,y+dy
                if dest not in paths and dest not in caps[ident] and seam.engine.can_step(data,shape,passage,pos,d):
                    paths[dest]=paths[pos]+[[d,*dest,True]]
                    todo.append(dest)
        raise ValueError(f"route not found on {ident} from {at} to {goal} with live touches excluded")

    seen=[]
    for mode,src,*args in ITINERARY:
        cabo.need(src==ident,"itinerary discontinuity")
        if mode=="block":
            here,cap=args
            d=seam.direction(here,cap)
            shape,data=atlas[src]
            route=local(here)
            cabo.need(not seam.engine.can_step(data,shape,passage,here,d),"unrelated cap is open")
            output.append([route+[[d,*here,False]],None])
            at=here
        else:
            key=src,args[0]
            e=lookup[key]
            packet=[src,e["destination"],e["event_id"],e["approach"],e["cap"],e["arrival"],
                    e["direction"],e["arrive_facing"]]
            output.append([local(e["approach"]),packet])
            seen.append(key)
            ident,at=e["destination"],tuple(e["arrival"])
    cabo.need(ident==SEED[0] and set(seen)==set(lookup) and len(seen)==6,"not all six transfers used once")
    output.append([local(SEED[1:]),None])
    counts=(sum(z[3] for r,_ in output for z in r),
            sum(not z[3] for r,_ in output for z in r),len(seen))
    return [list(SEED),output,list(counts)]


def inject(raw):
    stream=Marshal(raw)
    rows=stream.read()
    main=[item for item in rows if item[1]==b"Main"]
    cabo.need(len(main)==1 and stream.i==len(raw),"unexpected Game.exe Main archive")
    script=zlib.decompress(main[0][2]).decode("utf8")
    hook="    Game.set_up_system"
    cabo.need(script.count(hook)==1 and "PaldeaA04ReciprocalNative" not in script,"unexpected proof hook")
    test='''    begin
      case ENV.fetch("BLUE_PALDEA_A04_RECIPROCAL_MODE")
      when "prepare"
        path = File.realpath(ENV.fetch("BLUE_PALDEA_A04_RECIPROCAL_PROFILE"))
        nonce = ENV.fetch("BLUE_PALDEA_A04_RECIPROCAL_NONCE")
        raise "Kanto prepare fixture is not isolated" unless File.basename(path).casecmp?("blue-paldea-a04-roundtrip-profile") &&
          nonce.match?(/\\A[0-9a-f]{24}\\z/) && !File.exist?("Data/Map8001.rxdata") && !File.exist?("Data/Map8012.rxdata")
        File.binwrite(File.join(path,"prepare.txt"), [nonce,"KANTO_ONLY_PRECOMPILE"].join(","))
      when "walk"
        load "Data/paldea_a04_roundtrip_native.rb"
        PaldeaA04ReciprocalNative.run
      else
        raise "invalid Paldea sealed stage"
      end
    rescue Exception => error
      File.binwrite("Data/blue-paldea-a04-roundtrip-error.txt", error.full_message)
      exit! 1
    end
    exit
'''
    main[0][2]=RubyString(zlib.compress(script.replace(hook,test+hook).encode("utf8")))
    return b"\x04\x08"+dump(rows)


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
    ids=set(REGIONS)
    proof,error=data/"blue-paldea-a04-roundtrip-pass.txt", data/"blue-paldea-a04-roundtrip-error.txt"
    for path in (data/PROBE,data/ROUTE,proof,error,*(data/f"Map{n}.rxdata" for n in ids)):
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
        USERPROFILE=str(profile/"home"),BLUE_PALDEA_A04_RECIPROCAL_PROFILE=str(profile),
        BLUE_PALDEA_A04_RECIPROCAL_NONCE=nonce,GALLIUM_DRIVER="llvmpipe",ALSOFT_DRIVERS="null")

    def execute(mode,witness,expected,attempts):
        for i in range(1,attempts+1):
            filename=profile/f"process-{mode}-{i}.txt"
            with filename.open("xb") as log:
                p=subprocess.Popen([str(game/"Game.exe")],cwd=game,stdin=subprocess.DEVNULL,
                    stdout=log,stderr=subprocess.STDOUT,env={**env,"BLUE_PALDEA_A04_RECIPROCAL_MODE":mode})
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
                cabo.need(witness.read_text(encoding="ascii")==expected,"wrong sealed proof receipt")
                return i
            cabo.need(i<attempts,f"Game.exe did not emit {mode} evidence:\n{tail}")

    def clean():
        cabo.need((data/"PluginScripts.rxdata").is_file() and
             not (data/"blue-compile-request.txt").exists() and
             not any((profile/"saves").iterdir()),"compiler failed or save isolation changed")

    builds=execute("prepare",profile/"prepare.txt",f"{nonce},KANTO_ONLY_PRECOMPILE",2)
    clean()
    print("MAPID_PALDEA_A04_KANTO_COMPILED_WITHOUT_TARGETS",flush=True)
    files,connection_proof=seam.prepare(lambda rel:cabo.read(game,rel),"installed",*seam.closed.local_inputs())
    _,_,passage,art=cabo.anchor_pallet(lambda rel:cabo.read(game,rel),"installed")
    route=make_route(files,passage,connection_proof["edges"])
    cabo.need(tuple(route[-1])==EXPECTED,"promoted route does not have the exact frozen mask")

    def known_maps():
        return {f"Data/{p.name}" for p in data.iterdir() if re.fullmatch(r"Map[0-9]+\.rxdata",p.name,re.I)}

    old_maps=known_maps()
    cabo.need(len(old_maps)==385,"wrong Decades + Kanto compiled baseline")
    conn_path="Data/map_connections.dat"
    conn=cabo.loads(cabo.read(game,conn_path))
    cabo.need(isinstance(conn,list) and all(isinstance(row,list) and len(row)>=4 and
         not (ids & set((row[0],row[3]))) for row in conn),"a target already has real connections")
    protected={conn_path,"Data/Tilesets.rxdata",f"Graphics/Tilesets/{art}.png"}
    fingerprint=lambda: {rel:hashlib.sha256(cabo.read(game,rel)).hexdigest()
                          for rel in sorted(old_maps|protected)}
    before=fingerprint()
    for name,raw in files.items():
        (game/name).write_bytes(raw)
    cabo.need(fingerprint()==before,"staging wrote protected maps or palette")
    shutil.copy2(Path(__file__).with_suffix(".rb"),data/PROBE)
    route_bytes=cabo.serialize(route)
    cabo.need(hashlib.sha256(route_bytes).hexdigest()=="d237472c5d340daea8ef6c9b22b6dc7e6281a419ccb6720aa85680f0999e9b2d",
              "native itinerary diverges from the frozen FRLG mask")
    (data/ROUTE).write_bytes(route_bytes)
    counts=",".join(str(x) for x in EXPECTED)
    print("MAPID_PALDEA_A04_EXACT_SIX_TOUCH_SCRATCH_STAGED",flush=True)
    execute("walk",proof,f"{nonce},{MARKER},{counts}",1)
    clean()
    cabo.need(fingerprint()==before and known_maps()==old_maps|{f"Data/Map{i}.rxdata" for i in ids}
         and all(cabo.read(game,name)==raw for name,raw in files.items()),
         "native roundtrip changed protected inputs or scratch map bytes")
    with receipt.open("x",encoding="utf8") as out:
        json.dump({"marker":MARKER,"map_ids":sorted(ids),"steps_caps_and_native_touches":EXPECTED,
            "real_player_touch_returns":3,"save_files_written":0,"compiled_maps_preserved":len(old_maps),
            "kanto_precompile_attempts":builds,"campaign_tested":False,"integrated":False,
            "detached_contract":connection_proof},out,indent=2)
        out.write("\n")
    print(MARKER,counts)


if __name__=="__main__":
    if len(sys.argv)==3 and sys.argv[1]=="--prepare-kanto":
        prepare_kanto(Path(sys.argv[2]))
    else:
        run(*(Path(arg) for arg in sys.argv[1:]))
