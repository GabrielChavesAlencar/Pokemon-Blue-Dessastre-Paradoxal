"""Append exact approved exteriors to known BW1 shared IDs, with no new access."""
import argparse
from hashlib import sha256
from pathlib import Path
from PIL import Image

from mount_unova_independent_geometry import ROOT, read_json, mount_image, need, route, points, box
from mount_unova_gate_and_league_sectors_static import checked_art, checked_json
from mount_unova_shared_interiors_static import child
from mount_unova_offgrid_towers_static import GROUPS as TOWERS, read_patch
from mount_unova_late_sector_groups_static import GROUPS as FLOORS, read_scope

SPECS={
    "relic":(4046,"relic_castle","Relic Castle","relic-exterior-v1",
             ((None,(307,187,415,331),"sand"),)),
    "twist":(4069,"twist_mountain","Twist Mountain","twist-mountain-terraces-v1",
             ((None,(1370,1025,1472,1151),"earth"),)),
    "dragonspiral":(4017,"dragonspiral_tower","Dragonspiral Tower","dragonspiral-tower-exterior-v1",
                   (("aproximacao-32px.png",(121,530,273,697),"grass"),
                    ("fosso-e-torre-32px.png",(139,695,263,773),"grass"))),
    "undella":(4070,"undella_bay","Undella Bay","undella-bay-v1",
               ((None,(245,690,322,911),"beach"),)),
}

def supports_pixel(rgb,palette):
    r,g,b,a=rgb
    if a!=255:
        return False
    if palette=="grass":
        return g>=115 and g>=r+11 and g>=b+20
    if palette=="beach":
        return r>=193 and g>=167 and r>b+25 and g>b+8
    if palette=="earth":
        return 118<=r<=205 and 91<=g<=178 and r>=g+8 and g>b+9
    return r>=126 and g>=99 and r>b+25 and g>b+15

def exterior_mask(im,rect,palette):
    w,h=im.width//32,im.height//32
    def allowed(x,y):
        X,Y=int(x*32),int(y*32)
        if not box(X,Y,rect):
            return False
        # Require the full tile to lie inside the reviewed dry-color palette, not just its center.
        probes=[im.getpixel((X+a,Y+b)) for a in (-14,-7,0,7,14) for b in (-14,-7,0,7,14)]
        return sum(supports_pixel(p,palette) for p in probes)>=23
    cells=points(w,h,allowed)
    safe=max((route(cells,o) for o in sorted(cells)),key=len,default=set())
    need(len(safe)>=3,"No confirmed exterior dry cells for "+palette)
    return safe

def load_exteriors(case,initial,key,mid,slug,settings):
    idx=read_json(initial/"manifest.json")
    m,=[q for q in idx["maps"] if q["slug"]==slug]
    ref=m["geometry"]
    root=initial if ref.get("staged_file") else ROOT
    g=checked_json(child(root,ref.get("staged_file") or m["github_approval_geometry"]["geometry_path"]),ref["sha256"])
    if case=="relic":
        need(g["history"]["relic_castle_complex_reserved"]==mid and not g["history"]["separate_exterior_id_observed"],
             "Relic exterior no longer claims the historic complex")
    elif case=="twist":
        need((g["history"]["id"],g["history"]["reserved"])==(mid,key) and
             not g["history"]["separate_exterior_id_verified"],"Twist reservation evidence changed")
    elif case=="dragonspiral":
        need((g["map_id_reserved"],g["registry_key"])==(mid,key) and not g["splitting_new_IDs"],
             "Dragonspiral exterior ownership or split changed")
    else:
        need((g["registry"]["mapid"],g["registry"]["key"])==(mid,key) and
             g["registry"]["Surf_Dive_enabled_here"] is False,"Undella Bay scope or owner changed")
    need(len(m["art"])==len(settings),"Approved source count changed")
    rows=[]
    for suffix,rect,palette in settings:
        art,=[x for x in m["art"] if suffix is None or x["file"].endswith(suffix)]
        im=checked_art(initial,art,tuple(art["dimensions_px"]))
        need(im.width%32==0 and im.height%32==0,"Externally drawn grid changed")
        rows.append((slug+("-"+suffix if suffix else ""),im,exterior_mask(im,rect,palette),art["sha256"],[0,0],im.size))
    return rows

