"""Mount approved badge panels and League rooms as sealed sectors, not new maps."""
import argparse
from hashlib import sha256
from io import BytesIO
from pathlib import Path

from PIL import Image
from mount_unova_independent_geometry import ROOT, read_json, mount_image, need, points, route, inside, box
from mount_unova_shared_interiors_static import child
from mount_unova_route10_to_12_static import compiled as route10_mask
from mount_unova_frontiers_static import compiled as courtyard_mask

PROOFS={
    "badges":(4055,"route_10","Rota 10", "r10-v2", (78,28),"r10",route10_mask,
              "un07_route10_badge_contract.py",('("route_10",4055)','"map_reference":4055')),
    "league":(4045,"pokemon_league","Liga de Unova","pokemon-league-courtyard-v1",(48,44),
              "league-yard",courtyard_mask,"un07_league_plaza_layout.py",
              ('("pokemon_league",4045)','"map_reference":4045')),
}

def checked_json(path,digest):
    need(sha256(path.read_bytes()).hexdigest()==digest,"Geometry SHA changed")
    return read_json(path)

def checked_art(folder,art,dims):
    raw=child(folder,art["file"]).read_bytes()
    need(sha256(raw).hexdigest()==art["sha256"],"Approved artwork SHA changed")
    im=Image.open(BytesIO(raw)).convert("RGBA")
    need(im.size==dims,"Approved artwork dimensions changed")
    return im

def existing(initial,slug,grid,case,mask):
    m,=[x for x in read_json(initial/"manifest.json")["maps"] if x["slug"]==slug]
    ref=m["geometry"]
    root=initial if ref.get("staged_file") else ROOT
    path=child(root,ref.get("staged_file") or m["github_approval_geometry"]["geometry_path"])
    g=checked_json(path,ref["sha256"])
    art,=m["art"]
    im=checked_art(initial,art,tuple(art["dimensions_px"]))
    w,h=grid
    need(im.size==(w*32,h*32),"Existing sector grid changed")
    mask,spawn,_=mask(case,g,w,h)
    return (slug,im,mask,spawn,art["sha256"],None)

def late_source(late,slug):
    m,=[x for x in read_json(late/"index.json")["maps"] if x["slug"]==slug]
    need(m["visual_status"]=="approved" and m["mapid"] is None,"Late visual approval or ID no longer matches")
    art,ref=m["png"],m["geometry"]
    g=checked_json(child(late,ref["file"]),ref["sha256"])
    need(g["slug"]==slug and g["map_id"] is None and g["art_sha256"]==art["sha256"] and
         g["geometry_scope"]=="visual_design_only_not_native_map_data","Late drawing identity changed")
    return checked_art(late,art,(art["width_px"],art["height_px"])),g["visual_geometry"],art["sha256"]

