"""Find both dry Action stances at each authored G04/G05 atlas seam; do not assign IDs."""
from collections import deque
import json,os,sys
from hashlib import sha256
from pathlib import Path
import galar_g02_south_land_seam_audit as dry

def ck(v,m):
    if not v:raise ValueError(m)
def sha(b):return sha256(b).hexdigest()
def certify(folder,slug,bands,cuts,mid,side):
    maps={}
    for i,b in enumerate(bands):
        if side=="city":
            stem=f"hammerlocke-{i}"; lo,hi=b["rows"]; h=b["sha256"]
        else:
            stem=f"{slug}-band-{i+1}"; lo,hi=b["range_y"];h=b["native_format_sha256"]
        m=dry.Plane(folder,stem,stem+".rxdata",mid,h)
        ck(hi-lo==m.h,"changed band geometry")
        maps[i]=(lo,hi,m)
    ck(len(cuts)==len(bands)-1,"incomplete declared band seam inventory")
    proposals=[]
    for i,cut in enumerate(cuts):
        ax,ay,north=maps[i]
        bx,by,south=maps[i+1]
        ck(ay==bx and north.h>=3 and south.h>=3,"inconsistent exterior bands")
        row=cut["global_south_row"]
        ck(row==bx,"wrong declared seam row")
        options=[]
        rejects={"not_dry":0,"not_sealed":0,"not_contiguous":0}
        candidates=cut["reciprocal_dry_candidates_x"]
        required=cut.get("story_crossing_required",False)
        permitted=cut.get("original_required_candidates",[]) if required else candidates
        for x in permitted:
            nc=(x,north.h-1);sc=(x,0)
            if any(p in m.grass or m.flags.get(p,15)==15 for m,p in ((north,nc),(south,sc))):
                rejects["not_dry"]+=1
                continue
            if not(north.flags[nc]&1 and south.flags[sc]&8):
                rejects["not_sealed"]+=1
                continue
            def contact_options(plane,cap):
                ret=[]
                for face,dx,dy,_out,_in in dry.DIR:
                    stand=cap[0]-dx,cap[1]-dy
                    if plane.seat(stand,cap):
                        seen=plane.distances(stand)
                        if seen.get(cap)==1:ret.append((len(seen),stand,face))
                return sorted(ret,key=lambda r:(-r[0],r[1],r[2]))
            left=contact_options(north,nc);right=contact_options(south,sc)
            if not left or not right:
                rejects["not_contiguous"]+=1
                continue
            a,nn,nface=left[0];b,sn,sface=right[0]
            options.append((min(a,b),abs(x-(north.w//2)),x,nn,nc,sn,sc,nface,sface))
        # Never fake a passage by creating a dry bit through a fence or lake.
        if not options:
            proposals.append({"boundary_row":row,"status":"sealed_no_contiguous_dry_stands",
              "required":required,"original_bridges":len(candidates),"qualified_original":len(permitted),"rejected":rejects})
            continue
        count,_distance,x,nn,nc,sn,sc,nface,sface=min(options,key=lambda x:(-x[0],x[1],x[2]))
        proposals.append({"boundary_row":row,"required":required,"original_bridges":len(candidates),
          "qualified_original":len(permitted),"rejected":rejects,"directional_caps":[{"band":i,"stand":nn,"cap":nc,"face":nface,
                 "target_band":i+1,"target_stand":sn,"landing_face":2},
              {"band":i+1,"stand":sn,"cap":sc,"face":sface,"target_band":i,"target_stand":nn,"landing_face":8}],
          "dry_side_component_min":count,"existing_collision_kept":True,"map_ids_assigned":False,"x":x})
    return proposals
def stage(exteriors,roads,vault,out):
    root=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and out.resolve().parent==root and not out.exists() and
       not any(x.is_symlink() for x in (exteriors,roads,vault)),"fresh hosted geometry receipt only")
    ex=json.loads((exteriors/"receipt.json").read_bytes())
    rd=json.loads((roads/"receipt.json").read_bytes())
    v=json.loads((vault/"receipt.json").read_bytes())
    ck(not v["mounted"] and v["road_seats_preserved"] and not ex["portals_open"] and not rd["warps"],
      "signed source inputs already active")
    city=ex["boards"]["16-hammerlocke-v1"]
    pending={"hammerlocke":certify(exteriors,"16-hammerlocke-v1",city["bands"],city["seam_candidates"],7005,"city")}
    for slug,row in rd["rooms"].items():
        pending[slug]=certify(roads,slug,row["bands"],row["sealed_seam_candidates"],row["reserved_id"],"road")
    count=sum("directional_caps" in r for proof in pending.values() for r in proof)
    missing=[(name,r) for name,reports in pending.items() for r in reports if r.get("required") and not r.get("directional_caps")]
    answer={"schema":"galar-hammerlocke-corridor-band-source-v1","reviewed":pending,"source_vault":sha((vault/"receipt.json").read_bytes()),
      "paired":count,"missing_required":missing,"assigned_map_ids":0,"geometry_changed":False,"native":False,"installer":False}
    out.write_text(json.dumps(answer,sort_keys=True)+"\n",encoding="utf8")
    for name,reports in pending.items():
        print("band_audit",name,[(r["boundary_row"],r.get("required"),r.get("original_bridges"),r.get("rejected")) for r in reports])
    unhandled=[(name,r["boundary_row"]) for name,rows in pending.items() for r in rows
      if r.get("required") and not r.get("directional_caps")]
    ck(not missing and not unhandled,"missing exact protected band stance; inspect reported rejection counts")
    if count==0:
        ck(all(not rows for name,rows in pending.items() if name!="09-rota-09-v2") and
           all(not r["required"] and r["original_bridges"]==0 for r in pending["09-rota-09-v2"]),
           "no valid dry pair and no certified intentional closure")
        print("MAPID_GALAR_G04_G05_INTENTIONAL_BAND_CLOSURE_OK route9_kept_closed=true native=false")
    print("MAPID_GALAR_G04_G05_SIGNED_BAND_ACTION_STANCES_OK pairs=%d native=false ids=0"%count)
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
