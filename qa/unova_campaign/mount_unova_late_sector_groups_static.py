"""Stage approved late BW1 floor groups without opening portals or battles."""
import argparse
from hashlib import sha256
from io import BytesIO
from pathlib import Path

from PIL import Image
from mount_unova_independent_geometry import ROOT, read_json, mount_image, need, points, route, inside, box
from mount_unova_shared_interiors_static import child

GROUPS={
    "twist":(4069,"twist_mountain","Twist Mountain","un06_twist_icirrus_layout.py",
             ('("twist_mountain",4069)','"twist_reservation":4069'),
             {f"unova-twist-mountain-{n}f": bounds for n,bounds in
              ((1,(180,770,284,802)),(2,(188,570,316,608)),(3,(124,698,238,737)))}),
    "elite":(4022,"elite_four","Elite Four","un08_elite_neutral_landings.py",
            ('("elite_four",4022)','"reference_id":4022'),
            {"unova-elite-shauntal":(303,326,435,375),"unova-elite-grimsley":(332,532,397,570),
             "unova-elite-caitlin":(255,1420,416,1485),"unova-elite-marshal":(417,420,513,474)}),
}
ELITE_KEYS={
    "unova-elite-shauntal":("south_entry","upper_platform_octagon"),
    "unova-elite-grimsley":("south_entry","upper_dais"),
    "unova-elite-caitlin":("south_arrival_platform","south_platform_bounds"),
    "unova-elite-marshal":("south_entry","wrestling_ring_outline"),
}

def read_scope(m,archive,group,rect):
    need(m["visual_status"]=="approved" and m["mapid"] is None,"Approved interior metadata changed")
    art,ref=m["png"],m["geometry"]
    gp=child(archive,ref["file"])
    need(sha256(gp.read_bytes()).hexdigest()==ref["sha256"],"Geometry checksum mismatch")
    g=read_json(gp)
    need(g["slug"]==m["slug"] and g["map_id"] is None and g["art_sha256"]==art["sha256"] and
         g["geometry_scope"]=="visual_design_only_not_native_map_data","Invalid visual geometry scope")
    p=g["visual_geometry"]
    raw=child(archive,art["file"]).read_bytes()
    digest=sha256(raw).hexdigest()
    need(digest==art["sha256"],"Approval image mismatch")
    im=Image.open(BytesIO(raw)).convert("RGBA")
    w,h=p["grid"]
    need(im.size==(w*32,h*32)==(art["width_px"],art["height_px"]),"Off-grid interior source")
    if group=="elite":
        p=p["measured_geometry"]
        anchor,area=ELITE_KEYS[m["slug"]]
        a=p["visual_anchors"][anchor]
        dx,dy=(n-m for n,m in zip(a["preview_xy"],a["original_xy"]))
    else:
        p=p["reference_coordinate_space"]
        dx=dy=0
    def allowed(x,y):
        X,Y=x*32-dx,y*32-dy
        if not box(X,Y,rect):
            return False
        if group=="elite":
            q=p[area]
            return box(X,Y,q) if area=="south_platform_bounds" else inside(X,Y,q)
        return any(inside(X,Y,q) for q in p["dry_floor_components"]) and not (
            any(inside(X,Y,q) for q in p["chasm_holes"]) or
            any(box(X,Y,q[:4]) for q in (p["stairs"]+p["portals"])) or
            any(abs(X-a)<d+4 and abs(Y-b)<d+4 for a,b,d in p["rocks"]))
    cand=points(w,h,lambda x,y: 1<x<w-1 and 1<y<h-1 and allowed(x,y))
    walk=max((route(cand,o) for o in sorted(cand)),key=len,default=set())
    need(len(walk)>=3,"Not enough documented dry cells in "+m["slug"])
    return im,walk,digest

def compose(group,late,stock,work):
    mid,token,title,proof,evidence,patches=GROUPS[group]
    registry=read_json(ROOT/"qa/mapid_lab/extended_registry.json")["maps"]
    matches=[k for k,v in registry.items() if v["id"]==mid]
    key="unova:bw:"+token
    need(matches==[key] and registry[key]["owner"]=="unova" and registry[key]["state"]=="reserved",
         "Expected one Unova MapID")
    source=(Path(__file__).parent/proof).read_text()
    need(all(item in source for item in evidence),"Campaign parent association changed")
    approved={m["slug"]:m for m in read_json(late/"index.json")["maps"]}
    rows=[(slug,*read_scope(approved[slug],late,group,rect)) for slug,rect in patches.items()]
    width=max(im.width for _,im,*_ in rows)//32+4
    height=sum(im.height//32+3 for _,im,*_ in rows)+1
    image=Image.new("RGBA",(width*32,height*32))
    y=2
    walk=set()
    sectors=[]
    for slug,im,cells,digest in rows:
        x=(width-im.width//32)//2
        image.paste(im,(x*32,y*32))
        bounds=(x*32,y*32,x*32+im.width,y*32+im.height)
        need(image.crop(bounds).tobytes()==im.tobytes(),"Sector pixels changed in the bundle")
        group_cells={(a+x,b+y) for a,b in cells}
        need(not walk&group_cells,"Overlapping sector collision")
        walk.update(group_cells)
        sectors.append({"slug":slug,"crop_px":bounds,"source_sha256":digest,"spawn":min(group_cells),
                        "dry_cells":len(group_cells),"stair_transfers":0})
        y+=im.height//32+3
    for proof in sectors:
        need(len(route(walk,proof["spawn"]))==proof["dry_cells"],"Cross-sector walking leaked")
    return mount_image(mid,title,image,walk,sectors[0]["spawn"],{"sectors":sectors,"parent_mapid":mid,
        "new_mapids":0,"sector_payloads_verified":len(sectors),"stairs_activated":False,
        "digest_kind":"rgba_canvas_bytes","outside_access_open":False},stock,work,sha256(image.tobytes()).hexdigest())

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--case",choices=GROUPS,required=True)
    for n in ("late","stock","work"):
        p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    compose(a.case,a.late,a.stock,a.work)
