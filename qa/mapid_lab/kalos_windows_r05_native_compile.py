"""Native R05 compile and disposable mount, never the playable installer."""
from hashlib import sha256
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import time
import zlib

from qa.mapid_lab.kalos_windows_r05_source import ATLAS, REF, REPO
from scripts.mapid_windows.deployment import all_parents, need, plain
from scripts.official_rules.prepare_restore import Marshal, RubyString, dump

PINNED_RUN = 48593252656
PINNED_HEAD = "17c33f3aba86bdd64edfadbdf677ab2b7d95f1db"
PREIMAGES = {
    "5008": "43b9b733cd0c53010e2ef0bdebe1c6ba36327bb452a15c8951c2495f50c9df96",
    "5022": "ac7a2edc6c19887e3a16f1ebd2133959a0712c26ee0822d27e878330899749ab",
    "5071": "b93656020f694f64bdf3af4c99c084f7c41c9e5404987b73f37d3c6043dad7a5",
    "5099": "89419968ce9334c69eaae28f340dee9a95f824bcee87f09993c9f24d52bbf5b5",
    "5106": "72408540f221715e6fac2360877469833ef73a8be4bd0c4c74afaf8f3150f211",
    "5109": "f6b031340f3635cccfde90207943846547c5e3774081e4b94516fa7f8e94f9f3",
    "5110": "d1d32fb10336067a6c5ea7df3758dd2696127f55626cdc2717d5478a65dc7015",
    "5111": "aaa93f60e59ef7edaa223280e8c4c375f46718dec19443360e036120c64421de",
    "5112": "000afde66b33720536a1be302efc07c3cffbae346b1599f164086167b2fe15fc",
    "5139": "eefbc3f6ff4d194694010cf688dc3961fe6f7b919bc5024ae269718ea7e8e45a"
}
STAGED = {
    "Data/Map5022.rxdata": "388dff5bfc9051edab1268d35e0169d7e2344b7ee67d396aaa25407b0c433163",
    "Data/Map5071.rxdata": "9be5053344ce84b87639a609e5bb28c468109ccba0ad60769144c6d31c60c33b",
    "Data/Map5099.rxdata": "60d50391aa96e697d3b8c6c60473a8861550143ccfff674dc765bb127f60bcd0",
    "Data/Map5110.rxdata": "c24f30598ee9a2cfd401f8f164ddb843eb66d7aa9003bdbbc2ce9673ac112b2d",
    "Data/Tilesets.rxdata": "c307746a66ba7dd2bc8b40f3d007028c940aec08daa806ea3f4a3717c7ec1903",
    "PBS/trainer_types_kalos_post_viola.txt": "e85b0c323cde4ee90c84be6c44980cadb91a66d95d7c5d6537e8be4b9d78ef0d",
    "PBS/trainers_kalos_post_viola.txt": "636409700b7abe91312688cedf77293e2936e4595703c7c821e44ddd3b4a8feb",
    "Plugins/KalosCamphrier.rb": "4f40d80445471f8a4818483f7f27426e0894a21cc9510fd7d8c6e45ac4ee263b"
}
OWNED = (5022,5071,5099,5110)
STAGE = "Data/blue-mapid-kalos-r05-stage"
WITNESS = "Data/blue-mapid-kalos-r05-proof.txt"
ERROR = "Data/blue-mapid-kalos-r05-native-error.txt"
READY = "Data/blue-kalos-post-viola-ready.txt"
CONTROL = "Data/blue-kalos-opening-battle-ready.txt"
INDEX = "Data/MapInfos.rxdata"


def h(raw):
    return sha256(raw).hexdigest()


