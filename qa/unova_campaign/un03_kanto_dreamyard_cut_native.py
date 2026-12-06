"""Verify removal of the single Dreamyard tree with stock Game_Map collision."""
from hashlib import sha256
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
from tempfile import TemporaryDirectory

from source_inventory import ROOT,require
from stage import serialize
from un01_rival_source import REVISION
from un03_kanto_corridor_draft import source_cases
from un03_kanto_dreamyard_cut_source import source as cut_source
from windows_boot import patch

def fp(path):
    return sha256(path.read_bytes()).hexdigest()

def prove():
    require(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and
            os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-unova-campaign-unified" and
            os.getenv("GITHUB_REPOSITORY")=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
            ROOT==Path(os.environ["GITHUB_WORKSPACE"]).resolve(strict=True),"hosted Unova QA only")
    temp=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    game=temp/"blue-unova-kanto-stock"
    mesa=temp/"blue-unova-kanto-mesa"
    rev=subprocess.check_output(["git","-C",str(game),"rev-parse","HEAD"],text=True,timeout=20).strip()
    require(rev==REVISION and game.resolve(strict=True)==game,"unexpected stock engine")
    data=game/"Data"
    maps={p.name:fp(p) for p in data.glob("Map*.rxdata")}
    require(len(maps)==208,"expected 207 stock maps and one index")
    detached={}
    archive=temp/"blue-unova-un03-frlg.rar"
    report=cut_source(archive,detached_output=detached)
    _,palette=source_cases(archive)
    require(set(detached)=={"closed","open","city"} and report["delta"]==[(1,18,12)],
            "unexpected Cut specimen")
    owned=game/"QA_UnovaKantoCut"
    owned.mkdir()
    nonce=secrets.token_hex(16)
    for name,raw in detached.items():
        (owned/(name+".dat")).write_bytes(raw)
    (owned/"probe.dat").write_bytes(serialize({b"nonce":nonce.encode(),b"palette":palette}))
    for name in ("opengl32.dll","libglapi.dll","libgallium_wgl.dll"):
        source=mesa/"x64"/name
        if source.is_file():
            require(not (game/name).exists(),"would replace donor library")
            shutil.copyfile(source,game/name)
    require((game/"opengl32.dll").is_file(),"headless renderer missing")
    scripts=data/"Scripts.rxdata"
    stock=scripts.read_bytes()
    try:
        scripts.write_bytes(patch(stock,Path(__file__).with_name("un03_kanto_dreamyard_cut_native.rb").read_bytes()))
        with TemporaryDirectory(dir=temp,prefix="blue-unova-kanto-") as td:
            profile=Path(td)
            for name in ("appdata","localappdata","saves"):
                (profile/name).mkdir()
            env={k:v for k,v in os.environ.items() if not any(s in k.upper() for s in ("TOKEN","SECRET","PASSWORD"))}
            env.update(APPDATA=str(profile/"appdata"),LOCALAPPDATA=str(profile/"localappdata"),
                       USERPROFILE=str(profile),BLUE_UNOVA_KANTO_PROFILE=str(profile),BLUE_UNOVA_KANTO_NONCE=nonce,
                       GALLIUM_DRIVER="llvmpipe",ALSOFT_DRIVERS="null")
            with (profile/"engine.log").open("xb") as log:
                done=subprocess.run([str(game/"Game.exe")],cwd=game,env=env,stdin=subprocess.DEVNULL,
                                    stdout=log,stderr=subprocess.STDOUT,timeout=100,check=False)
            proof=profile/"proof.txt"
            if done.returncode or not proof.is_file():
                err=profile/"error.txt"
                raise RuntimeError(err.read_text(encoding="utf-8",errors="replace")[-4500:] if err.is_file()
                                   else (profile/"engine.log").read_text(errors="replace")[-2000:])
            require(proof.read_text().strip()==nonce+",16,25,25,31,31,1" and not any((profile/"saves").iterdir()),
                    "native receipt or save isolation changed")
    finally:
        scripts.write_bytes(stock)
    require({p.name:fp(p) for p in data.glob("Map*.rxdata")}==maps,"stock map data changed")
    print("UNOVA_UN03_KANTO_DREAMYARD_CUT_NATIVE_DETACHED_OK",json.dumps({
        **report,"engine_tested":True,"native_closed_reachable_steps":16,"native_open_return":[25,25],"native_fennel_return":[31,31],
        "registered_stock_maps_unchanged":207,"personal_saves":0,"art_loaded_in_engine":False},sort_keys=True))

if __name__=="__main__":
    prove()
