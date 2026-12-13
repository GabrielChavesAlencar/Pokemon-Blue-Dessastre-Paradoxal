"""Rebuild authenticated approved layouts once, then write detached story-page candidates.

There is no Game.exe, full game install, save, map registration or encounter start.
Return only counts/hashes to CI. No prospective actor is activated.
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
    def distances(allowed,pmap,origin):
        count={origin:0}
        queue=deque([origin])
        while queue:
            point=queue.popleft()
            for bit,dx,dy,back in ((1,0,1,8),(2,-1,0,4),(4,1,0,2),(8,0,-1,1)):
                neighbor=point[0]+dx,point[1]+dy
                if neighbor not in allowed or neighbor in count:
                    continue
                if any(p&bit for p,_ in pmap[point]) or any(p&back for p,_ in pmap[neighbor]):
                    continue
                count[neighbor]=count[point]+1
                queue.append(neighbor)
        return count

    bede=(16,3),(16,4),8,"BlueGalarBedeQA"
    sonia=(35,17),(35,18),8,"trainer_BLUE_GALAR_SONIA_QA"
    mf=flags(raw["mine"],role["mine"])
    mine_cells={cell for cell,values in mf.items() if values and all(p!=15 and tag!=10 for p,tag in values)}-{bede[0]}
    mseen=distances(mine_cells,mf,(32,43))
    ctx.check({bede[1],(16,1)}<=set(mseen),"Bede contact blocks the approved dry path")
    rmeta=json.loads((faces/"03-rota-03-v2.json").read_bytes())["geometria"]["visual_mask_rows"]
    rf=flags(raw["r03"],role["r03"])
    ctx.check(all(rmeta[y][x]=="P" for x,y in sonia[:2]),"Sonia must be on the dry factory shoulder")
    dry={cell for cell,values in rf.items() if values and all(p!=15 and tag!=10 for p,tag in values)
         and rmeta[cell[1]][cell[0]] in ".P"}-{sonia[0]}
    from_city=distances(dry,rf,(56,28))
    from_mine=distances(dry,rf,(19,1))
    ctx.check(len(from_city)==1092 and from_city.get((19,1))==64 and
         from_city.get(sonia[1])==31 and from_mine.get(sonia[1])==35 and
         not ({(37,9),(8,9),(34,18)} & {sonia[0],sonia[1]}) and
         (37,9) not in from_city and (8,9) not in from_city,
         "Sonia moved from shoulder, overlapped sign or opened dry shortcut")
    registry=json.loads((Path(__file__).with_name("extended_registry.json")).read_bytes())
    bodies,receipt=assemble(ctx=ctx,pages=pages,probe=corridors.check_cell,
        actor_probe=dry_visual_actor,raw=raw,roles=role,archive=archives,
        actors={"first_mine_bede":bede,"route3_sonia":sonia},
        registry=registry,live_ids=set(),files_for_new_ids=set(),fixed_targets=set(),pbs_targets=set())
    # Empty live inputs are valid here only because no live game tree is read
    # or mounted. A future mount must supply actual Data/PBS occupancy.
    ctx.check(sum(len(row["authored_events"]) for row in receipt["rooms"].values())==10 and
        all(sha256(bodies[k]).hexdigest()==r["native_candidate_sha256"] for k,r in receipt["rooms"].items()),
        "detached event ledger differs")
    receipt.update(source_commit=os.environ["GITHUB_SHA"],edges=8,staged_actors=2,sonia_shoulder=[35,17,35,18,8],
                   base_game_read=False,production_ids_assigned=False)
    (out/"galar-g03-detached-materialized-receipt.json").write_text(json.dumps(receipt,sort_keys=True)+"\n",encoding="utf-8")
    print("MAPID_GALAR_G03_DETACHED_REAL_GEOMETRY_AND_ACTIONS_OK rooms=5 doors=8 bede=1 sonia=1 dry_road_64=true native=false installer=false")
    return bodies, role, receipt

if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