def signed_main(raw,nonce):
    mar=Marshal(raw)
    rows=mar.read()
    main=[row for row in rows if row[1]==b"Main"]
    need(mar.i==len(raw) and len(main)==1,"Noncanonical installer Main program")
    program=zlib.decompress(main[0][2]).decode("utf-8")
    anchor="    Game.set_up_system"
    need(program.count(anchor)==1 and program.count("PluginManager.runPlugins")==1 and
         program.count("Compiler.main")==1 and "BlueMapIDKalosR05CompileQA" not in program and
         program.index("PluginManager.runPlugins")<program.index("Compiler.main")<program.index(anchor),
         "No ordinary post-compiler engine boundary")
    body=f'''    begin
      raise "R05 nonce mismatch" unless ENV["BLUE_MAPID_KALOS_R05_NATIVE_NONCE"] == "{nonce}"
      load "{STAGE}/KalosWindowsR05CompileQA.rb"
      BlueMapIDKalosR05CompileQA.native_mount!("{nonce}")
    rescue Exception => e
      File.binwrite("{ERROR}",e.full_message)
      exit! 1
    end
    exit
'''
    main[0][2]=RubyString(zlib.compress(program.replace(anchor,body+anchor,1).encode("utf-8")))
    return b"\x04\x08"+dump(rows)


def once(out,raw):
    with plain(out).open("xb") as f:
        f.write(raw)
    need(plain(out).read_bytes()==raw,"Short-lived compiler input changed")


def remove(path):
    for _ in range(25):
        try:
            plain(path).unlink(missing_ok=True)
            return
        except PermissionError:
            time.sleep(.1)
    raise PermissionError("Owned compiler file remained open: "+path.name)


