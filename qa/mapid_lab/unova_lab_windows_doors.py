"""Mount the validated Unova Lab package in disposable Windows Actions only."""
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import sys

from verify_fixture import loads
from projection import map_file
from geometry_compose import serialize
from hoenn_lab_author_stage import put
from unova_lab_projection import QA, SEQUENCE
from build_johto_events import EVENT_CLASSES, event_page, ruby
from compile_sinnoh_playable_j04 import passable_point
from prepare_sinnoh_nine_original_j11c import proposal
import unova_original_opening as opening
from windows_boot import DONOR, need, patch

IDS = set(range(4000,4007))
MARKER = "MAPID_UNOVA_UR02_NATIVE_SEVEN_MAPS_TWELVE_DOORS_OK"


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


CONTROL={"Data/MapInfos.rxdata","Data/Tilesets.rxdata"}
NAME="BlueLab_UnovaOpening"
CFG="Data/blue-mapid-ur02-config.dat"
JOURNEY=(0,1,2,3,2,4,5,6,5,4,2,1,0)


def stage(stock, out):
    candidate=json.loads((QA/"unova_lab_candidate.json").read_bytes())
    draft={r["symbol"]:r["id"] for r in candidate["maps"] if r["source"]=="authored_opening"}
    require_ids=[draft[s] for s in SEQUENCE]
    need(require_ids==list(range(4000,4007)) and set(draft)==set(SEQUENCE) and not out.exists(),
         "wrong scoped Unova registry")
    base_info=loads((stock/"Data/MapInfos.rxdata").read_bytes())
    base_tiles=loads((stock/"Data/Tilesets.rxdata").read_bytes())
    need(len(base_info)==207 and IDS.isdisjoint(base_info),"stock maps or Unova IDs overlap")
    common=loads((stock/"Data/CommonEvents.rxdata").read_bytes())
    for evt in common:
        if evt is None:
            continue
        for cmd in evt.attrs["@list"]:
            code=cmd.attrs["@code"]
            args=cmd.attrs["@parameters"]
            need(not (code==201 and len(args)>1 and args[0]==0 and args[1] in IDS),"stock reference collides with Unova")
    from copy import deepcopy
    infos,tiles=deepcopy(base_info),deepcopy(base_tiles)
    sources, manifest=opening.generate()
    tid=len(tiles)
    tile=proposal("J10A_INTERIORS",manifest["tileset_sha256"],tid)
    tile.attrs.update({"@name":NAME.encode("ascii"),"@tileset_name":NAME.encode("ascii")})
    tiles.append(tile)
    files={"Graphics/Tilesets/"+NAME+".png":sources["BlueOriginalOpening.png"]}
    worlds,doors={},[]
    order=max(item.attrs["@order"] for item in infos.values())
    for i,symbol in enumerate(SEQUENCE):
        dst=draft[symbol]
        row=manifest["maps"][symbol]
        world=loads(sources[row["file"]])
        need(world.attrs["@events"]=={},"non-authored door in opening geometry")
        world.attrs["@tileset_id"]=tid
        infos[dst]=ruby("RPG::MapInfo",name=symbol.encode("ascii"),parent_id=0,
                        order=order+i+1,expanded=False,scroll_x=0,scroll_y=0)
        for n,door in enumerate(row["candidate_doors"],start=1):
            target=draft[door["destination"]]
            x,y=door["threshold"]; arrival=list(door["arrival"])
            passable_point(world,tiles,x,y)
            page=event_page(warp=(target,*arrival),touch=True)
            world.attrs["@events"][n]=ruby("RPG::Event",id=n,name=f"Unova QA door {n}".encode("ascii"),
                                          x=x,y=y,pages=[page])
            doors.append({"source":dst,"event":n,"threshold":[x,y],"destination":target,"arrival":arrival})
        worlds[dst]=world
        files["Data/"+map_file(dst)]=serialize(world,EVENT_CLASSES)
    thresholds={(r["source"],*r["threshold"]) for r in doors}
    need(len(doors)==len(thresholds)==12 and set(worlds)==IDS,"incomplete geometry or door table")
    for row in doors:
        target=row["destination"]
        need((target,*row["arrival"]) not in thresholds,"arrival loops into another door")
        passable_point(worlds[target],tiles,*row["arrival"])
    files["Data/MapInfos.rxdata"]=serialize(infos)
    files["Data/Tilesets.rxdata"]=serialize(tiles)
    cfg={"ids":require_ids,"journey":[require_ids[i] for i in JOURNEY],"doors":doors,"spawn":[4000,8,6]}
    def rub(v):
        if isinstance(v,str):
            return v.encode("ascii")
        if isinstance(v,list):
            return [rub(x) for x in v]
        if isinstance(v,dict):
            return {rub(k):rub(x) for k,x in v.items()}
        return v
    files[CFG]=serialize(rub(cfg))
    need(all(infos[k]==v for k,v in base_info.items()) and tiles[:len(base_tiles)]==base_tiles,"stock table changed")
    for rel,raw in files.items():
        need(rel in CONTROL or not (stock/rel).exists(),f"mount would overwrite {rel}")
        put(out,rel,raw)
    need(all((out/p).read_bytes()==b for p,b in files.items()),"scratch bytes differ")
    return files,cfg


