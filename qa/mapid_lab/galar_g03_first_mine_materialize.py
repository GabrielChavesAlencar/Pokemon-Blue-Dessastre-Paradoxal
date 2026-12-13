"""Rebuild authenticated approved layouts once, then write detached story-page candidates.

There is no Game.exe, full game install, save, map registration or encounter start.
Return only counts/hashes to CI. The signed Sonia position is still pending.
"""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from collections import deque

import galar_postwick_pilot as ctx
import galar_post_ceremony_sealed_layouts as sealed
import galar_g02_motostoke_city_layers as city
import galar_g02_sonia_native_pages as pages
import galar_g02_six_map_bundle as corridors
from galar_g03_first_mine_compose import assemble


def flags(body,role):
    attrs=ctx.loads(body).attrs
    _,values=ctx.table_values(attrs["@data"])
    passable=ctx.table_values(role.attrs["@passages"])[1]
    terrain=ctx.table_values(role.attrs["@terrain_tags"])[1]
    w,h=attrs["@width"],attrs["@height"]
    return {(x,y):tuple((passable[t]&15,terrain[t]) for t in
        (values[z*w*h+y*w+x] for z in range(3)) if t) for x in range(w) for y in range(h)}

def dry_visual_actor(body,role,at,stand,face):
    dx,dy,bit={2:(0,1,1),4:(-1,0,2),6:(1,0,4),8:(0,-1,8)}[face]
    if at!=(stand[0]+dx,stand[1]+dy):
        return False
    tiles=flags(body,role)
    cap=tiles.get(at,())
    approach=tiles.get(stand,())
    return bool(cap and approach and all(p!=15 and tag!=10 for p,tag in cap+approach) and
                all(not (p&bit) for p,_ in approach))

def stage(faces,inside,seed,pins,out):
    ctx.check(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and out.parent.is_dir() and
       not out.resolve().is_relative_to(ctx.ROOT),"need empty hosted scratch outside checkout")
    out.mkdir()
    city_dir=out/"city";boards_dir=out/"post-ceremony"
    city.stage(faces,seed,city_dir)
    sealed.stage(faces,inside,seed,boards_dir)
    city_proof=json.loads((pins/"city/receipt.json").read_bytes())
    boards_proof=json.loads((pins/"sealed/receipt.json").read_bytes())
    ctx.check(city_proof==json.loads((city_dir/"receipt.json").read_bytes()) and
              boards_proof==json.loads((boards_dir/"receipt.json").read_bytes()) and
              city_proof["warps"]==boards_proof["warps"]==0,"approved predecessor layer identity mismatch")
    archives={**boards_proof["maps"],"city":{"id":7002,"map_hash":city_proof["candidate_map_hash"]}}
    raw={k:(boards_dir/(k+".rxdata")).read_bytes() for k in sealed.BOARDS}
    raw["city"]=(city_dir/"city-candidate.rxdata").read_bytes()
    role={k:ctx.loads((boards_dir/(k+"-role.rxdata")).read_bytes())[1] for k in sealed.BOARDS}
    role["city"]=ctx.loads((city_dir/"city-role.rxdata").read_bytes())[1]
    # Verify the approved approach, authoritative collision, and the corridor
    # remains connected with the prospective actor occupying its own cell.
    footprint=(16,3)
    mine_flags=flags(raw["mine"],role["mine"])
    candidates={p for p,a in mine_flags.items() if a and all(n!=15 and tag!=10 for n,tag in a)}-{footprint}
    q=deque([(32,43)])
    seen={(32,43)}
    for head in iter(q.popleft,None):
        miles=mine_flags[head]
        for bit,dx,dy,next_bit in ((1,0,1,8),(2,-1,0,4),(4,1,0,2),(8,0,-1,1)):
            target=head[0]+dx,head[1]+dy
            if target not in candidates or target in seen:continue
            if any(n&bit for n,_ in miles) or any(n&next_bit for n,_ in mine_flags[target]):continue
            seen.add(target);q.append(target)
        if not q:break
    ctx.check({(16,4),(16,1)}<=seen,"Bede contact blocks the approved dry path")
    registry=json.loads((Path(__file__).with_name("extended_registry.json")).read_bytes())
    bodies,receipt=assemble(ctx=ctx,pages=pages,probe=corridors.check_cell,
        actor_probe=dry_visual_actor,raw=raw,roles=role,archive=archives,
        actors={"first_mine_bede":(footprint,(16,4),8,"BlueGalarBedeQA")},
        registry=registry,live_ids=set(),files_for_new_ids=set(),fixed_targets=set(),pbs_targets=set(),
        staged_actor_subset=True)
    # Empty live inputs are valid here only because no live game tree is read
    # or mounted. A future mount must supply actual Data/PBS occupancy.
    ctx.check(sum(len(row["authored_events"]) for row in receipt["rooms"].values())==9 and
        all(sha256(bodies[k]).hexdigest()==r["native_candidate_sha256"] for k,r in receipt["rooms"].items()),
        "detached event ledger differs")
    receipt.update(source_commit=os.environ["GITHUB_SHA"],edges=8,staged_actors=1,sonia_deferred=True,
                   base_game_read=False,production_ids_assigned=False)
    (out/"galar-g03-detached-materialized-receipt.json").write_text(json.dumps(receipt,sort_keys=True)+"\n",encoding="utf-8")
    print("MAPID_GALAR_G03_DETACHED_REAL_GEOMETRY_AND_ACTIONS_OK rooms=5 doors=8 bede=1 sonia_deferred=true native=false installer=false")

if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
