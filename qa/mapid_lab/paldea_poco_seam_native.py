"""Detached hosted Windows roundtrip for the isolated Cabo Poco ↔ Poco Path seam. Not an installer."""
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
import paldea_poco_seam as seam
from paldea_cabo_poco_native import prepare_kanto, KANTO_MARKER
from scripts.official_rules.prepare_restore import Marshal, RubyString, dump

BRANCH = "refs/heads/qa/mapid-pilot-paldea-cabo-poco"
MARKER = "MAPID_PALDEA_A02B_NATIVE_CABO_POCO_POCO_PATH_RETURN_OK"
PROBE = "paldea_poco_seam_native.rb"
ROUTE = "blue-paldea-poco-seam-native-route.dat"
PROFILE = "blue-paldea-poco-seam-profile"
INDEX = "Data/MapInfos.rxdata"
EXPECTED = (15,94,15,2)


def fixture(data,seams,passages):
    starts={8000:(13,12),8028:(15,30)}
    blocked_step={8000:{(18,1)},8028:{(15,31)}}

    def route(ident,begin,checkpoints):
        _,shape,tiles=seam.unpack_map(data[f"Data/Map{ident}.rxdata"])

        def seek(a,b):
            paths={a:[]}
            queue=deque([a])
            while queue:
                cell=queue.popleft()
                if cell==b:
                    return paths[b]
                for direction,(dx,dy,_,_) in seam.MASK.items():
                    dest=(cell[0]+dx,cell[1]+dy)
                    if dest not in paths and dest not in blocked_step[ident] and seam.can_step(
                            tiles,shape,passages,cell,direction):
                        paths[dest]=paths[cell]+[[direction,*dest,True]]
                        queue.append(dest)
            raise ValueError(f"no path in {ident}: {a} > {b}")

        out=[]
        pos=begin
        for target,denied in checkpoints:
            out.extend(seek(pos,target))
            if denied:
                cabo.need(not seam.can_step(tiles,shape,passages,target,denied),
                          "a neighboring story cap opened")
                out.append([denied,*target,False])
            pos=target
        return out

    first,second=seams
    a1,a2=tuple(first["approach"]),tuple(second["approach"])
    outbound=route(8000,starts[8000],[(a1,None)])
    excursion=route(8028,starts[8028],[((22,1),8),((33,18),6),(a2,None)])
    home=route(8000,a1,[(starts[8000],None)])
    edges=[[e["source"],e["destination"],e["approach"],e["threshold"],e["arrival"],e["direction"]]
           for e in seams]
    totals=(len(outbound),sum(step[3] for step in excursion),len(home),
            sum(not step[3] for step in excursion))
    return [list(starts[8000]),edges,outbound,excursion,home,list(totals)],totals


def inject(raw):
    stream=Marshal(raw)
    rows=stream.read()
    main=[item for item in rows if item[1]==b"Main"]
    cabo.need(len(main)==1 and stream.i==len(raw),"unexpected Game.exe Main archive")
    script=zlib.decompress(main[0][2]).decode("utf8")
    hook="    Game.set_up_system"
    cabo.need(script.count(hook)==1 and "PaldeaPocoSeamNative" not in script,"unexpected proof hook")
    test='''    begin
      case ENV.fetch("BLUE_PALDEA_SEAM_MODE")
      when "prepare"
        path = File.realpath(ENV.fetch("BLUE_PALDEA_SEAM_PROFILE"))
        nonce = ENV.fetch("BLUE_PALDEA_SEAM_NONCE")
        raise "Kanto prepare fixture is not isolated" unless File.basename(path).casecmp?("blue-paldea-poco-seam-profile") &&
          nonce.match?(/\\A[0-9a-f]{24}\\z/) && !File.exist?("Data/Map8028.rxdata") && !File.exist?("Data/Map8000.rxdata")
        File.binwrite(File.join(path,"prepare.txt"), [nonce,"KANTO_ONLY_PRECOMPILE"].join(","))
      when "walk"
        load "Data/paldea_poco_seam_native.rb"
        PaldeaPocoSeamNative.run
      else
        raise "invalid Paldea sealed stage"
      end
    rescue Exception => error
      File.binwrite("Data/blue-paldea-poco-seam-error.txt", error.full_message)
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
    ids=seam.IDS
    proof,error=data/"blue-paldea-poco-seam-pass.txt", data/"blue-paldea-poco-seam-error.txt"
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
        USERPROFILE=str(profile/"home"),BLUE_PALDEA_SEAM_PROFILE=str(profile),
        BLUE_PALDEA_SEAM_NONCE=nonce,GALLIUM_DRIVER="llvmpipe",ALSOFT_DRIVERS="null")

    def execute(mode,witness,expected,attempts):
        for i in range(1,attempts+1):
            filename=profile/f"process-{mode}-{i}.txt"
            with filename.open("xb") as log:
                p=subprocess.Popen([str(game/"Game.exe")],cwd=game,stdin=subprocess.DEVNULL,
                    stdout=log,stderr=subprocess.STDOUT,env={**env,"BLUE_PALDEA_SEAM_MODE":mode})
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
    print("MAPID_PALDEA_A02B_KANTO_COMPILED_WITHOUT_TARGETS",flush=True)
    spec,reg,candidate,cs,ps=seam.local_inputs()
    baseline=lambda rel:cabo.read(game,rel)
    old_index=cabo.loads(baseline(INDEX))
    _,_,passages,art=cabo.anchor_pallet(baseline,"installed")
    staged,verified=seam.prepare(baseline,"installed",spec,reg,candidate,cs,ps)
    final_index=cabo.loads(staged[INDEX])
    cabo.need(set(final_index)==set(old_index)|ids and all(final_index[k]==v for k,v in old_index.items()),
              "fixture changed compiled index records")
    route,totals=fixture(staged,verified["edges"],passages)
    cabo.need(totals==EXPECTED,"exact walk lengths or blocked edges changed")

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
    (data/ROUTE).write_bytes(cabo.serialize(route))
    counts=",".join(str(count) for count in (*totals,2))
    print("MAPID_PALDEA_A02B_SCRATCH_PAIR_STAGED",flush=True)
    execute("walk",proof,f"{nonce},{MARKER},{counts}",1)
    clean()
    cabo.need(fingerprint()==before and known_maps()==old_maps|{f"Data/Map{i}.rxdata" for i in ids}
         and all(cabo.read(game,name)==raw for name,raw in staged.items()),
         "native walk changed a compiled predecessor, graph, index or pilot geometry")
    import json
    with receipt.open("x",encoding="utf8") as out:
        json.dump({"marker":MARKER,"map_ids":sorted(ids),"verified_steps_and_caps":totals,"scratch_native_roundtrip_transfers":2,
            "live_transfers_activated":False,"save_files_written":0,"compiled_maps_preserved":len(old_maps),
            "kanto_precompile_attempts":builds,"campaign_tested":False,"overlay_source_evidence":verified},
            out,indent=2)
        out.write("\n")
    print(MARKER,counts)


if __name__=="__main__":
    if len(sys.argv)==3 and sys.argv[1]=="--prepare-kanto":
        prepare_kanto(Path(sys.argv[2]))
    else:
        run(*(Path(arg) for arg in sys.argv[1:]))
