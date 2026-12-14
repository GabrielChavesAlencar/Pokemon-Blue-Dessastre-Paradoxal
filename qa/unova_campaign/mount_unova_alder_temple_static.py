"""Stage the approved Alder drawing inside the existing, sealed League annex."""
import argparse
from hashlib import sha256
from pathlib import Path
from PIL import Image

from mount_unova_independent_geometry import ROOT, need, points, route, box, read_json, mount_image
from mount_unova_frontiers_static import compiled as courtyard_mask
from mount_unova_gate_and_league_sectors_static import existing, league_rows, checked_art

SLUG="unova-liga-templo-alder"

def build(initial,late,stock,work):
    reg=read_json(ROOT/"qa/mapid_lab/extended_registry.json")["maps"]
    key="unova:bw:pokemon_league"
    need([k for k,v in reg.items() if v["id"]==4045]==[key] and reg[key]["owner"]=="unova" and
         reg[key]["state"]=="reserved","League parent no longer has a unique reservation")
    plan=(ROOT/"qa/unova_campaign/un10_alder_annex_layout.py").read_text()
    prior=(ROOT/"qa/unova_campaign/un10_neutral_alder_annex_native.py").read_text()
    need('("pokemon_league",4045)' in plan and '"temporary_maps":[4045]' in prior and
         "no opponents, saves or second encounter" in prior,"Alder shared annex identity changed")
    item,=[m for m in read_json(late/"index.json")["maps"] if m["slug"]==SLUG]
    need(item["mapid"] is None and item["geometry"] is None and item["visual_status"]=="approved",
         "Alder draft geometry or approved scope changed")
    art=item["png"]
    # No separate native coordinates were supplied. Use the pinned source PNG coordinates only.
    need(art["sha256"]=="bf71f3201e61db2f039118c4e51a6ece84c95b95bf18bf7e6056b68eb210d8e1",
         "Reviewed Alder artwork changed")
    im=checked_art(late,art,(854,1087))
    permitted=(394,880,459,1017)
    stairs=(380,777,475,855)
    exit_band=(380,1049,475,1087)
    def allowed(x,y):
        X,Y=int(x*32),int(y*32)
        if not box(X,Y,permitted) or box(X,Y,stairs) or box(X,Y,exit_band):
            return False
        swatches=[im.getpixel((X+a,Y+b)) for a in (-14,-7,0,7,14) for b in (-14,-7,0,7,14)]
        return sum(A==255 and R>=140 and G>=113 and R>B+23 and G>B+9 for R,G,B,A in swatches)>=23
    dry=points(im.width//32,im.height//32,allowed)
    need(len(dry)>=4 and len(route(dry,min(dry)))==len(dry),"The approved lower temple aisle did not validate")
    rows=[existing(initial,"pokemon-league-courtyard-v1",(48,44),"league-yard",courtyard_mask)]
    rows+=league_rows(late)
    rows.append((SLUG,im,dry,min(dry),art["sha256"],None))
    sizes=[((im.width+31)//32,(im.height+31)//32) for _,im,*_ in rows]
    W=max(a for a,b in sizes)+4
    H=sum(b+3 for a,b in sizes)+1
    canvas=Image.new("RGBA",(32*W,32*H))
    walk=set()
    y=2
    record=[]
    for (slug,im,local,spawn,digest,_),(w,h) in zip(rows,sizes):
        x=(W-w)//2
        bounds=(x*32,y*32,x*32+im.width,y*32+im.height)
        canvas.paste(im,bounds[:2])
        need(canvas.crop(bounds).tobytes()==im.tobytes(),"Composing altered approved source pixels")
        translated={(a+x,b+y) for a,b in local}
        need(not translated&walk,"League rooms overlap")
        walk.update(translated)
        record.append({"sector":slug,"approved_sha256":digest,"source_crop_px":bounds,
                       "spawn":(spawn[0]+x,spawn[1]+y),"dry_cells":len(local)})
        y+=h+3
    need(all(len(route(walk,rec["spawn"]))==rec["dry_cells"] for rec in record),"Alder annex can be entered by walking")
    return mount_image(4045,"Liga de Unova",canvas,walk,record[0]["spawn"],{"sectors":record,
        "new_mapids":0,"alder_event":False,"rematch_activated":False,"new_journey_or_return":False,
        "source_projection":"native preview pixels only; no separate geometry claim",
        "stairs_activated":False,"digest_kind":"rgba_canvas_bytes"},stock,work,sha256(canvas.tobytes()).hexdigest())

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--case",choices=("alder",),required=True)
    for n in ("initial","late","stock","work"):
        p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    build(a.initial,a.late,a.stock,a.work)