def badge_rows(late):
    source,g,digest=late_source(late,"unova-badge-check-gates")
    need(g["clean_state"]=="comparison/contact sheet, not an engine map" and
         g["grid_panel"]==[17,15] and g["panel_dimensions"]==[544,480] and g["tile_px"]==32 and
         len(g["panels"])==9,"Badge sheet layout changed")
    labels=("Chegada desolada","1. Trio","2. Basic","3. Insect","4. Bolt","5. Quake","6. Jet","7. Freeze","8. Legend")
    rows=[]
    for idx,(panel,label) in enumerate(zip(g["panels"],labels)):
        x,y=panel["clean_index_location"]
        need((x,y)==(18+558*(idx%3),18+500*(idx//3)) and panel["art_offset"]==[14,2] and panel["name"]==label,
             "Badge panel slice or BW1 badge order changed")
        bounds=(x,y,x+544,y+480)
        need(bounds[2]<=source.width and bounds[3]<=source.height,"Badge panel extends beyond source pixels")
        crop=source.crop(bounds)
        cells=set()
        if idx==0:
            stair=panel["visual_geometry"]["stair_from_route_10"]
            cells=points(17,15,lambda x,y: box(x*32,y*32,(261,166,312,235)) and
                         not box(x*32-14,y*32-2,stair))
            need(len(cells)==4,"Dry badge approach or visual stair seal changed")
        rows.append(("badge-panel-"+str(idx),crop,cells,min(cells,default=None),digest,bounds))
    return rows

def league_rows(late):
    rows=[]
    for slug,area in (("unova-liga-recepcao",(96,76,143,140)),("unova-liga-camara-sob-praca",(54,84,116,122))):
        im,g,digest=late_source(late,slug)
        logical=g["logical_size"]
        need(im.size==tuple(2*n for n in logical),"Approved 2x projection was not exact")
        w,h=((n+31)//32 for n in im.size)
        def allowed(x,y):
            # Art stays at 1:1. The geometry author used 2 image pixels per logical unit.
            X,Y=x*16,y*16
            if not box(X,Y,area) or x*32+16>im.width or y*32+16>im.height:
                return False
            if slug.endswith("recepcao"):
                return box(X,Y,g["aisle"]) and not any(box(X,Y,g[k])
                                     for k in ("wall","red_counter","patient_pc","blue_mart"))
            return inside(X,Y,g["floor_outline"]) and not any(box(X,Y,g[k])
                                 for k in ("lift_platform","main_stairs"))
        cells=points(w,h,allowed)
        need(len(cells)>=6 and len(route(cells,min(cells)))==len(cells),"Proven League walkway disconnected")
        rows.append((slug,im,cells,min(cells),digest,None))
    return rows

def compose(case,initial,late,stock,work):
    mid,key,title,slug,grid,part,mask,src,markers=PROOFS[case]
    reg=read_json(ROOT/"qa/mapid_lab/extended_registry.json")["maps"]
    full="unova:bw:"+key
    witness=(Path(__file__).parent/src).read_text()
    need([k for k,e in reg.items() if e["id"]==mid]==[full] and reg[full]["owner"]=="unova" and
         reg[full]["state"]=="reserved" and all(s in witness for s in markers),
         "Existing parent MapID proof changed")
    rows=[existing(initial,slug,grid,part,mask)]+(badge_rows(late) if case=="badges" else league_rows(late))
    need(len({r[0] for r in rows})==len(rows),"Duplicate sector label")
    sizes=[((im.width+31)//32,(im.height+31)//32) for _,im,*_ in rows]
    # Transparent guard outside source bytes; not a rescale, not a new floor surface.
    W=max(w for w,_ in sizes)+4
    H=sum(h+3 for _,h in sizes)+1
    im=Image.new("RGBA",(W*32,H*32))
    y=2
    combined=set()
    receipts=[]
    for (label,part_im,local,start,digest,source_crop),(w,h) in zip(rows,sizes):
        x=(W-w)//2
        bounds=(32*x,32*y,32*x+part_im.width,32*y+part_im.height)
        im.paste(part_im,(32*x,32*y))
        need(im.crop(bounds).tobytes()==part_im.tobytes(),"Approved sector pixels changed")
        safe={(a+x,b+y) for a,b in local}
        need(not safe&combined,"Shared MapID memberships overlap")
        combined.update(safe)
        receipts.append({"sector":label,"source_sha256":digest,"source_crop_px":source_crop,
                         "destination_crop_px":bounds,"guard_extra_px":[w*32-part_im.width,h*32-part_im.height],
                         "spawn":(start[0]+x,start[1]+y) if start else None,"dry_cells":len(local),
                         "stairs":0,"transfer":0})
        y+=h+3
    for row in receipts:
        if row["spawn"] is not None:
            need(len(route(combined,row["spawn"]))==row["dry_cells"],"Sector has an accidental walking connection")
    return mount_image(mid,title,im,combined,receipts[0]["spawn"],{"sectors":receipts,
        "new_mapids":0,"guard_not_walkable":True,"source_pixels_rescaled":False,
        "digest_kind":"rgba_canvas_bytes","release":False,"story_events":False},stock,work,
        sha256(im.tobytes()).hexdigest())

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--case",choices=PROOFS,required=True)
    for n in ("initial","late","stock","work"):
        p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    compose(a.case,a.initial,a.late,a.stock,a.work)
