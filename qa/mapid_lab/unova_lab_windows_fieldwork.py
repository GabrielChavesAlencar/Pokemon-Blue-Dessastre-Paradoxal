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
from build_johto_events import EVENT_CLASSES, command, event_page, ruby
from compile_sinnoh_playable_j04 import passable_point
from prepare_sinnoh_nine_original_j11c import proposal
from generate_sinnoh_original_j10a import GRASS
from prepare_sinnoh_nine_original_j11c import decode1, table1
from hoenn_lab_projection import gitblob
import unova_original_opening as opening
from windows_boot import DONOR, need, patch

IDS = set(range(4000,4007))
MARKER = "MAPID_UNOVA_UR03_NATIVE_CANAL_ENCOUNTER_AND_SAVE_OK"


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


CONTROL={"Data/MapInfos.rxdata","Data/Tilesets.rxdata"}
NAME="BlueLab_UnovaOpening"
CFG="Data/blue-mapid-ur03-config.dat"
JOURNEY=(0,1,2,3,2,4,5,6,5,4,2,1,0)


FIELDWORK = {
    opening.LAB: ("check_in", 11, 3),
    opening.ROUTE: ("read_gauge", 18, 13),
    opening.CENTER: ("deliver_report", 10, 4),
}
ENCOUNTERS = ((60, "PATRAT", 2, 3), (40, "LILLIPUP", 2, 3))


def guard_route(page):
    transfer, terminator = page.attrs["@list"]
    transfer.attrs["@indent"] = 1
    prompt = command(355, b"BlueUnovaOpeningStory.block_route")
    prompt.attrs["@indent"] = 1
    page.attrs["@list"] = [
        command(111, 12, b"BlueUnovaOpeningStory.checked_in?"),
        transfer, command(411), prompt, command(412), terminator,
    ]


def fieldwork_event(world, tiles, symbol, map_id):
    action, x, y = FIELDWORK[symbol]
    events = world.attrs["@events"]
    if any((event.attrs["@x"], event.attrs["@y"]) == (x, y) for event in events.values()):
        raise ValueError("Interação do posto sobre uma porta.")
    passable_point(world, tiles, x, y + 1)
    event_id = len(events) + 1
    page = event_page(script=f"BlueUnovaOpeningStory.{action}")
    events[event_id] = ruby("RPG::Event", id=event_id, name=action.encode("ascii"),
                            x=x, y=y, pages=[page])
    return {"map": map_id, "event": event_id, "approach": [x, y + 1]}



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
    tags = decode1(tile.attrs["@terrain_tags"])
    tags[GRASS] = 2
    tile.attrs["@terrain_tags"] = table1(tags)
    tiles.append(tile)
    files={"Graphics/Tilesets/"+NAME+".png":sources["BlueOriginalOpening.png"]}
    story=Path(__file__).with_name("unova_lab_original_canal_story.rb").read_bytes().replace(b"\r\n",b"\n")
    need(gitblob(story)=="c92cb72107049c37ffdc10d1645da8bcb93ebc56","historical canal script changed")
    files["Data/blue-mapid-ur03-story.rb"]=story
    rows=["[4004]","Land,21"]+[",".join(map(str,e)) for e in ENCOUNTERS]
    files["PBS/encounters_blue_mapid_ur03.txt"]=("\n".join(rows)+"\n").encode("ascii")
    worlds,doors,fieldwork={},[],{}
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
            if symbol==opening.NUVEMA and door["destination"]==opening.ROUTE:
                guard_route(page)
            world.attrs["@events"][n]=ruby("RPG::Event",id=n,name=f"Unova QA door {n}".encode("ascii"),
                                          x=x,y=y,pages=[page])
            doors.append({"source":dst,"event":n,"threshold":[x,y],"destination":target,"arrival":arrival})
        if symbol in FIELDWORK:
            name=FIELDWORK[symbol][0]
            fieldwork[name]=fieldwork_event(world,tiles,symbol,dst)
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
    cfg={"ids":require_ids,"journey":[require_ids[i] for i in JOURNEY],"doors":doors,"spawn":[4000,8,6],
         "map_ids":draft,"fieldwork":fieldwork,"encounters":[list(row) for row in ENCOUNTERS]}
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


def apply_approved_v5(stock, runner, files, cfg, approved):
    """Rebuild and authenticate the static overlay against this disposable pilot."""
    sys.path.insert(0, str(opening.ROOT / "qa/unova_campaign"))
    from mount_unova_r01_v5 import compile_overlay, geo
    approved = approved.resolve(strict=True)
    need(approved.parent == runner and approved.name == "unova-r01-v5.png", "unexpected approved source path")
    out = runner / "blue-mapid-r01-v5-overlay"
    proof = compile_overlay(stock, out, approved)
    for rel,digest in proof["candidate_sha256"].items():
        incoming = (out/rel).read_bytes()
        target = stock/rel
        need(hashlib.sha256(incoming).hexdigest() == digest, "overlay hash mismatch: " + rel)
        if rel in proof["changed_base_files"]:
            need(sha(target) == proof["changed_base_files"][rel], "stock changed since static mount: " + rel)
        else:
            need(not target.exists(), "untracked target already exists: " + rel)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(incoming)
        files[rel] = incoming
    for p in geo()["ports"].values():
        outgoing, = [d for d in cfg["doors"] if d["source"]==4004 and d["event"]==p["event"]]
        incoming, = [d for d in cfg["doors"] if d["source"]==p["map"] and d["event"]==p["peer_event"]]
        outgoing["threshold"], incoming["arrival"] = p["draft"]
    gx,gy = geo()["gauge"]["draft"]
    cfg["fieldwork"]["read_gauge"]["approach"] = [gx,gy+1]
    cfg["v5_grass"] = [54,10]
    def rub(v):
        if isinstance(v, str):
            return v.encode("ascii")
        if isinstance(v, list):
            return [rub(x) for x in v]
        if isinstance(v, dict):
            return {rub(k):rub(x) for k,x in v.items()}
        return v
    files[CFG] = serialize(rub(cfg))
    (stock/CFG).write_bytes(files[CFG])
    return proof

