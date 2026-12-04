"""Hosted Windows Mesagoza terrain-only check; no travel, story or services."""
import hashlib
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import sys
import zlib
from collections import deque

import paldea_cabo_poco as cabo
import paldea_mesagoza as city
from paldea_cabo_poco_native import prepare_kanto, KANTO_MARKER
from scripts.official_rules.prepare_restore import Marshal, RubyString, dump

BRANCH = "refs/heads/qa/mapid-pilot-paldea-cabo-poco"
MARKER = "MAPID_PALDEA_A04G_MESAGOZA_NATIVE_STAIRS_FOUR_CAPS_OK"
PROBE = "paldea_mesagoza_native.rb"
ROUTE = "blue-paldea-mesagoza-native-route.dat"
CONFIG = "paldea_mesagoza_native_routes.json"
PROFILE = "blue-paldea-mesagoza-profile"
DIRECTIONS = {(0,1):2,(-1,0):4,(1,0):6,(0,-1):8}
INDEX = "Data/MapInfos.rxdata"
REGIONS = {8002}
EXPECTED = {"mesagoza_city":(172,4)}
CITY_SHA = "4747d2920161581ef60c593033391287b1fabd95e04a203164f39d10512abe54"
ROUTE_SHA = "9b8dbac04c48515f66192c96a2e981a933f2c3e72a023ecba43741f04ee6b829"


def routes_for(schedules, terrains):
    cabo.need([r["label"] for r in schedules]==list(EXPECTED),"unreviewed ground itinerary")
    output=[]
    for s in schedules:
        ident=s["id"]
        doc,planes,passage=terrains[ident]
        w,h=doc["width"],doc["height"]
        start=tuple(s["start"])
        at=start
        trail=[]

        def allows(x,y,mask):
            return 0<=x<w and 0<=y<h and all(
                not row[x+y*w] or not (passage[row[x+y*w]]&mask) for row in planes)

        def legal(a,delta):
            dx,dy,out,incoming=delta
            return allows(*a,out) and allows(a[0]+dx,a[1]+dy,incoming)

        def seek(a,b):
            paths={a:[]}
            queue=deque([a])
            while queue:
                cell=queue.popleft()
                if cell==b:
                    return paths[b]
                for delta in cabo.DIR:
                    dx,dy,_,_=delta
                    pos=(cell[0]+dx,cell[1]+dy)
                    if pos not in paths and legal(cell,delta):
                        paths[pos]=paths[cell]+[[DIRECTIONS[(dx,dy)],*pos,True]]
                        queue.append(pos)
            raise ValueError(f"walk not found in {ident} {s['label']}: {a} -> {b}")

        cabo.need(allows(*at,15),"closed terrain fixture start")
        for target,deny in s["points"]:
            stop=tuple(target)
            trail.extend(seek(at,stop))
            if deny:
                delta=next(d for d in cabo.DIR if DIRECTIONS[d[:2]]==deny)
                cabo.need(not legal(stop,delta),"a planned closed terrain edge is open")
                trail.append([deny,*stop,False])
            at=stop
        cabo.need(at==start,"fixture must physically walk back to its starting ground")
        moves=sum(row[3] for row in trail)
        denied=len(trail)-moves
        output.append([s["label"].encode("ascii"),ident,*start,trail,moves,denied])
    return output


