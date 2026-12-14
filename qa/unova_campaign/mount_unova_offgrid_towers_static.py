"""Stage exact off-grid Dragonspiral and Relic art on two parent IDs."""
import argparse
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from PIL import Image

from mount_unova_independent_geometry import ROOT, read_json, mount_image, need, points, route, box
from mount_unova_shared_interiors_static import child

GROUPS={
    "dragonspiral":(4017,"dragonspiral_tower","Dragonspiral Tower","un07_dragonspiral_full_layout.py",
                   ('"unova:bw:dragonspiral_tower"','"map_reference":4017'),
                   {f"unova-torre-dragonspiral-{i}f":p for i,p in enumerate((
                       ((326,164,345,338),"green"),
                       ((164,353,334,384),"green"),
                       ((24,445,135,480),"gold"),
                       ((204,416,304,470),"gold"),
                       (None,None),   # Thin ring and gaps; artwork only, no collision claim.
                       ((126,391,347,562),"gold"),
                       ((398,355,467,408),"gold"),
                   ),1)}),
    "relic":(4046,"relic_castle","Relic Castle","un07_relic_castle_neutral_layout.py",
             ('"relic_castle"',"4046"),
             {f"unova-castelo-relic-{n}":(p,"sand") for n,p in (
                 ("1f",(332,192,468,275)),
                 ("b1f",(251,162,390,181)),
                 ("b2f",(69,155,207,217)),
                 ("b3f",(350,157,480,216)),
                 ("b4f",(352,217,424,281)),
                 ("b5f",(322,320,458,422)),
             )}),
}

def read_patch(m,archive,reviewed,color):
    need(m["visual_status"]=="approved" and m["mapid"] is None,"Visual approval or prior MapID status changed")
    art,proof=m["png"],m["geometry"]
    raw=child(archive,art["file"]).read_bytes()
    authored=child(archive,proof["file"])
    need(sha256(authored.read_bytes()).hexdigest()==proof["sha256"],"Approved geometry SHA changed")
    g=read_json(authored)
    digest=sha256(raw).hexdigest()
    need(digest==art["sha256"]==g["art_sha256"] and g["slug"]==m["slug"] and g["map_id"] is None and
         g["geometry_scope"]=="visual_design_only_not_native_map_data","Wrong approved drawing")
    v=g["visual_geometry"]
    need(v.get("native_material_grid")==32 and ("geometric_primitives" in v or "wings" in v),
         "No traced geometry for the raw art")
    image=Image.open(BytesIO(raw)).convert("RGBA")
    need(image.size==(art["width_px"],art["height_px"]),"Pinned art dimensions changed")
    if reviewed is None:
        return image,set(),digest
    def matches(rgb):
        red,green,blue,alpha=rgb
        if color=="green":
            return alpha==255 and green>=55 and green>red+8 and green>blue+6
        return alpha==255 and red>=125 and green>=90 and red>blue+18 and green>blue+12
    x1,y1,x2,y2=reviewed
    need(0<x1<x2<image.width and 0<y1<y2<image.height,"Reviewed rectangle exceeds approved canvas")
    def allowed(x,y):
        X,Y=int(x*32),int(y*32)
        # Confirm the reviewed floor palette in the inner square, and permit only complete source tiles.
        # Outer guard, stair pixels and transitions stay outside this isolated scope.
        if X+16>image.width or Y+16>image.height or not box(X,Y,reviewed):
            return False
        samples=[image.getpixel((X+a,Y+b)) for b in range(-8,9,4) for a in range(-8,9,4)]
        return sum(matches(point) for point in samples)>=23
    pts=points(image.width//32,image.height//32,allowed)
    safe=max((route(pts,c) for c in sorted(pts)),key=len,default=set())
    need(len(safe)>=3,"Reviewed dry area was not established in "+m["slug"])
    return image,safe,digest

def compose(case,late,stock,work):
    mid,key,title,file,witnesses,patches=GROUPS[case]
    key="unova:bw:"+key
    maps=read_json(ROOT/"qa/mapid_lab/extended_registry.json")["maps"]
    need([k for k,v in maps.items() if v["id"]==mid]==[key] and maps[key]["owner"]=="unova" and
         maps[key]["state"]=="reserved","Existing complex MapID not proven")
    src=(Path(__file__).parent/file).read_text()
    need(all(q in src for q in witnesses),"Existing BW1 ownership changed")
    records={m["slug"]:m for m in read_json(late/"index.json")["maps"]}
    floors=[(slug,*read_patch(records[slug],late,*params)) for slug,params in patches.items()]
    sizes=[((im.width+31)//32,(im.height+31)//32) for _,im,*_ in floors]
    W=max(w for w,_ in sizes)+4
    H=sum(h+3 for _,h in sizes)+1
    canvas=Image.new("RGBA",(W*32,H*32))
    walk=set()
    sectors=[]
    y=2
    for (slug,im,local,digest),(w,h) in zip(floors,sizes):
        x=(W-w)//2
        region=(x*32,y*32,x*32+im.width,y*32+im.height)
        canvas.paste(im,(x*32,y*32))
        need(canvas.crop(region).tobytes()==im.tobytes(),"Composing modified the approved artwork")
        cells={(a+x,b+y) for a,b in local}
        need(not cells&walk,"Two floors overlapped")
        walk.update(cells)
        sectors.append({"sector":slug,"source_sha256":digest,"crop_px":region,"spawn":min(cells,default=None),
                        "alignment_guard_px":[w*32-im.width,h*32-im.height],"dry_cells":len(cells),
                        "stairs_opened":0,"new_encounters":0})
        y+=h+3
    need(bool(walk),"No approved floor witness")
    for rec in sectors:
        if rec["spawn"] is not None:
            need(len(route(walk,rec["spawn"]))==rec["dry_cells"],"Cross-floor path opened")
    return mount_image(mid,title,canvas,walk,sectors[0]["spawn"],{"sectors":sectors,"new_mapids":0,
        "artwork_only_sectors":[rec["sector"] for rec in sectors if not rec["dry_cells"]],
        "source_scaling":"none","digest_kind":"rgba_canvas_bytes","story_events":False},
        stock,work,sha256(canvas.tobytes()).hexdigest())

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--case",choices=GROUPS,required=True)
    for n in ("late","stock","work"):
        p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    compose(a.case,a.late,a.stock,a.work)