def previous_rows(case,late):
    if case=="undella":
        return []
    idx={m["slug"]:m for m in read_json(late/"index.json")["maps"]}
    if case=="twist":
        _,_,_,_,_,sectors=FLOORS["twist"]
        out=[]
        for slug,bounds in sectors.items():
            im,safe,digest=read_scope(idx[slug],late,"twist",bounds)
            out.append((slug,im,safe,digest,[0,0],im.size))
        return out
    _,_,_,_,_,sectors=TOWERS[case]
    out=[]
    for slug,params in sectors.items():
        im,safe,digest=read_patch(idx[slug],late,*params)
        size=im.size
        offset=[0,0]
        if case=="dragonspiral" and slug.endswith("-5f"):
            # A 13-pixel transparent alignment margin places tile centers on the southern ring's tangent.
            # The original picture is not changed or moved within any other floor.
            offset=[0,13]
            midband=Image.new("RGBA",(im.width,im.height+offset[1]))
            midband.paste(im,tuple(offset))
            need(midband.crop((0,13,im.width,13+im.height)).tobytes()==im.tobytes(),"Ring alignment modified source")
            def allowed(x,y):
                X,Y=int(x*32),int(y*32)
                if not box(X,Y,(174,430,307,434)):
                    return False
                swatches=[midband.getpixel((X+a,Y+b)) for a in (-6,-3,0,3,6) for b in (-6,-3,0,3,6)]
                return sum(supports_pixel(c,"sand") for c in swatches)>=23
            cand=points(midband.width//32,midband.height//32,allowed)
            safe=max((route(cand,c) for c in sorted(cand)),key=len,default=set())
            # Only the documented ring sample, never the gaps, center, bridge, or exit.
            need(len(safe)>=3,"No connected dry sample within the southern ring tangent")
            im=midband
        out.append((slug,im,safe,digest,offset,size))
    return out

def compose(case,initial,late,stock,work):
    mid,k,title,slug,settings=SPECS[case]
    key="unova:bw:"+k
    reg=read_json(ROOT/"qa/mapid_lab/extended_registry.json")["maps"]
    need([n for n,v in reg.items() if v["id"]==mid]==[key] and reg[key]["owner"]=="unova" and
         reg[key]["state"]=="reserved","Cannot prove a single existing MapID")
    old=previous_rows(case,late)
    rows=old+load_exteriors(case,initial,key,mid,slug,settings)
    sizes=[((im.width+31)//32,(im.height+31)//32) for _,im,*_ in rows]
    W=max(w for w,_ in sizes)+4
    H=sum(h+3 for _,h in sizes)+1
    canvas=Image.new("RGBA",(W*32,H*32))
    walk=set()
    summaries=[]
    y=2
    for idx,((slug,im,local,sha,offset,size),(w,h)) in enumerate(zip(rows,sizes)):
        x=(W-w)//2
        region=(x*32,y*32,x*32+im.width,y*32+im.height)
        canvas.paste(im,region[:2])
        need(canvas.crop(region).tobytes()==im.tobytes(),"Exterior composition modified original pixels")
        cells={(a+x,b+y) for a,b in local}
        need(bool(cells) and not cells&walk,"Sector mask is absent or overlaps another sector")
        walk.update(cells)
        ox,oy=offset
        summaries.append({"sector":slug,"approved_sha256":sha,"source_crop_px":[region[0]+ox,region[1]+oy,
                          region[0]+ox+size[0],region[1]+oy+size[1]],"source_origin_margin":offset,
                          "dry_cells":len(cells),"spawn":min(cells),"previous_interior":idx<len(old)})
        y+=h+3
    need(all(len(route(walk,e["spawn"]))==e["dry_cells"] for e in summaries),"Unexpected cross-sector path")
    return mount_image(mid,title,canvas,walk,summaries[0]["spawn"],{"sectors":summaries,"new_mapids":0,
        "unchanged_source_pixels":True,"transfers_added":0,"outside_access_open":False,
        "surf_and_story_disabled":True,"digest_kind":"rgba_canvas_bytes"},stock,work,
        sha256(canvas.tobytes()).hexdigest())

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--case",choices=SPECS,required=True)
    for n in ("initial","late","stock","work"):
        p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    compose(a.case,a.initial,a.late,a.stock,a.work)
