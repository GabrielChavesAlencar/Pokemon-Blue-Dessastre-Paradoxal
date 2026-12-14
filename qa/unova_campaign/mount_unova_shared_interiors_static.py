"""Compose approved interior sectors on their existing BW1 complex MapIDs."""
import argparse
from hashlib import sha256
from io import BytesIO
from pathlib import Path

from PIL import Image
from mount_unova_independent_geometry import ROOT, read_json, mount_image, need, points, route, inside, box

GROUPS={
    "celestial":(4012,"celestial_tower","Celestial Tower","un06_celestial_tower_layout.py",
                  ('"unova:bw:celestial_tower"','"map_reference":4012','"belfry"'),
                  ("celestial-tower-1f-v1","celestial-tower-2f-v1","celestial-tower-3f-v1",
                   "unova-celestial-tower-4f","unova-celestial-tower-roof")),
    "clay":(4021,"driftveil_gym","Ginásio de Driftveil","",
            (),("driftveil-clay-lobby-v1","driftveil-clay-shaft-v1","driftveil-clay-arena-v1")),
    "chargestone":(4014,"chargestone_cave","Chargestone Cave","un06_chargestone_gallery_layout.py",
                   ('("chargestone_cave",4014)','"map_reference":4014'),
                   ("chargestone-1f-v1","chargestone-b1f-v1")),
}
VISUAL_PATCHES={
    "celestial-tower-1f-v1":(188,339,243,394),
    "celestial-tower-2f-v1":(148,346,205,370),
    "celestial-tower-3f-v1":(238,322,296,353),
    "unova-celestial-tower-4f":(102,323,144,351),
    "unova-celestial-tower-roof":(320,193,379,246),
    "driftveil-clay-lobby-v1":(144,232,177,306),
    "driftveil-clay-shaft-v1":(145,284,206,299),
    "driftveil-clay-arena-v1":(54,68,179,106),
    "chargestone-1f-v1":(73,756,127,854),
    "chargestone-b1f-v1":(525,113,628,135),
}

def child(folder, name):
    path=(folder/name).resolve()
    need(path.is_relative_to(folder.resolve()),"Approved path escaped the archive")
    return path

def load_source(slug, initial,late,single,bulk, mid,key):
    if slug in single:
        item=single[slug]
        ref=item["geometry"]
        root=initial if ref.get("staged_file") else ROOT
        gpath=child(root,ref.get("staged_file") or item["github_approval_geometry"]["geometry_path"])
        art,=item["art"]
        apath=child(initial,art["file"])
        dims=tuple(art["dimensions_px"])
    else:
        item=bulk[slug]
        need(item["visual_status"]=="approved" and item["mapid"] is None,"Late interior approval or scope changed")
        ref=item["geometry"]
        gpath=child(late,ref["file"])
        art=item["png"]
        apath=child(late,art["file"])
        dims=(art["width_px"],art["height_px"])
    need(sha256(gpath.read_bytes()).hexdigest()==ref["sha256"],"Approved geometry checksum changed")
    g=read_json(gpath)
    if slug in single:
        proof=g["registry_evidence"]
        need(g["map_id"] is None and (proof["map_id"],proof["registry_key"],proof["state"])==
             (mid,key,"reserved") and proof["scope"] in ("tower_complex_only","gym_complex_only","cave_complex_only"),
             "A sector does not belong to its one reserved parent")
        v=g
        dx,dy=v["original"]["canvas_offset_px"]
        k=v["original"]["uniform_comparison_scale"]
    else:
        need(mid==4012 and g["slug"]==slug and g["map_id"] is None and
             g["geometry_scope"]=="visual_design_only_not_native_map_data","Wrong archived tower sector")
        v=g["visual_geometry"]
        name,k=("south_gallery_aisle",2) if slug.endswith("-4f") else ("platform_front_stair",1)
        a=v["visual_anchors"][name]
        dx,dy=(n-k*m for n,m in zip(a["preview_xy"],a["original_xy"]))
    data=apath.read_bytes()
    digest=sha256(data).hexdigest()
    need(digest==art["sha256"]==g["art_sha256"],"Sector artwork identity mismatch")
    im=Image.open(BytesIO(data)).convert("RGBA")
    w,h=v["grid"]
    need(im.size==dims==(w*32,h*32),"Sector isn't exactly 32px-grid aligned")
    p=v["reference_coordinate_space"]
    def dry(x,y):
        X,Y=(x*32-dx)/k,(y*32-dy)/k
        if not box(X,Y,VISUAL_PATCHES[slug]):
            return False
        if slug=="driftveil-clay-shaft-v1":
            return box(X,Y,p["catwalks"]["wide_middle"]) and not any(
                box(X,Y,m["b"]) for m in p["visible_lift_faces"].values())
        if slug=="driftveil-clay-arena-v1":
            return inside(X,Y,p["upper_dais_floor"]) and not inside(X,Y,p["only_central_staircase"])
        if slug=="driftveil-clay-lobby-v1":
            return inside(X,Y,p["floor"]) and inside(X,Y,p["central_carpet"]) and not box(X,Y,p["north_lift"])
        if slug.startswith("chargestone"):
            main=p["floor_regions"]["west_floor_loop" if "-1f-" in slug else "northern_crystal_chamber"]
            return inside(X,Y,main) and not any(box(X,Y,(a-d,b-d,a+d,b+d))
                for a,b,d in p["fixed_charged_crystals"]+p["floating_crystals_visual"])
        if slug.endswith("-roof"):
            return inside(X,Y,p["terrace_paving"]) and not (inside(X,Y,p["carpet"]) or
                   box(X,Y,p["stairs_from_4f"]) or inside(X,Y,p["podium_front_stair"]))
        floor=p.get("floor",p.get("circular_floor"))
        return inside(X,Y,floor) and not (p.get("down_stair_opening") and box(X,Y,p["down_stair_opening"])) and not any(
            box(X,Y,(a,b,a+21,b+27)) for a,b in p.get("memorial_top_left_xy",[]))
    local=points(w,h,lambda x,y: 1<x<w-1 and 1<y<h-1 and dry(x,y))
    need(len(local)>=3,"Too few dry cells in "+slug)
    parts=[route(local,point) for point in sorted(local)]
    walk=max(parts,key=len)
    need(len(walk)>=3,"No credible approach in "+slug)
    spawn=min(walk)
    return im,walk,spawn,digest