def run(stock,mesa,receipt):
    runner=Path(os.environ["RUNNER_TEMP"]).resolve()
    stock=stock.resolve(strict=True)
    need(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and stock.parent==runner and
         receipt.parent.resolve()==runner and stock.name=="blue-mapid-donor" and not receipt.exists(),"not isolated Windows QA")
    need(subprocess.check_output(["git","-C",str(stock),"rev-parse","HEAD"],text=True).strip()==DONOR,"unexpected base")
    audit_source=Path(opening.__file__).read_bytes()
    # The exact original generator and 12 reciprocal links are proven by UR01;
    # the Windows worktree may store text as CRLF. Check only normalized source.
    from hoenn_lab_projection import gitblob
    need(gitblob(audit_source.replace(b"\r\n",b"\n"))=="46e03c5cc48998d2c7c1e683eee064038c70ab9d","builder changed")
    original={p:sha(p) for p in (stock/"Data").glob("Map*.rxdata") if re.fullmatch(r"Map[0-9]+\.rxdata",p.name)}
    need(len(original)==207,"unexpected stock map inventory")
    files,cfg=stage(stock,runner/"blue-mapid-ur02-stage")
    for rel,raw in files.items():
        p=stock/rel
        p.parent.mkdir(parents=True,exist_ok=True)
        if rel in CONTROL:
            p.write_bytes(raw)
        else:
            with p.open("xb") as f:
                f.write(raw)
    for name in ("opengl32.dll","libglapi.dll","libgallium_wgl.dll"):
        dll=mesa/"x64"/name
        if dll.is_file():
            shutil.copy2(dll,stock/name)
    need((stock/"opengl32.dll").is_file(),"verified renderer missing")
    profile=runner/"blue-mapid-ur02-profile"
    profile.mkdir()
    for n in ("appdata","localappdata","saves"):
        (profile/n).mkdir()
    scripts=stock/"Data/Scripts.rxdata"
    scripts.write_bytes(patch(scripts.read_bytes(),Path(__file__).with_name("unova_lab_native_doors.rb").read_bytes()))
    nonce=secrets.token_hex(12)
    env={k:v for k,v in os.environ.items() if not any(x in k.upper() for x in ("TOKEN","SECRET"))}
    env.update(BLUE_MAPID_PROFILE=str(profile),BLUE_MAPID_NONCE=nonce,APPDATA=str(profile/"appdata"),
               LOCALAPPDATA=str(profile/"localappdata"),USERPROFILE=str(profile),GALLIUM_DRIVER="llvmpipe",ALSOFT_DRIVERS="null")
    with (profile/"native.log").open("xb") as log:
        try:
            rc=subprocess.run([str(stock/"Game.exe")],cwd=stock,env=env,stdin=subprocess.DEVNULL,
                              stdout=log,stderr=subprocess.STDOUT,timeout=300,check=False).returncode
        except subprocess.TimeoutExpired:
            rc="timeout"
    p=profile/"terrain.txt"; status=profile/"stage.txt"
    if rc!=0 or not p.is_file():
        raise RuntimeError(f"Unova native walk failed ({rc}): " +
                           (status.read_text(encoding="utf-8",errors="replace") if status.is_file() else "no stage"))
    witness=p.read_text().split(",")
    need(witness[:14]==[nonce,*map(str,cfg["journey"])] and len(witness)==26 and
         all(int(x)>0 for x in witness[14:]),"wrong native witness")
    need(not list((profile/"saves").iterdir()) and all(sha(path)==v for path,v in original.items()) and
         all((stock/rel).read_bytes()==raw for rel,raw in files.items()),"native proof changed map files or saved")
    report={"marker":MARKER,"map_ids":cfg["ids"],"journey":cfg["journey"],
            "native_door_transfers":len(cfg["doors"]),"native_steps":sum(map(int,witness[14:])),
            "stock_maps_unchanged":207,"quest_or_encounter_tested":False,"saves_written":False,
            "commit":os.environ["GITHUB_SHA"]}
    with receipt.open("x",encoding="utf-8") as f:
        json.dump(report,f,indent=2)
        f.write("\n")
    print(MARKER,"maps=7 doors=12 steps="+str(report["native_steps"]))


if __name__=="__main__":
    run(*(Path(p) for p in sys.argv[1:]))
