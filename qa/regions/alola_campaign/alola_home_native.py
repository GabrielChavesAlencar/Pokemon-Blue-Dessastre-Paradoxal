"""Hosted Windows probe of sealed Map6027. Never starts or edits a personal save."""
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

from alola_home_layout import PATH, compose
from alola_home_compile import SHEET, SHA, FRLG_SLOT, attr_table, compile_source
from al00_baseline import ROOT, require
from server.ruby_marshal import RubyObject, loads, text
from scripts.official_rules.prepare_restore import Marshal, RubyString, dump
from stage import serialize

REF = "refs/heads/qa/mapid-alola-campaign-unified"
CASE = "ALOLA_AL01E_HOME_6027_NATIVE_WALK_OK"
BASE = "ALOLA_AL01E_STOCK_BASELINE_OK"
DELTAS = {2:(0,1),4:(-1,0),6:(1,0),8:(0,-1)}


def path(start, goal, floor):
    todo, prev = deque([start]), {start: None}
    while todo and goal not in prev:
        x, y = todo.popleft()
        for d, (dx,dy) in DELTAS.items():
            p = x+dx,y+dy
            if p in floor and p not in prev:
                prev[p] = ((x,y),d)
                todo.append(p)
    require(goal in prev, "broken movement itinerary")
    acc = []
    while goal != start:
        nxt = goal
        goal, d = prev[goal]
        acc.append((1,d,*nxt))
    return acc[::-1]


def itinerary(doc):
    compose(doc)
    floor = {(x,y) for y,row in enumerate(doc["grid"]) for x,c in enumerate(row) if c=="."}
    anchor = {k:tuple(p) for k,p in doc["anchor"].items()}
    start=point=anchor["bedroom_spawn"]
    out=[]
    for goal, denied in [
        (start,4), (anchor["bedroom_exit"],None), (anchor["family_room"],None),
        (anchor["kitchen_approach"],8), (anchor["front_door_approach"],2), (start,None)
    ]:
        out.extend(path(point,goal,floor))
        point=goal
        if denied:
            dx,dy=DELTAS[denied]
            require((point[0]+dx,point[1]+dy) not in floor,"blocked control is floor")
            out.append((0,denied,*point))
    require(point==start and sum(row[0]==0 for row in out)==3 and len(out)>40,
            "itinerary misses proof cases")
    return out