def compile_only(scratch,game,recipe,mesa,head,*,keep_ready=False):
    home=Path(os.environ["LOCALAPPDATA"]).resolve(strict=True)
    need(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and
         os.getenv("RUNNER_ENVIRONMENT")=="github-hosted" and
         os.getenv("GITHUB_REPOSITORY")==REPO and os.getenv("GITHUB_REF")==REF and
         os.getenv("GITHUB_SHA")==head and recipe.parent.parent==home/"BlueMapIDLabSetupCache" and
         scratch==recipe.parent/"scratch" and game.resolve(strict=True).is_relative_to(recipe),
         "Native assembly is only for this hosted disposable Windows run")
    source=scratch/"kalos-windows-r05-candidate"
    manifest=json.loads(plain(source/"receipt.json").read_bytes())
    need(manifest["head"]==head and manifest["tested_r04"]=="571c68ae5cb4aead6a622c17e813e72c532506ea" and
         manifest["candidate_source_only"] and not manifest["r05_mounted"] and
         manifest["overlay_preimages"]==PREIMAGES and
         {k:v for k,v in manifest["staged"].items() if k!=ATLAS}==STAGED,
         "Proven source candidate identity does not match 48593252656")
    actual_payload={rel:plain(source/rel).read_bytes() for rel in [*STAGED,ATLAS]}
    need(all(h(raw)==manifest["staged"][rel] for rel,raw in actual_payload.items()),
         "R05 source changed between topology approval and native compile")
    before={rel:plain(game/rel).read_bytes() for rel in [
        INDEX,"Data/PluginScripts.rxdata","Data/Scripts.rxdata",CONTROL,
        *[f"Data/Map{i}.rxdata" for i in (5000,5001,5002,5003,5004,5005,5006,5007,5008,5009,5010,5106,5109,5111,5112,5139)]
    ]}
    stage=all_parents(game/STAGE)
    stage.mkdir()
    for rel,raw in actual_payload.items():
        if rel!=ATLAS:
            once(stage/Path(rel).name,raw)
    once(stage/"KalosWindowsR05CompileQA.rb",plain(recipe/"qa/mapid_lab/KalosWindowsR05CompileQA.rb").read_bytes())
    once(game/ATLAS,actual_payload[ATLAS])
    nonce=secrets.token_hex(16)
    profile=all_parents(scratch/"kalos-r05-native-build-profile")
    profile.mkdir()
    env={k:v for k,v in os.environ.items() if not any(x in k.upper() for x in ("TOKEN","SECRET","PASSWORD"))}
    for key,label in (("APPDATA","roaming"),("LOCALAPPDATA","local"),("USERPROFILE","user")):
        directory=profile/label
        directory.mkdir()
        env[key]=str(directory)
    env.update(BLUE_MAPID_KALOS_R05_NATIVE_NONCE=nonce,GALLIUM_DRIVER="llvmpipe",ALSOFT_DRIVERS="null")
    short=all_parents(recipe.parent/"run")
    need(not os.path.lexists(short),"Short native root already occupied")
    completed=False
    render=[]
    os.rename(game,short)
    try:
        for name in ("opengl32.dll","libglapi.dll","libgallium_wgl.dll"):
            src=all_parents(mesa/"x64"/name)
            if src.is_file():
                dest=plain(short/name)
                once(dest,src.read_bytes())
                render.append(dest)
        need(any(p.name=="opengl32.dll" for p in render),"Missing verified hosted renderer")
        plain(short/"Data/Scripts.rxdata").write_bytes(signed_main(before["Data/Scripts.rxdata"],nonce))
        logfile=plain(profile/"engine.log")
        with logfile.open("xb") as stream, subprocess.Popen([str(plain(short/"Game.exe"))],
                cwd=short,env=env,stdin=subprocess.DEVNULL,stdout=stream,stderr=subprocess.STDOUT) as proc:
            try:
                code=proc.wait(timeout=400)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
                raise RuntimeError("Native Sycamore compiler timed out") from None
        if (short/ERROR).exists():
            raise ValueError(plain(short/ERROR).read_text(encoding="utf-8",errors="replace")[-3200:])
        need(code==0 and (short/WITNESS).is_file(),
             f"Native Sycamore compiler not completed, exit={code}: "+
             logfile.read_text(encoding="utf-8",errors="replace")[-1600:])
        need(plain(short/WITNESS).read_bytes()==f"{nonce},991,20,219,836,1961,1,1\n".encode("ascii") and
             plain(short/READY).read_bytes()==b"BLUE_KALOS_POST_VIOLA_V1_READY\n",
             "Missing exact native readiness receipt")
        need(all(plain(short/rel).read_bytes()==actual_payload[rel] for rel in (
            ATLAS,"Data/Tilesets.rxdata",*[f"Data/Map{i}.rxdata" for i in OWNED]
        )) and all(plain(short/rel).read_bytes()==raw for rel,raw in before.items()
                   if rel!="Data/Scripts.rxdata"),
            "Candidate mount touched another region or emitted different bytes")
        need(not any(f.is_file() and f.suffix.lower() in {".rxdata",".sav",".save"}
                     for f in profile.rglob("*")),"This second compiler created a save")
        result={"head":head,"source_run":PINNED_RUN,"source_sha":PINNED_HEAD,
                "new_route":5110,"new_palette":219,"lab":5071,"actor":302,
                "ids":991,"legacy_doors":20,"extra_trainer_types":1,"extra_trainers":1,
                "roster":[["BULBASAUR",10],["CHARMANDER",10],["SQUIRTLE",10]],
                "data_hashes":{rel:h(plain(short/rel).read_bytes())
                   for rel in ("Data/trainers.dat","Data/trainer_types.dat")},
                "r05_source_mounted":True,"r05_story_open":False,"r06_mounted":False,
                "battle_played":False,"partner_collected":False,"installer":False,"published":False}
        print("MAPID_WINDOWS_KALOS_R05_SYCAMORE_NATIVE_COMPILED_OK "+json.dumps(result,sort_keys=True),flush=True)
        completed=True
    finally:
        plain(short/"Data/Scripts.rxdata").write_bytes(before["Data/Scripts.rxdata"])
        for target in (*render,short/WITNESS,short/ERROR,
                       *(() if (keep_ready and completed) else (short/READY,))):
            remove(target)
        os.rename(short,game)
