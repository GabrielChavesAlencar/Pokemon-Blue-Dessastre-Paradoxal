"""Assemble the approved Lenora basement as a sealed QA sector of Nacrene Gym."""
import argparse
from hashlib import sha256
from pathlib import Path
from PIL import Image
from mount_unova_independent_geometry import ROOT, need, read_json, mount_image, points, route, box, inside
from mount_unova_gate_and_league_sectors_static import existing, checked_json, checked_art
from mount_unova_gym_entrances_static import compiled
from mount_unova_shared_interiors_static import child

def build(initial, stock, work):
    reg=read_json(ROOT/"qa/mapid_lab/extended_registry.json")["maps"]
    key="unova:bw:nacrene_gym"
    need([k for k,v in reg.items() if v["id"]==4036]==[key] and reg[key]["owner"]=="unova" and
         reg[key]["state"]=="reserved","Nacrene Gym complex no longer has a unique QA reservation")
    gate=(ROOT/"qa/unova_campaign/un04_nacrene_library_gate_layout.py").read_text()
    native=(ROOT/"qa/unova_campaign/un04_nacrene_lenora_native.py").read_text()
    need('["gym2"]==4036' in gate and "G_ARRIVAL,LENORA"in gate and
         '"temporary_maps":[4036]' in native and 'BlueUnovaNacreneLenora.play' in native,
         "Prior library/Lenora shared-map evidence changed")
    library=existing(initial,"nacrene-library-v1",(25,35),"nacrene-library",compiled)
    item,=[r for r in read_json(initial/"manifest.json")["maps"] if r["slug"]=="nacrene-lenora-v1"]
    ref=item["geometry"]
    root=initial if ref.get("staged_file") else ROOT
    g=checked_json(child(root,ref.get("staged_file") or item["github_approval_geometry"]["geometry_path"]),ref["sha256"])
    art,=item["art"]
    need(g["mapid"] is None and g["registry"]["independent_mapid_verified"] is False and
         g["registry"]["excluded_library_id"]==4036 and g["registry"]["excluded_museum_id"]==4037 and
         g["art"]["raw_sha256"]==art["sha256"] and g["art"]["reference_xy_scale"]==2,
         "The art must not be assigned a distinct or replacement MapID")
    im=checked_art(initial,art,(416,704))
    p=g["source_xy_geometry"]
    def clear(x,y):
        X,Y=x*16,y*16
        return box(X,Y,(82,245,132,297)) and inside(X,Y,p["arena_outline"]) and not any(
            box(X,Y,b) for b in [p["rug_bbox"],p["south_tread_bbox"],p["south_rail_west_bbox"],
                                  p["wide_internal_stair_bbox"],*p["two_vitrines_bbox"]])
    dry=points(13,22,clear)
    need(len(dry)>=6 and len(route(dry,min(dry)))==len(dry),"Arena dry witness disconnected")
    canvas=Image.new("RGBA",(29*32,64*32))
    all_cells=set()
    sectors=[]
    for (slug,im,cells,spawn,digest,_),(x,y) in zip([library,("nacrene-lenora-v1",im,dry,
            min(dry),art["sha256"],None)],[(2,2),(8,40)]):
        bbox=(32*x,32*y,32*x+im.width,32*y+im.height)
        canvas.paste(im,bbox[:2])
        need(canvas.crop(bbox).tobytes()==im.tobytes(),"Approved sector pixels changed")
        here={(a+x,b+y) for a,b in cells}
        need(not here&all_cells,"Nacrene sectors overlap")
        all_cells.update(here)
        sectors.append({"slug":slug,"bounds":bbox,"approved_sha256":digest,"dry_cells":len(here),
                        "spawn":(spawn[0]+x,spawn[1]+y)})
    need(all(len(route(all_cells,s["spawn"]))==s["dry_cells"] for s in sectors),
         "Library could reach the basement without the shelf puzzle")
    return mount_image(4036,"Ginásio de Nacrene: biblioteca e subsolo fechados",canvas,all_cells,
        sectors[0]["spawn"],{"sectors":sectors,"new_mapids":0,"arena_independent_mapid":None,
        "museum_changed":False,"shelf_gate_open":False,"new_transfers":0,"new_events":0,
        "release":False,"digest_kind":"rgba_canvas_bytes"},stock,work,sha256(canvas.tobytes()).hexdigest())

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--case",choices=("lenora",),required=True)
    for name in ("initial","stock","work"):
        p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    build(a.initial,a.stock,a.work)