def sha(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def snap(data):
    maps={}
    for p in data.iterdir():
        if re.fullmatch(r"Map[0-9]+\.rxdata",p.name,re.IGNORECASE):
            key=p.name.casefold()
            require(not p.is_symlink() and key not in maps,"aliased or duplicate map")
            maps[key]=sha(p)
    return maps


def inject(raw):
    m=Marshal(raw)
    rows=m.read()
    mains=[row for row in rows if row[1]==b"Main"]
    require(len(mains)==1 and m.i==len(raw),"unrecognized Scripts archive")
    script=zlib.decompress(mains[0][2]).decode("utf8")
    hook="    Game.set_up_system"
    require(script.count(hook)==1,"unexpected startup hook")
    probe="""    begin
      load "Data/alola_home_native.rb"
      AlolaHomeNative.run
    rescue Exception => e
      File.binwrite("Data/alola-home6027-error.txt",e.full_message)
      exit! 1
    end
    exit
"""
    mains[0][2]=RubyString(zlib.compress(script.replace(hook,probe+hook).encode("utf8")))
    return b"\x04\x08"+dump(rows)


def boot(game, profile, phase, expected, common, attempts, *, timeout=210):
    data=game/"Data"
    passfile=data/f"alola-home6027-{phase}.txt"
    error=data/"alola-home6027-error.txt"
    require(not passfile.exists() and not error.exists(),"stale native evidence")
    for i in range(attempts):
        with (profile/f"{phase}-{i}.log").open("xb") as log:
            proc=subprocess.Popen([str(game/"Game.exe")],cwd=game,stdin=subprocess.DEVNULL,
                                  stdout=log,stderr=subprocess.STDOUT,
                                  env=dict(common,BLUE_ALOLA_HOME6027_PHASE=phase))
            try:
                code=proc.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
                raise RuntimeError(f"Game.exe timed out in {phase}")
        if error.exists():
            raise RuntimeError(error.read_text(encoding="utf8",errors="replace")[-12000:])
        tail=(profile/f"{phase}-{i}.log").read_text(encoding="utf8",errors="replace")[-8000:]
        require(code==0,f"Game.exe failed in {phase} ({code}):\n{tail}")
        if passfile.exists():
            require(passfile.read_text(encoding="ascii")==expected,"native receipt did not match")
            return
    raise RuntimeError(f"native {phase} receipt absent:\n{tail}")


def validate_palette(data, source):
    old=loads((data/"Map278.rxdata").read_bytes())
    idx=old.attrs["@tileset_id"]
    dst=loads((data/"Tilesets.rxdata").read_bytes())[idx].attrs
    name=text(dst["@tileset_name"])
    require(name in (SHEET,"Kanto_"+SHEET) or name.endswith("_"+SHEET),
            f"compiled map 278 not using Kanto Interior general: {name}")
    src=loads((source/"Data/Tilesets.rxdata").read_bytes())[FRLG_SLOT].attrs
    require(sha(data.parent/"Graphics/Tilesets"/(name+".png"))==SHA,"destination Kanto artwork differs")
    for key in ("@passages","@priorities","@terrain_tags"):
        left,right=attr_table(src,key),attr_table(dst,key)
        for t in (760,542,416):
            require(left[t]==right[t],f"remapped palette collision or priority differs: {key}/{t}")
    return idx


def main():
    require(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and
            os.getenv("RUNNER_ENVIRONMENT")=="github-hosted" and
            os.getenv("GITHUB_REPOSITORY")=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
            os.getenv("GITHUB_REF")==REF, "Alola home probe is hosted-Windows/branch-only")
    runner=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    legacy=(ROOT/"alola-native-harness").resolve(strict=True)
    source=(legacy/".blue-work/frlg-source/Essentials FRLG").resolve(strict=True)
    require(legacy.parent==ROOT and source.is_relative_to(legacy),"bad checkout/source")
    game=runner/"blue-alola-home6027-runtime"
    profile=runner/"blue-alola-home6027-profile"
    original=legacy/".blue-work/kanto-mapid-reindexed-178"
    receipt=runner/"blue-alola-home6027-baseline.json"
    require(not game.exists() and not profile.exists() and not receipt.exists(),"reuse of scratch paths")
    original_data=original/"Data"
    original_hash=snap(original_data)
    protected={name:sha(original_data/name) for name in ("MapInfos.rxdata","Tilesets.rxdata","Scripts.rxdata")}
    require(len(original_hash)==385 and "map278.rxdata" in original_hash,"unexpected harness map set")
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
    scripts=data/"Scripts.rxdata"
    scripts.write_bytes(inject(scripts.read_bytes()))
    nonce=secrets.token_hex(12)
    env={k:v for k,v in os.environ.items() if not any(w in k.upper() for w in ("TOKEN","SECRET"))}
    env.update(APPDATA=str(profile/"appdata"),LOCALAPPDATA=str(profile/"local"),USERPROFILE=str(profile/"home"),
               BLUE_ALOLA_HOME6027_PROFILE=str(profile),BLUE_ALOLA_HOME6027_NONCE=nonce,
               GALLIUM_DRIVER="llvmpipe",ALSOFT_DRIVERS="null")
    boot(game,profile,"baseline",f"{nonce},{BASE},278",env,2)
    palette=validate_palette(data,source)
    infos=data/"MapInfos.rxdata"
    stock_index=loads(infos.read_bytes())
    stock=snap(data)
    stock_palette=sha(data/"Tilesets.rxdata")
    require(set(stock)==set(original_hash) and 6027 not in stock_index and 6010 not in stock_index
            and "map6027.rxdata" not in stock,"baseline includes unexpected Alola maps")
    doc=json.loads(PATH.read_text(encoding="utf8"))
    layout=compile_source(source,doc)
    require((layout["neutral_floor"],layout["full_wall"],layout["placeholder_furniture_blocker"])==(760,542,416),
            "source tile roles changed from AL01d; review explicitly")
    payload=compile_source(source,doc,palette,return_bytes=True)
    target=data/"Map6027.rxdata"
    with target.open("xb") as f:
        f.write(payload)
    entry=RubyObject("RPG::MapInfo",{"@name":b"[Alola QA] Casa inicial","@parent_id":0,
        "@order":max(o.attrs["@order"] for o in stock_index.values())+1,"@expanded":False,"@scroll_x":0,"@scroll_y":0})
    infos.write_bytes(serialize({**stock_index,6027:entry}))
    seen=loads(infos.read_bytes())
    require(set(seen)==set(stock_index)|{6027} and all(seen[k]==v for k,v in stock_index.items()),
            "baseline MapInfos altered")
    route=itinerary(doc)
    (data/"alola-home6027-itinerary.txt").write_text("".join(" ".join(map(str,row))+"\n" for row in route),encoding="ascii")
    moves=sum(row[0] for row in route)
    boot(game,profile,"walk",f"{nonce},{CASE},6027,{moves},3",env,1)
    require(snap(data)=={**stock,"map6027.rxdata":hashlib.sha256(payload).hexdigest()}
            and loads(infos.read_bytes())==seen and sha(data/"Tilesets.rxdata")==stock_palette
            and not any((profile/"saves").iterdir()),"copy baseline, palette or saves changed")
    require(snap(original_data)==original_hash and
            all(sha(original_data/k)==v for k,v in protected.items()),"untouched harness baseline changed")
    receipt.write_text(json.dumps({"marker":CASE,"map":6027,"moves":moves,"blocked":3,"old_maps":len(stock),
                      "stock_preserved":True,"destination_palette":palette,"save_files":0,
                      "released":False,"routes_opened":0},sort_keys=True)+"\n",encoding="utf8")
    print(receipt.read_text(encoding="utf8"))
    print(CASE)


if __name__=="__main__":
    main()
