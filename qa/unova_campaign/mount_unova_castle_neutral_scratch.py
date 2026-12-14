"""Compile the nine approved Castle drawings in a closed disposable map, not Map4040."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
from PIL import Image
from audit_unova_unassigned_slots import audit as audit_slots
from mount_unova_gate_and_league_sectors_static import late_source
from mount_unova_independent_geometry import ROOT, mount_image, need, route, read_json
from prepare_unova_reserved_castle_collision import audit as audit_floor
from prepare_unova_unbound_geometry import CASES

def stage(late,stock,work):
    need(os.environ.get("GITHUB_ACTIONS")=="true" and
         os.environ.get("GITHUB_REF")=="refs/heads/qa/mapid-unova-campaign-unified" and
         os.environ.get("GITHUB_REPOSITORY")=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal",
         "This authoring overlay is confined to the Unova GitHub QA runner")
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    stock=stock.resolve(strict=True)
    need(stock.parent==tmp and work.resolve().parent==tmp and not work.exists(),
         "Scratch work must be fresh and confined to runner temp")
    work.mkdir()
    registry=ROOT/"qa/mapid_lab/extended_registry.json"
    fingerprint=sha256(registry.read_bytes()).hexdigest()
    scope=read_json(registry)["maps"]["unova:bw:ns_castle"]
    need(scope["id"]==4040 and scope["state"]=="reserved","Castle reservation changed")
    slot_path=work/"slot-audit.json"
    audit_slots(stock,slot_path)
    ids=read_json(slot_path)["unclaimed_in_scanned_inputs"]
    need(len(ids)>len(CASES) and ids==sorted(set(ids)),"Not enough disposable IDs for a new separate overlay")
    neutral=ids[len(CASES)]  # Disjoint from all five unbound interior overlays.
    need(neutral not in (4002,4040,4078),"Protected or already used QA ID")
    rows=[]
    for sub in ("floors","rooms"):
        proof=work/(sub+".json")
        audit_floor(late,proof,sub)
        rows+=read_json(proof)["review_patches"]
    need(len(rows)==len({x["slug"] for x in rows})==9,"Expected nine distinct approved sectors")
    packs=[]
    xslots=(2,46)
    y=2
    for i in range(0,len(rows),2):
        heights=[]
        for j,s in enumerate(rows[i:i+2]):
            im,_,digest=late_source(late,s["slug"])
            need(digest==s["source_sha256"] and im.width<=42*32,"Wrong approved source or packing overlap")
            packs.append((s,im,xslots[j],y))
            heights.append((im.height+31)//32)
        y+=max(heights)+3
    canvas=Image.new("RGBA",(90*32,y*32))
    walk=set()
    details=[]
    for s,im,x,y in packs:
        bbox=(32*x,32*y,32*x+im.width,32*y+im.height)
        canvas.paste(im,bbox[:2])
        need(canvas.crop(bbox).tobytes()==im.tobytes(),"Packing changed source pixels")
        here={(a+x,b+y) for a,b in s["dry_review_cells"]}
        anchors={(a+x,b+y) for a,b in s["source_anchor_cells_excluded"]}
        need(here and not here&(walk|anchors),"Cells overlap another sector or a visibly sealed anchor")
        walk.update(here)
        details.append({"approval":s["slug"],"source_sha256":s["source_sha256"],"packed_bounds_px":bbox,
                        "spawn":min(here),"dry_cells":len(here),"visual_anchors_sealed":sorted(anchors)})
    need(all(len(route(walk,d["spawn"]))==d["dry_cells"] and
             not (walk&set(d["visual_anchors_sealed"])) for d in details),
         "The neutral overlay can reach another sector or a sealed threshold")
    mount_image(neutral,"Castelo de N – catálogo fechado",canvas,walk,details[0]["spawn"],
        {"castle_registry_reference":4040,"castle_4040_written":False,"production_mapid":None,"sectors":details,
         "entry_enabled":False,"events_enabled":False,"capture_enabled":False,"postgame_return_enabled":False,
         "requires_future_real_map_and_campaign_access_proof":True,"digest_kind":"rgba_canvas_bytes"},
         stock,work,sha256(canvas.tobytes()).hexdigest())
    data=work/"overlay/Data"
    need(sorted(x.name for x in data.glob("Map[0-9]*.rxdata"))==[f"Map{neutral}.rxdata"] and
         not (data/"Map4040.rxdata").exists() and sha256(registry.read_bytes()).hexdigest()==fingerprint,
         "Protected reservation or map altered")
    print("UNOVA_CASTLE_NINE_APPROVALS_NEUTRAL_SCRATCH_OK",neutral,len(details))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("late","stock","work"):
        p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    stage(a.late,a.stock,a.work)
