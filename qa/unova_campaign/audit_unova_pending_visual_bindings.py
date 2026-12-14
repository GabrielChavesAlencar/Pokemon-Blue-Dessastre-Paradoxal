"""Verify remaining visuals without claiming MapIDs or activating the reserved Castle."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from PIL import Image
from mount_unova_independent_geometry import ROOT, read_json, need
from mount_unova_gate_and_league_sectors_static import checked_art, checked_json
from mount_unova_shared_interiors_static import child

EARLY={
    "striaton-school-v1":"no_school_owner_or_both_doors",
    "striaton-fennel-v1":"no_house_owner_or_verified_stair_path",
    "nacrene-lenora-v1":"conflicting_gym_library_ownership_to_resolve",
    "nimbasa-south-gate-v1":"legacy_teleport_did_not_prove_this_gate_room",
}
LATE={
    "unova-castelia-north-gate":"legacy_exterior_transition_did_not_bind_hall",
    "unova-drayden-story-room":"no_house_owner_or_story_room_access",
}

def authorized_geometry(g):
    need(any(field in g for field in ("id","mapid","map_id")) and all(
        g[k] is None for k in ("id","mapid","map_id") if k in g),"A pending visual now claims an ID; review instead")

def audit(initial,late,out):
    registry=read_json(ROOT/"qa/mapid_lab/extended_registry.json")["maps"]
    owned=[k for k,v in registry.items() if v["id"]==4040]
    need(owned==["unova:bw:ns_castle"] and
         registry[owned[0]]["state"]=="reserved" and registry[owned[0]]["owner"]=="unova",
         "Castle must remain reserved")
    initial_list={m["slug"]:m for m in read_json(initial/"manifest.json")["maps"]}
    late_list={m["slug"]:m for m in read_json(late/"index.json")["maps"]}
    pending=[]
    for slug,reason in EARLY.items():
        row=initial_list[slug]
        geo=row["geometry"]
        root=initial if geo.get("staged_file") else ROOT
        g=checked_json(child(root,geo.get("staged_file") or row["github_approval_geometry"]["geometry_path"]),geo["sha256"])
        authorized_geometry(g)
        art,=row["art"]
        im=checked_art(initial,art,tuple(art["dimensions_px"]))
        need(g.get("art_sha256",g.get("raw_sha256",g.get("art",{}).get("raw_sha256",
             g.get("art",{}).get("sha256")))) in (None,art["sha256"]), "Geometry names conflicting artwork")
        pending.append({"slug":slug,"owner":None,"source_sha256":art["sha256"],"px":im.size,"reason":reason})
    for slug,reason in LATE.items():
        row=late_list[slug]
        art,ref=row["png"],row["geometry"]
        need(row["mapid"] is None and row["visual_status"]=="approved","Pending visual changed status")
        g=checked_json(child(late,ref["file"]),ref["sha256"])
        authorized_geometry(g)
        need(g["slug"]==slug and g["art_sha256"]==art["sha256"],"Unknown approved visual")
        im=checked_art(late,art,(art["width_px"],art["height_px"]))
        pending.append({"slug":slug,"owner":None,"source_sha256":art["sha256"],"px":im.size,"reason":reason})
    castle=[]
    for slug,row in late_list.items():
        if not slug.startswith("unova-castelo-de-n-"):
            continue
        need(row["mapid"] is None and row["visual_status"]=="approved","Castle visual may not claim a MapID")
        art,ref=row["png"],row["geometry"]
        g=checked_json(child(late,ref["file"]),ref["sha256"])
        need(g["map_id"] is None and g["slug"]==slug and g["art_sha256"]==art["sha256"] and
             ref["kind"]=="reference_crop_and_visual_anchor_points","Castle visual or anchor metadata changed")
        im=checked_art(late,art,(art["width_px"],art["height_px"]))
        local=g["visual_geometry"]
        scale=local["escala_inteira"]
        need(scale==3 and tuple(local["tamanho_previa_px"])==im.size,"Castle projection differs from expected model")
        logical=local["pontos_geometricos_referencia_local"]
        projected={}
        for name,v in logical.items():
            if type(v) is list and len(v)==2 and all(type(z) is int for z in v):
                xy=tuple(z*scale for z in v)
                need(all(0<=n<m for n,m in zip(xy,im.size)),"Anchor exceeds original art")
                projected[name]=xy
        need(bool(projected),"A Castle scene has no verified source anchor")
        dims=tuple((n+31)//32*32 for n in im.size)
        guarded=Image.new("RGBA",dims)
        guarded.paste(im,(0,0))
        need(guarded.crop((0,0,*im.size)).tobytes()==im.tobytes(),"Review guard changed pixels")
        castle.append({"slug":slug,"source_sha256":art["sha256"],"source_size":im.size,
                       "reversible_guarded_dimensions":dims,"projected_visual_anchor_points":projected,
                       "installed":False,"collision_proof":False,"event_active":False})
    need(len(pending)==6 and len(castle)==9,"Pending approval totals no longer match the manifest")
    result={"unassigned":pending,"castle_visual_preflight":castle,"castle_registry_id":4040,
            "castle_reserved":True,"artwork_rescaled":False,"native_maps_compiled":0,
            "new_ids":0,"events_created":0,"new_transfers":0,"installed":False}
    out.write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n")
    print("UNOVA_PENDING_6_BINDINGS_9_RESERVED_CASTLE_VISUALS_ONLY_OK")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("initial","late","out"):
        p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    audit(a.initial,a.late,a.out)
