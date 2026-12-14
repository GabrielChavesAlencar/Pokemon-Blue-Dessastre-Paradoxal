"""Assemble the approved Bianca interior on its previously audited disposable ID."""
import argparse
from pathlib import Path
from hashlib import sha256
import os

from mount_unova_independent_geometry import ROOT, need, read_json, mount_image, points, route, box
from mount_unova_gate_and_league_sectors_static import checked_art, checked_json
from mount_unova_shared_interiors_static import child
from un02_bianca_mount import inspect, CANDIDATE_ID, NUVEMA

def build(archive,stock,work):
    need(os.environ.get("GITHUB_ACTIONS")=="true" and
         os.environ.get("GITHUB_REF")=="refs/heads/qa/mapid-unova-campaign-unified" and
         os.environ.get("GITHUB_REPOSITORY")=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal",
         "Only the established disposable UN02 QA target is allowed")
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve()
    stock=stock.resolve(strict=True)
    need(stock.parent==tmp and work.resolve().parent==tmp and (stock/"PBS").is_dir(),
         "QA donor collision audit requires the real runner Data and PBS copies")
    need((CANDIDATE_ID,NUVEMA)==(4078,4002),"Different precedent for Bianca candidate")
    verified=inspect(stock)
    manifest=read_json(archive/"manifest.json")
    row,=[a for a in manifest["maps"] if a["slug"]=="nuvema-bianca-v1"]
    geo=checked_json(child(ROOT,row["github_approval_geometry"]["geometry_path"]),row["geometry"]["sha256"])
    art,=row["art"]
    need(geo["id"] is None and geo["raw_sha256"]==art["sha256"] and geo["grid"]==[22,13],
         "Approval metadata assigned a different purpose or MapID")
    image=checked_art(archive,art,(704,416))
    p=geo["artwork_features_px"]
    # Only the open central strip between the rug and front door; no events or transfer commands.
    def allowed(x,y):
        X,Y=x*32,y*32
        return box(X,Y,(324,284,424,374)) and not any(box(X,Y,p[key]) for key in (
            "front_plant","sole_south_door","rug_no_table","table_W_side","center_TV","NE_stair"))
    safe=points(22,13,allowed)
    need(len(safe)>=6 and len(route(safe,min(safe)))==len(safe),"Dry Bianca patch disconnected")
    sha=sha256((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes()).hexdigest()
    mount_image(CANDIDATE_ID,"Casa da Bianca • provisório isolado",image,safe,min(safe),{
        "candidate_id":CANDIDATE_ID,"production_mapid_assigned":False,"registry_changed":False,
        "nuvema_map_written":False,"previous_audit":verified,"guarded_doors_added":0,
        "player_save_used":False,"scope":"authentic dry sample on prior UN02 scratch MapID only"},
        stock,work,art["sha256"])
    need(sha==sha256((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes()).hexdigest() and
         sorted(p.name for p in (work/"overlay/Data").glob("Map[0-9]*.rxdata"))==["Map4078.rxdata"],
         "Bianca scratch build wrote another map or changed the registry")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--case",choices=("bianca",),required=True)
    for n in ("initial","stock","work"):
        p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    build(a.initial,a.stock,a.work)
