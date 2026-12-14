"""Compose the six approved opening redraws, then reuse the isolated Game.exe probe."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

from mount_unova_r01_v5 import ROOT, geo, need, transfers
from mount_unova_open_seven_static import run as assemble
from server.ruby_marshal import loads
from stage import serialize

sys.path.insert(0,str(ROOT/"qa/mapid_lab"))
import unova_lab_windows_fieldwork as native
from compile_sinnoh_playable_j04 import passable_point

MOUNTS=[4000,4001,4002,4003,4004,4006]

def packed(v):
    if isinstance(v,str): return v.encode("ascii")
    if isinstance(v,list): return [packed(x) for x in v]
    if isinstance(v,dict): return {packed(k):packed(x) for k,x in v.items()}
    return v

def compose(stock,work,archive):
    assemble(stock,work,archive,[4002])
    old=work/"route-baseline/pilot"
    overlay=work/"opening-overlay"
    rec=json.loads((work/"seven-receipt.json").read_text())
    need(rec["mounts"]==MOUNTS and len(rec["links"])==12,"Not the approved six-art pilot")
    cfg=loads((old/native.CFG).read_bytes())
    def unpack(v):
        if isinstance(v,bytes): return v.decode("ascii")
        if isinstance(v,list): return [unpack(x) for x in v]
        if isinstance(v,dict): return {unpack(k):unpack(x) for k,x in v.items()}
        return v
    cfg=unpack(cfg)
    doors={tuple((d["source"],d["event"])):d for d in cfg["doors"]}
    for src,eid,x,y,dst,ax,ay in rec["links"]:
        d=doors[src,eid]
        need(d["destination"]==dst,"Source event destination changed")
        d.update(threshold=[x,y],arrival=[ax,ay])
    cfg["fieldwork"]["check_in"]["approach"]=[9,9]
    cfg["fieldwork"]["deliver_report"]["approach"]=[10,17]
    gx,gy=geo()["gauge"]["draft"]
    cfg["fieldwork"]["read_gauge"]["approach"]=[gx,gy+1]
    cfg["v5_grass"]=[54,10]
    maps={i:loads((overlay/f"Data/Map{i}.rxdata").read_bytes()) for i in cfg["ids"]}
    tiles=loads((overlay/"Data/Tilesets.rxdata").read_bytes())
    start,x,y=cfg["spawn"]
    need(passable_point(maps[start],tiles,x,y),"Spawn blocked")
    for d in cfg["fieldwork"].values():
        need(passable_point(maps[d["map"]],tiles,*d["approach"]),"Station approach blocked")
    town=maps[4002]; event=town.attrs["@events"][3]
    commands=[c.attrs for page in event.attrs["@pages"] for c in page.attrs["@list"]]
    need(any(c["@code"]==111 and c["@parameters"]==[12,b"BlueUnovaOpeningStory.checked_in?"] for c in commands),
         "Pilot starter guard was lost")
    reg=ROOT/"qa/mapid_lab/extended_registry.json"
    extra={"approved_mounts":MOUNTS,"stock_accumula_city_retained":True,"reciprocal_transfers":12,
        "campaign_town_and_travel_npc_touched":False,"campaign_travel_npc_tested":False,
        "registry_sha256":sha256(reg.read_bytes()).hexdigest(),"engine_test_required":True}
    (work/"composed-opening-receipt.json").write_text(json.dumps(extra,indent=2)+"\n")
    return old,overlay,cfg,extra

def fieldwork(stock,mesa,receipt,archive):
    runner=Path(os.environ["RUNNER_TEMP"]).resolve()
    need(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and
         os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-unova-campaign-unified" and stock.resolve().parent==runner,
         "Only approved, isolated Windows QA")
    old,overlay,cfg,extra=compose(stock,runner/"blue-unova-approved-opening",archive)
    # The existing runner creates a clean profile and orchestrates the real
    # engine; replace only its stage bytes and config with the audited bundle.
    def stage(_stock,_out):
        files={rel:(old/rel).read_bytes() for rel in (
            "Data/MapInfos.rxdata","Data/blue-mapid-ur03-story.rb","PBS/encounters_blue_mapid_ur03.txt",
            "Graphics/Tilesets/"+native.NAME+".png")}
        allowed={"Data/Tilesets.rxdata",*(f"Data/Map{i}.rxdata" for i in range(4000,4007))}
        for p in overlay.rglob("*"):
            if not p.is_file(): continue
            rel=p.relative_to(overlay).as_posix()
            need(rel in allowed or rel.startswith("Graphics/Tilesets/"),"Unexpected scratch file: "+rel)
            files[rel]=p.read_bytes()
        need(allowed<=files.keys(),"Incomplete scratch payload")
        files[native.CFG]=serialize(packed(cfg))
        return files,deepcopy(cfg)
    native.stage=stage
    native.apply_approved_v5=lambda *_:extra
    native.run(stock,mesa,receipt,approved=archive)
    result=json.loads(receipt.read_text(encoding="utf-8"))
    need(result["v5_overlay"]["approved_mounts"]==MOUNTS,"Missing approved opening evidence")
    result["marker"]="UNOVA_APPROVED_OPENING_SIX_NATIVE_OK"
    receipt.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print(result["marker"],"six redraws; twelve crossings; two disposable reloads; no campaign release")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("stock","archive","work","mesa","receipt"): p.add_argument("--"+name,type=Path)
    a=p.parse_args()
    if a.work:
        compose(a.stock,a.work,a.archive)
        print("UNOVA_APPROVED_OPENING_SIX_PREFLIGHT_OK")
    else: fieldwork(a.stock,a.mesa,a.receipt,a.archive)
