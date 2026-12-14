"""Compose four approved annexes without adding MapIDs or opening doors."""
import argparse
from hashlib import sha256
from pathlib import Path
from PIL import Image
from mount_unova_independent_geometry import ROOT, read_json, need, points, route, box, inside, mount_image
from mount_unova_shared_interiors_static import child
from mount_unova_gate_and_league_sectors_static import existing, checked_art, checked_json
from mount_unova_three_approved_corridors import compiled as pinwheel_main
from mount_unova_city_and_yard_static import compiled as cold_main
from mount_unova_midwestern_cities_static import compiled as castelia_main

SPECS={
    "pinwheel":(4044,"pinwheel_forest","Pinwheel Forest","pinwheel-exterior-v1",(44,45),
                "pinwheel",pinwheel_main,("pinwheel-interior-v1",)),
    "cold":(4015,"cold_storage","Cold Storage","cold-storage-yard-v1",(40,20),
            "cold-yard",cold_main,("cold-storage-warehouse-v1","cold-storage-plasma-container-v1")),
    "castelia":(4010,"castelia_city","Castelia","castelia-v1",(74,66),
                "castelia",castelia_main,("castelia-plasma-v1",)),
}
def annex(archive,slug,case,mid,key):
    m,=[e for e in read_json(archive/"manifest.json")["maps"] if e["slug"]==slug]
    ref=m["geometry"]
    root=archive if ref.get("staged_file") else ROOT
    g=checked_json(child(root,ref.get("staged_file") or m["github_approval_geometry"]["geometry_path"]),ref["sha256"])
    art,=m["art"]
    need(g["art_sha256"]==art["sha256"],"Annex geometry no longer names the approved art")
    im=checked_art(archive,art,tuple(art["dimensions_px"]))
    w,h=im.width//32,im.height//32
    need(im.size==(w*32,h*32),"Invalid annex pixel grid")
    if case=="pinwheel":
        reg=g["registry"]
        need(reg["complex_legacy_id"]==mid and reg["complex_symbol"]==key and
             reg["same_logical_registry_as_exterior"] and not reg["independent_id_allocated"],
             "Pinwheel interior is not the known shared sector")
    elif case=="cold":
        reg=g["registry_evidence"]
        need((reg["map_id"],reg["registry_key"],reg["scope"])==(mid,key,"complex_only") and g["map_id"] is None,
             "Cold Storage room does not belong to the same complex")
    else:
        proof=(ROOT/"qa/unova_campaign/un04_castelia_hideout_layout.py").read_text()
        dg=read_json(ROOT/"qa/mapid_lab/unova-castelia-v1-geometry.json")
        need(g["mapid"] is None and g["registry"]["hideout_not_registered"] and
             dg["history"]["legacy_hideout_interior_same_id"]["id"]==mid and
             '["reserved_read_only"]["castelia"]==4010' in proof and '"castelia_id_reference":4010' in proof,
             "Original Castelia annex is not bound to this city")
    def allowed(x,y):
        X,Y=x*32,y*32
        if case=="pinwheel":
            return box(X,Y,(1286,380,1379,595)) and inside(X,Y,g["road_px"])
        if case=="castelia":
            p=g["geometry"]
            return box(X,Y,(214,215,291,282)) and box(X,Y,p["open_middle_visual_bbox"]) and box(
                 X,Y,p["floor"]) and not box(X,Y,p["north_inactive_blue_elevator"])
        p=g["reference_coordinate_space"]
        k=g["original"]["uniform_comparison_scale"]
        dx,dy=g["original"]["canvas_offset_px"]
        X,Y=(X-dx)/k,(Y-dy)/k
        if slug.endswith("-warehouse-v1"):
            return box(X,Y,(102,434,199,484)) and inside(X,Y,p["floor"]) and not any(
                inside(X,Y,v) for v in p["ice_patches"].values()) and not any(
                box(X,Y,v[:4]) for v in p["container_placements"].values())
        return box(X,Y,(56,185,104,259)) and inside(X,Y,p["floor"]) and not any(
            box(X,Y,v) for v in [p["rear_ice_bank_bbox"]]+p["side_frost_areas"]+p["scattered_blocks"])
    dry=points(w,h,lambda x,y: 1<x<w-1 and 1<y<h-1 and allowed(x,y))
    need(len(dry)>=4 and len(route(dry,min(dry)))==len(dry),"Dry annex mask did not connect")
    return slug,im,dry,min(dry),art["sha256"],None

def compose(case,archive,stock,work):
    mid,key,title,slug,grid,main_case,mask,subs=SPECS[case]
    key="unova:bw:"+key
    reg=read_json(ROOT/"qa/mapid_lab/extended_registry.json")["maps"]
    need([a for a,b in reg.items() if b["id"]==mid]==[key] and reg[key]["owner"]=="unova" and
         reg[key]["state"]=="reserved","MapID parent no longer reserved or is duplicated")
    items=[existing(archive,slug,grid,main_case,mask)]+[annex(archive,s,case,mid,key) for s in subs]
    W=max(im.width//32 for _,im,*_ in items)+4
    H=sum(im.height//32+3 for _,im,*_ in items)+1
    canvas=Image.new("RGBA",(W*32,H*32))
    y=2
    open_cells=set()
    receipt=[]
    for slug,im,local,spawn,digest,_ in items:
        x=(W-im.width//32)//2
        rect=(x*32,y*32,x*32+im.width,y*32+im.height)
        canvas.paste(im,rect[:2])
        need(canvas.crop(rect).tobytes()==im.tobytes(),"Montage changed approved art")
        translated={(a+x,b+y) for a,b in local}
        need(not translated&open_cells,"Two sector collision masks overlap")
        open_cells.update(translated)
        receipt.append({"sector":slug,"crop_px":rect,"source_sha256":digest,
                        "spawn":(spawn[0]+x,spawn[1]+y),"dry_cells":len(local)})
        y+=im.height//32+3
    need(all(len(route(open_cells,q["spawn"]))==q["dry_cells"] for q in receipt),"Sector leakage")
    return mount_image(mid,title,canvas,open_cells,receipt[0]["spawn"],{"sectors":receipt,"new_mapids":0,
        "digest_kind":"rgba_canvas_bytes","plasma_activated":False,"doors_opened":0,"ice_rules_changed":False},
        stock,work,sha256(canvas.tobytes()).hexdigest())

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--case",choices=SPECS,required=True)
    for n in ("initial","stock","work"):
        p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    compose(a.case,a.initial,a.stock,a.work)
