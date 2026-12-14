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
        for x in cut["reciprocal_dry_candidates_x"]:
            nn=(x,north.h-2); nc=(x,north.h-1)
            sc=(x,0); sn=(x,1)
            if any(p in m.grass or m.flags.get(p,15)==15 for m,p in [(north,nn),(north,nc),(south,sc),(south,sn)]):
                continue
            if not(north.flags[nc]&1 and south.flags[sc]&8):continue
            no=north.distances(nn); so=south.distances(sn)
            if nc not in no or sc not in so:continue
            ck(no[nc]==1 and so[sc]==1,"cap not adjacent")
            options.append((min(len(no),len(so)),abs(x-(north.w//2)),x,nn,nc,sn,sc))
        # Never fake a passage by creating a dry bit through a fence or lake.
        if not options:
            proposals.append({"boundary_row":row,"status":"sealed_no_contiguous_dry_stands"})
            continue
        count,_distance,x,nn,nc,sn,sc=min(options,key=lambda x:(-x[0],x[1],x[2]))
        proposals.append({"boundary_row":row,"directional_caps":[{"band":i,"stand":nn,"cap":nc,"face":2,
                 "target_band":i+1,"target_stand":sn,"landing_face":2},
              {"band":i+1,"stand":sn,"cap":sc,"face":8,"target_band":i,"target_stand":nn,"landing_face":8}],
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
    ck(count>0,"no authored dry seam survived exact corridor inputs")
    answer={"schema":"galar-hammerlocke-corridor-band-source-v1","reviewed":pending,"source_vault":sha((vault/"receipt.json").read_bytes()),
      "paired":count,"assigned_map_ids":0,"geometry_changed":False,"native":False,"installer":False}
    out.write_text(json.dumps(answer,sort_keys=True)+"\n",encoding="utf8")
    print("MAPID_GALAR_G04_G05_SIGNED_BAND_ACTION_STANCES_OK pairs=%d native=false ids=0"%count)
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
