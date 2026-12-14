"""Prepare sealed geometry envelopes for unassigned BW1 rooms without writing game data."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from audit_unova_pending_visual_bindings import authorized_geometry
from mount_unova_independent_geometry import ROOT, read_json, points, route, box, inside, need
from mount_unova_gate_and_league_sectors_static import checked_json, checked_art, late_source
from mount_unova_shared_interiors_static import child

CASES=("striaton-school-v1","striaton-fennel-v1","nimbasa-south-gate-v1",
       "unova-castelia-north-gate","unova-drayden-story-room")

def read_early(initial,slug):
    m,=[x for x in read_json(initial/"manifest.json")["maps"] if x["slug"]==slug]
    r=m["geometry"]
    g=checked_json(child(initial if r.get("staged_file") else ROOT,
        r.get("staged_file") or m["github_approval_geometry"]["geometry_path"]),r["sha256"])
    authorized_geometry(g)
    art,=m["art"]
    return checked_art(initial,art,tuple(art["dimensions_px"])),g,art["sha256"]

def prepare(case,initial,late,output):
    registry=ROOT/"qa/mapid_lab/extended_registry.json"
    before=sha256(registry.read_bytes()).hexdigest()
    late_case=case.startswith("unova-")
    im,g,digest=(late_source(late,case) if late_case else read_early(initial,case))
    full=(0,0,*im.size)
    sectors=[]
    def add(name,bounds,predicate):
        crop=im.crop(bounds)
        need(all(n%32==0 for n in (*bounds,*crop.size)) and
             0<=bounds[0]<bounds[2]<=im.width and 0<=bounds[1]<bounds[3]<=im.height,
             "Review envelope must cover an exact original grid")
        w,h=crop.width//32,crop.height//32
        def eligible(x,y):
            if not (1<x<w-1 and 1<y<h-1): return False
            X,Y=int(x*32),int(y*32)
            return predicate(X,Y) and all(crop.getpixel((X+dx,Y+dy))[3]==255
                for dx in (-12,0,12) for dy in (-12,0,12))
        cells=points(w,h,eligible)
        need(len(cells)>=4 and len(route(cells,min(cells)))==len(cells),
             "No connected interior review sample for "+name+":"+str(sorted(cells)))
        sectors.append({"sector":name,"source_bounds_px":bounds,"grid":[w,h],"review_cells":sorted(cells),
                        "sealed_perimeter":True,"anchors_are_game_warps":False})
    if case=="striaton-school-v1":
        p=g["art_geometry_px"]
        # Lower central aisle only; door, desks and both side partitions excluded.
        add("classroom",full,lambda x,y: box(x,y,(207,371,304,466)) and
            p["main_corridor_between_partitions"][0]<x<p["main_corridor_between_partitions"][1] and
            not box(x,y,p["south_door_only"]))
    elif case=="striaton-fennel-v1":
        p=g["geometry_bbox_half_open_px"]
        need(p["upper"]["plan_offset"]==[544,0] and p["upper"]["no_exterior_exit"],
             "Fennel story room source panels changed")
        add("ground", (0,0,512,384),lambda x,y: box(x,y,(208,205,289,320)) and
            not box(x,y,p["ground"]["south_main_entrance_mat"]))
        add("upper", (544,0,1056,384),lambda x,y: box(x,y,(175,171,278,262)) and
            not box(x,y,p["upper"]["return_stair_opening_north"]))
    elif case=="nimbasa-south-gate-v1":
        p=g["geometry_template_coords"]
        need(p["render_transform"]=="x=2x+8, y=2y+6" and p["only_two_doors"],
             "Gate geometry projection changed")
        add("hall",full,lambda x,y: box((x-8)/2,(y-6)/2,(58,77,119,231)) and
            box((x-8)/2,(y-6)/2,p["visually_clear_spine"]))
    elif case=="unova-castelia-north-gate":
        p=g["features"]
        add("hall",full,lambda x,y: box(x/2,y/2,(111,35,152,160)) and
            inside(x/2,y/2,p["walkable_footprint_original_pixels"]))
    else:
        p=g["geometry"]
        # Central lane only. Off-camera southern threshold and stairs stay sealed.
        add("story-room",full,lambda x,y: box(x/2,y/2,(104,105,151,186)) and
            inside(x/2,y/2,p["ground_outline"]))
    need(before==sha256(registry.read_bytes()).hexdigest(),"Review changed the registry")
    output.write_text(json.dumps({"slug":case,"art_sha256":digest,"mapid":None,
        "native_mount":False,"campaign_access":False,"new_teleports":0,"new_events":0,
        "registry_before_and_after":before,"sectors":sectors},indent=2)+"\n")
    print("UNOVA_UNBOUND_APPROVED_GEOMETRY_REVIEW_OK",case,sum(len(s["review_cells"]) for s in sectors))

if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("--case",choices=CASES,required=True)
    for name in ("initial","late","out"): a.add_argument("--"+name,type=Path,required=True)
    p=a.parse_args()
    prepare(p.case,p.initial,p.late,p.out)