def compose(group,initial,late,stock,work):
    mid,key,title,source,witnesses,slugs=GROUPS[group]
    full_key="unova:bw:"+key
    records=read_json(ROOT/"qa/mapid_lab/extended_registry.json")["maps"]
    owners=[name for name,v in records.items() if v["id"]==mid]
    need(owners==[full_key] and records[full_key]["state"]=="reserved","Wrong or duplicate central MapID")
    if source:
        text=(Path(__file__).parent/source).read_text()
        need(all(s in text for s in witnesses),"Existing campaign complex witness changed")
    early={m["slug"]:m for m in read_json(initial/"manifest.json")["maps"]}
    final={m["slug"]:m for m in read_json(late/"index.json")["maps"]}
    items=[load_source(s,initial,late,early,final,mid,full_key) for s in slugs]
    w=max(im.width for im,*_ in items)//32+4
    h=sum(im.height//32+3 for im,*_ in items)+1
    image=Image.new("RGBA",(w*32,h*32))
    y0=2
    walk=set()
    sectors=[]
    for slug,(im,local,spawn,digest) in zip(slugs,items):
        ox=(w-im.width//32)//2
        image.paste(im,(ox*32,y0*32))
        region=(ox*32,y0*32,ox*32+im.width,y0*32+im.height)
        need(image.crop(region).tobytes()==im.tobytes(),"Pasting changed the approved source pixels")
        cellset={(x+ox,y+y0) for x,y in local}
        need(not(cellset&walk),"Two collision components overlap")
        walk.update(cellset)
        sectors.append({"slug":slug,"crop_px":region,"source_sha256":digest,"dry_cells":len(local),
                        "spawn":(spawn[0]+ox,spawn[1]+y0),"stair_transfers":0})
        y0+=im.height//32+3
    for item in sectors:
        need(len(route(walk,item["spawn"]))==item["dry_cells"],"Sector leaks to another floor")
    digest=sha256(image.tobytes()).hexdigest()
    return mount_image(mid,title,image,walk,sectors[0]["spawn"],{"sectors":sectors,"parent_mapid":mid,
        "new_mapids":0,"sector_payloads_verified":len(sectors),"stairs_activated":False,
        "digest_kind":"rgba_canvas_bytes","outside_access_open":False},stock,work,digest)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--case",choices=GROUPS,required=True)
    for n in ("initial","late","stock","work"):
        p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    compose(a.case,a.initial,a.late,a.stock,a.work)
