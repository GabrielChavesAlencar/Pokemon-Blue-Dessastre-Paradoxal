"""Certify the approved R02 visual boulder and historical sides, without mounting."""
from hashlib import sha1, sha256
import json
from pathlib import Path
import subprocess
import sys

PIN="e3fa70479170882505b0291ce56771c4293085cc"
OVERLAY="3a329ad6ccf1cc39301c2d80204740b21caa097a"
GEOM="13c01135f2794c4a6b38a6975db52e46860e57953865e34cc5d8512f1b005fb6"
PREVIEW="deabc79822b7c0928fc23ee32f04f31c74ca9be6e7f0e44ff1871af1d7cb5057"
def need(ok, reason):
    if not ok:
        raise ValueError(reason)
def verify_checkout(directory,pin):
    directory=Path(directory).resolve(strict=True)
    need(subprocess.check_output(["git","-C",str(directory),"rev-parse","HEAD"],text=True).strip()==pin,"source SHA changed")
    return directory
def checked(path,sha):
    raw=path.read_bytes()
    need(sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==sha,"source blob changed: "+path.name)
    return raw

raw=Path(__file__).with_name("unova-r02-v2-geometry.json").read_bytes()
need(sha256(raw).hexdigest()==GEOM,"not the approved V2 geometry")
g=json.loads(raw)
need((g["mapid"],g["visual_revision"],g["native_size"],g["preview_size_cells"])==(4047,"V2",[32,34],[64,64]),"route identity differs")
need(g["output_sha256"]["full"]==PREVIEW and g["retail_reference"]["retail_pixels_in_draft"] is False,"art lineage differs")
need(g["silhouette"]==[[0,0],[64,0],[64,32],[32,32],[32,64],[0,64]],"route silhouette drift")
q=g["preview"]
need(q["added_events"]==q["added_transfers"]==0 and q["does_not_create_HM_or_item_events"] and q["does_not_rebind_events"],"visual proof cannot add runtime effects")
need(len(q["south_only_visual_ledges"])==3 and (q["east_stair"]["axis"]=="west_to_east_up") and q["east_stair"]["east_top"][0]>q["east_stair"]["west_foot"][0],"terrain orientation drift")
trees=q["tree_origins_unclipped_64x96"]
need(len(trees)==len({tuple(t[:2]) for t in trees})==339 and all(0<=x<=62 and 0<=y<=62 for x,y,_ in trees),"tree inventory differs")
b=g["boulder_correction"]
x1,y1,x2,y2=b["allowed_edit_px"]
a1,b1,a2,b2=b["actual_changed_px_bbox"]
need(0<=x1<=a1<a2<=x2<=2048 and 0<=y1<=b1<b2<=y2<=2048 and
     b["changed_pixel_count"]==7138 and b["unchanged_outside_edit"],"local edit receipt differs")
need(b["approach_from_north_visual_cell"][1]<b["boulder_foot_y_cells_approx"]<b["hole_visual_xy_cells_approx"][1]
     and abs(b["boulder_center_x_cells"]-b["hole_visual_xy_cells_approx"][0])<0.1
     and b["source_direction"]=="south / down into socket","boulder direction differs")
need(not b["bound_event_or_reward_in_draft"] and not b["strength_script_or_collision_changed"] and b["no_shortcut_activated"],"visual boulder activated script")
e=g["native_events"]
a,t,n=e["ingress"],e["return"],e["north"]
need((a["map"],a["event"],a["to"],a["trigger_xy"],a["to_xy"],a["to_facing"],a["guard"],a["requires_N_local_prerequisite_and_victory"])==
     (4005,3,4047,[15,0],[18,32],8,"BlueUnovaRoute2Passage.unlocked?",True),"entry differs")
need((t["map"],t["event"],t["to"],t["trigger_xy"],t["to_xy"],t["to_facing"])==(4047,1,4005,[18,33],[15,1],2),"return differs")
need(n["closed_xy"]==[12,0] and not n["transfer_written"] and n["reference_neighbor"]==4066,"north must remain closed")
need(e["shoes"]["source_only"] and e["bianca"]["source_only"],"not a native test of source-only actors")
w=g["windows_QA"]
ov=g["route_story_overlay"]
need(w["revision"]==PIN and w["run"]==47972245987 and w["north_closed"] and not w["installed_or_released_verified"] and
     ov["revision"]==OVERLAY and ov["run"]==47977050882 and not ov["tested_native"],"wrong evidence scope")
ref=verify_checkout(sys.argv[1],PIN); aux=verify_checkout(sys.argv[2],OVERLAY)
native=checked(ref/"qa/mapid_lab/unova_windows_route2_native.py","498ecf0c1cfadd5ce802de82f57bcb25da3157ae").decode()
proposal=checked(ref/"qa/mapid_lab/unova_windows_route2_proposal.py",w["route_proposal_blob"]).decode()
overlay=checked(aux/"qa/mapid_lab/unova_route2_bw1_source.py",ov["overlay_blob"]).decode()
need(all(s in native for s in (
    '"source":4005,"event":3,"threshold":[15,0],"destination":4047,"arrival":[18,32]',
    '"source":4047,"event":1,"threshold":[18,33],"destination":4005,"arrival":[15,1]',
    'module BlueUnovaRoute2Passage', 'def self.unlocked?',
    'state[BlueUnovaFirstN::PREVIOUS]==true && state[BlueUnovaFirstN::DONE]==true')) and
    'GATE=b"BlueUnovaRoute2Passage.unlocked?"' in proposal,"native pair or guard absent")
need('not walk.native_walkable(after,tiles,(12,0))' in overlay and
     'not {4018,4040,4066,4067}&ids' in overlay,"excluded northern approach absent")
print("UNOVA_R02_APPROVED_V2_GEOMETRY_QA_OK "+json.dumps(dict(map=4047,geometry_sha256=GEOM,
    preview_sha256=PREVIEW,boulder_south_visual_only=True,north_closed=True,unchanged_ports=True,
    approved_visual_scope_only=True,native=False,integrated=False)))