def run(stock,mesa,receipt,approved=None):
    runner=Path(os.environ["RUNNER_TEMP"]).resolve()
    stock=stock.resolve(strict=True)
    need(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and stock.parent==runner and
         receipt.parent.resolve()==runner and stock.name=="blue-mapid-donor" and not receipt.exists(),"not isolated Windows QA")
    need(subprocess.check_output(["git","-C",str(stock),"rev-parse","HEAD"],text=True).strip()==DONOR,"unexpected base")
    audit_source=Path(opening.__file__).read_bytes()
    # The exact original generator and 12 reciprocal links are proven by UR01;
    # the Windows worktree may store text as CRLF. Check only normalized source.
    need(gitblob(audit_source.replace(b"\r\n",b"\n"))=="46e03c5cc48998d2c7c1e683eee064038c70ab9d","builder changed")
    original={p:sha(p) for p in (stock/"Data").glob("Map*.rxdata") if re.fullmatch(r"Map[0-9]+\.rxdata",p.name)}
    need(len(original)==207,"unexpected stock map inventory")
    files,cfg=stage(stock,runner/"blue-mapid-ur03-stage")
    for rel,raw in files.items():
        p=stock/rel
        p.parent.mkdir(parents=True,exist_ok=True)
        if rel in CONTROL:
            p.write_bytes(raw)
        else:
            with p.open("xb") as f:
                f.write(raw)
    v5 = apply_approved_v5(stock, runner, files, cfg, approved) if approved else None
    for name in ("opengl32.dll","libglapi.dll","libgallium_wgl.dll"):
        dll=mesa/"x64"/name
        if dll.is_file():
            shutil.copy2(dll,stock/name)
    need((stock/"opengl32.dll").is_file(),"verified renderer missing")
    profile=runner/"blue-mapid-ur03-profile"
    profile.mkdir()
    for n in ("appdata","localappdata","saves"):
        (profile/n).mkdir()
    scripts=stock/"Data/Scripts.rxdata"
    scripts.write_bytes(patch(scripts.read_bytes(),Path(__file__).with_name("unova_lab_native_fieldwork.rb").read_bytes()))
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
    need(p.read_text()==nonce,"wrong compiled engine witness")
    def extract(v):
        if isinstance(v,bytes):
            return v.decode("utf-8")
        if isinstance(v,list):
            return [extract(x) for x in v]
        if isinstance(v,dict):
            return {extract(k):extract(x) for k,x in v.items()}
        return v
    proof=extract(loads((profile/"native-result.dat").read_bytes()))
    name=proof["save_slot_basename"]
    need(re.fullmatch(r"File A\.(?:rxdata|sav)",name,re.I) is not None,"unexpected engine save name: "+repr(name))
    slot=profile/"saves"/name
    names=sorted(x.name for x in slot.parent.iterdir())
    # The stock Auto Multi Save plugin can create its own slot in this
    # initially empty, disposable profile. This is not the slot we reload.
    ext=Path(name).suffix
    allowed={base+suffix for base in (name,"Auto 1"+ext) for suffix in ("",".bak",".backup")}
    need(all(x.is_file() and not x.is_symlink() and x.stat().st_size>100 for x in slot.parent.iterdir()),
         "unexpected file type in disposable save directory")
    need(slot.is_file() and not slot.is_symlink() and slot.stat().st_size>100 and
         names==proof["save_names"] and set(names)<=allowed,
         "unexpected disposable save output: "+repr(names))
    need(proof["windows_game_exe"] is True and proof["visited_map_ids"]==cfg["ids"] and len(proof["doors"])==12 and
         proof["saved_and_reloaded_at"][0]==4006 and proof["route_blocked_without_partner"] is True and
         proof["fieldwork"]=={"partner":"SNIVY","reading":True,"reported":True} and
         proof["wild_encounter"]["slots"]==cfg["encounters"] and proof["wild_encounter"]["selected"],
         "incomplete native behavioral evidence")
    need(all(sha(path)==v for path,v in original.items()) and
         all((stock/rel).read_bytes()==raw for rel,raw in files.items()),"native proof changed authored or stock map")
    report={"marker":MARKER,"native":proof,"stock_maps_unchanged":207,
            "anonymous_save_sha256":sha(slot),"legacy_save_migrated":False,
            "commit":os.environ["GITHUB_SHA"]}
    if v5:
        need(proof["wild_encounter"]["grass"] == cfg["v5_grass"] and
             proof["route_v5_saved_and_reloaded_at"] == [4004, *cfg["v5_grass"]],
             "missing V5 grass and Route 1 save evidence")
        report["marker"] = "UNOVA_R01_V5_NATIVE_CORRIDOR_GAUGE_GRASS_SAVE_OK"
        report["v5_overlay"] = v5
    with receipt.open("x",encoding="utf-8") as f:
        json.dump(report,f,indent=2)
        f.write("\n")
    print(report["marker"],"maps=7 doors=12 quest=1 encounters=2", "native_save_reload=" + str(2 if v5 else 1))


if __name__=="__main__":
    run(*(Path(p) for p in sys.argv[1:]))
