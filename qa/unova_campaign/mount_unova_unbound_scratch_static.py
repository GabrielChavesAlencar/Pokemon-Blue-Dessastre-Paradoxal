"""Compile five verified interiors in isolated scratch IDs; never reserve or link them."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
from PIL import Image

from audit_unova_unassigned_slots import audit as audit_slots
from prepare_unova_unbound_geometry import prepare, CASES, read_early
from mount_unova_independent_geometry import ROOT, mount_image, need, route
from mount_unova_gate_and_league_sectors_static import late_source

def stage(case,initial,late,stock,work):
    need(os.environ.get("GITHUB_ACTIONS")=="true" and
         os.environ.get("GITHUB_REF")=="refs/heads/qa/mapid-unova-campaign-unified" and
         os.environ.get("GITHUB_REPOSITORY")=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal",
         "Only the isolated Unova branch on GitHub Actions can compile these scratch maps")
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    stock=stock.resolve(strict=True)
    need(stock.parent==tmp and work.resolve().parent==tmp and not work.exists(),
         "Scratch directory must be empty and confined to runner temp")
    work.mkdir()
    slot_path=work/"id-audit.json"
    audit_slots(stock,slot_path)
    slots=json.loads(slot_path.read_text())
    choices=slots["unclaimed_in_scanned_inputs"]
    need(len(choices)>=len(CASES) and choices==sorted(set(choices)),
         "Not enough verified free slots in pinned scratch base")
    mid=dict(zip(CASES,choices))[case]
    need(mid not in (4002,4040,4078),"Protected or already used QA MapID")
    prep=work/"mask.json"
    prepare(case,initial,late,prep)
    rec=json.loads(prep.read_text())
    im,_,digest=late_source(late,case) if case.startswith("unova-") else read_early(initial,case)
    need(digest==rec["art_sha256"] and rec["mapid"] is None and rec["new_teleports"]==0 and rec["new_events"]==0,
         "Seal or signed artwork changed")
    w,h=(im.width+31)//32+4,(im.height+31)//32+4
    out=Image.new("RGBA",(w*32,h*32))
    out.paste(im,(64,64))
    need(out.crop((64,64,64+im.width,64+im.height)).tobytes()==im.tobytes(),"Original art changed")
    cells=set()
    witnesses=[]
    for s in rec["sectors"]:
        x,y=s["source_bounds_px"][:2]
        here={(X+x//32+2,Y+y//32+2) for X,Y in s["review_cells"]}
        need(here and not here&cells,"Scratch sectors overlap")
        cells.update(here)
        witnesses.append((min(here),len(here)))
    need(all(len(route(cells,spawn))==n for spawn,n in witnesses),
         "Each approved floor must remain isolated")
    mount_image(mid,case,out,cells,witnesses[0][0],
        {"scratch_only":True,"id_lease_per_ephemeral_copy":True,"production_mapid":None,
         "parts":rec["sectors"],"candidate_audit":slots["source_revision"],"event_routes_open":False,
         "registry_modified":False,"approved_image_origin_px":[64,64]},stock,work,digest)
    need(sorted(x.name for x in (work/"overlay/Data").glob("Map[0-9]*.rxdata"))==
         [f"Map{mid}.rxdata"],"Scratch assembly touched another map")
    need(sha256((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes()).hexdigest()==
         rec["registry_before_and_after"],"Registry changed")
    print("UNOVA_UNBOUND_SCRATCH_STATIC_OK",case,mid)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--case",choices=CASES,required=True)
    for n in ("initial","late","stock","work"):
        p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    stage(a.case,a.initial,a.late,a.stock,a.work)
