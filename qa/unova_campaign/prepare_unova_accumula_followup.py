"""Prove the approved Accumula overlay is limited to the existing pilot corridor."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from PIL import Image

from mount_unova_r01_v5 import need, transfers
from mount_unova_accumula_raster_static import build, MAP
from mount_unova_open_seven_static import CONFIG
from run_unova_approved_opening_batch import compose, MOUNTS
from server.ruby_marshal import loads

def audit(stock,work,archive):
    work.mkdir()
    _,before,_,base=compose(stock,work/"verified-six",archive)
    candidate=work/"candidate"
    build(stock,candidate,archive)
    after=candidate/"opening-overlay"
    rec=json.loads((candidate/"accumula-raster-receipt.json").read_bytes())
    oldlinks=json.loads((work/"verified-six/seven-receipt.json").read_bytes())["links"]
    prior,final=({(r[0],r[4]):r for r in q} for q in (oldlinks,rec["links"]))
    need(len(prior)==len(final)==12 and set(prior)==set(final),"The pilot link graph changed")
    delta={k for k in prior if prior[k]!=final[k]}
    need(delta=={(4004,MAP),(MAP,4004),(MAP,4006),(4006,MAP)},
         "Only the two reciprocal Accumula door pairs may move")
    for mid in (4000,4001,4002,4003):
        path=f"Data/Map{mid}.rxdata"
        need((after/path).read_bytes()==(before/path).read_bytes(),"An upstream map changed")
    for mid in (4004,4006):
        path=f"Data/Map{mid}.rxdata"
        original=loads((before/path).read_bytes())
        revert=deepcopy(loads((after/path).read_bytes()))
        x=[p for _,p in transfers(original) if p[1]==MAP]
        y=[p for _,p in transfers(revert) if p[1]==MAP]
        need(len(x)==len(y)==1,"A reciprocal landing was lost")
        y[0][2:4]=x[0][2:4]
        need(revert==original,"Neighbor differs beyond the Accumula arrival")
    old=loads((before/"Data/Tilesets.rxdata").read_bytes())
    new=loads((after/"Data/Tilesets.rxdata").read_bytes())
    need(len(new)==len(old)+1 and new[:-1]==old,"Shared tileset prefix changed")
    need(rec["mounts"]==sorted(MOUNTS+[MAP]) and
         rec["accumula_n_and_plasma_campaign_events_not_rebound"] and base["campaign_travel_npc_tested"] is False,
         "Accidental campaign activation")
    untouched=sorted(p.relative_to(before).as_posix() for p in (before/"Graphics").rglob("*.png"))
    need(all((before/p).read_bytes()==(after/p).read_bytes() for p in untouched),"A previous atlas changed")
    source=Image.open(archive/CONFIG[MAP]["art"]).convert("RGBA")
    replay=Image.new("RGBA",source.size)
    for i,pg in enumerate(rec["chunks"]):
        p=after/"Graphics/Pictures/UnovaAccumulaQA"/f"{i:03}.png"
        need(sha256(p.read_bytes()).hexdigest()==pg["sha256"],"Page bytes differ")
        replay.paste(Image.open(p),tuple(pg["bounds"][:2]))
    need(replay.tobytes()==source.tobytes(),"Raster reconstruction changed source pixels")
    result={"approved_opening_baseline_native_run":49272598063,"static_candidate_mapids":rec["mounts"],
        "changed_links":sorted(delta),"accumula_image_pages":len(rec["chunks"]),
        "unchanged_nuvema":True,"new_events_enabled":0,"new_destinations_enabled":0,
        "windows_game_exe_run":False,"campaign_changed":False}
    (work/"accumula-followup-receipt.json").write_text(json.dumps(result,indent=2)+"\n")
    print("UNOVA_ACCUMULA_SEVENTH_DRAWING_FOLLOWUP_STATIC_OK",len(final),len(rec["chunks"]))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("stock","work","archive"): p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    audit(a.stock,a.work,a.archive)