def inject(raw):
    stream=Marshal(raw)
    rows=stream.read()
    main=[item for item in rows if item[1]==b"Main"]
    cabo.need(len(main)==1 and stream.i==len(raw),"unexpected Game.exe Main archive")
    script=zlib.decompress(main[0][2]).decode("utf8")
    hook="    Game.set_up_system"
    cabo.need(script.count(hook)==1 and "PaldeaMesagozaA04gNative" not in script,"unexpected proof hook")
    test='''    begin
      case ENV.fetch("BLUE_PALDEA_A04G_MESAZOGA_MODE")
      when "prepare"
        path = File.realpath(ENV.fetch("BLUE_PALDEA_A04G_MESAZOGA_PROFILE"))
        nonce = ENV.fetch("BLUE_PALDEA_A04G_MESAZOGA_NONCE")
        raise "Kanto prepare fixture is not isolated" unless File.basename(path).casecmp?("blue-paldea-mesagoza-profile") &&
          nonce.match?(/\\A[0-9a-f]{24}\\z/) && !File.exist?("Data/Map8002.rxdata")
        File.binwrite(File.join(path,"prepare.txt"), [nonce,"KANTO_ONLY_PRECOMPILE"].join(","))
      when "walk"
        load "Data/paldea_mesagoza_native.rb"
        PaldeaMesagozaA04gNative.run
      else
        raise "invalid Paldea sealed stage"
      end
    rescue Exception => error
      File.binwrite("Data/blue-paldea-mesagoza-error.txt", error.full_message)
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
    proof,error=data/"blue-paldea-mesagoza-pass.txt", data/"blue-paldea-mesagoza-error.txt"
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
        USERPROFILE=str(profile/"home"),BLUE_PALDEA_A04G_MESAZOGA_PROFILE=str(profile),
        BLUE_PALDEA_A04G_MESAZOGA_NONCE=nonce,GALLIUM_DRIVER="llvmpipe",ALSOFT_DRIVERS="null")

    def execute(mode,witness,expected,attempts):
        for i in range(1,attempts+1):
            filename=profile/f"process-{mode}-{i}.txt"
            with filename.open("xb") as log:
                p=subprocess.Popen([str(game/"Game.exe")],cwd=game,stdin=subprocess.DEVNULL,
                    stdout=log,stderr=subprocess.STDOUT,env={**env,"BLUE_PALDEA_A04G_MESAZOGA_MODE":mode})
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
    print("MAPID_PALDEA_A04G_KANTO_COMPILED_WITHOUT_TARGETS",flush=True)
    read_file=lambda rel:cabo.read(game,rel)
    manifest,reg,catalog=city.local_inputs()
    old_index,_,passage,art=cabo.anchor_pallet(read_file,"installed",expected_open_id=8002)
    expected_absent={8000,8001,8002,8012,8013,8014,8028,8029,8031}
    cabo.need(not expected_absent & old_index.keys(),"Mesagoza proof needs its own unopened context")
    staged,evidence=city.prepare(read_file,"installed",manifest,reg,catalog)
    cabo.need(set(staged)=={INDEX,"Data/Map8002.rxdata"},"unexpected outputs or shared map change")
    detached=cabo.loads(staged["Data/Map8002.rxdata"])
    detached.attrs["@tileset_id"]=1
    cabo.need(hashlib.sha256(cabo.serialize(detached)).hexdigest()==CITY_SHA,
              "installed map no longer matches the exact authored Kanto envelope")
    final_index=cabo.loads(staged[INDEX])
    cabo.need(set(final_index)==set(old_index)|ids and all(final_index[k]==v for k,v in old_index.items()),
              "fixture changed compiled index records")
    route=routes_for(cabo.json_read(cabo.HERE/CONFIG),{8002:(manifest,city.terrain(manifest),passage)})
    totals={row[0].decode("ascii"):tuple(row[-2:]) for row in route}
    body=cabo.serialize(route)
    cabo.need(totals==EXPECTED and hashlib.sha256(body).hexdigest()==ROUTE_SHA,
              "exact preflight itinerary changed")

    def known_maps():
        return {f"Data/{p.name}" for p in data.iterdir() if re.fullmatch(r"Map[0-9]+\.rxdata",p.name,re.I)}

    old_maps=known_maps()
    cabo.need(len(old_maps)==385,"wrong 207 Decades + 178 Kanto compiled baseline")
    connections="Data/map_connections.dat"
    conn=cabo.loads(cabo.read(game,connections))
    cabo.need(isinstance(conn,list) and all(isinstance(row,list) and len(row)>=4 and
        not (ids & set((row[0],row[3]))) for row in conn),"a target already has real connections")
    share={connections,"Data/Tilesets.rxdata",f"Graphics/Tilesets/{art}.png"}
    fingerprint=lambda: {rel:hashlib.sha256(cabo.read(game,rel)).hexdigest()
                         for rel in sorted(old_maps|share)}
    before=fingerprint()
    for name,raw in staged.items():
        (game/name).write_bytes(raw)
    cabo.need(fingerprint()==before,"terrain staging wrote protected maps or palette")
    shutil.copy2(Path(__file__).with_suffix(".rb"),data/PROBE)
    (data/ROUTE).write_bytes(body)
    counts=",".join(f"{name}:{m}:{d}" for name,(m,d) in totals.items())
    print("MAPID_PALDEA_A04G_ONE_CLOSED_CITY_STAGED",flush=True)
    execute("walk",proof,f"{nonce},{MARKER},{counts}",1)
    clean()
    cabo.need(fingerprint()==before and known_maps()==old_maps|{f"Data/Map{i}.rxdata" for i in ids}
         and all(cabo.read(game,name)==raw for name,raw in staged.items()),
         "native walk changed a compiled predecessor, graph, index or pilot geometry")
    import json
    with receipt.open("x",encoding="utf8") as out:
        json.dump({"marker":MARKER,"map_ids":sorted(ids),"verified_steps_and_caps":totals,
            "no_active_transfers":True,"save_files_written":0,"compiled_maps_preserved":len(old_maps),
            "kanto_precompile_attempts":builds,"campaign_tested":False,"live_services":0,"proven_terrain":evidence},
            out,indent=2)
        out.write("\n")
    print(MARKER,counts)


if __name__=="__main__":
    if len(sys.argv)==3 and sys.argv[1]=="--prepare-kanto":
        prepare_kanto(Path(sys.argv[2]))
    else:
        run(*(Path(arg) for arg in sys.argv[1:]))
