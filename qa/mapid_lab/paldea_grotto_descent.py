"""One-way physical ledge hypothesis in a throwaway map; no events, files or runtime activation."""
from hashlib import sha256

import paldea_cabo_poco as kanto
import paldea_grotto_high_ledge as high

EAST_TILE=1205
SLOT=1
BASE="7e03c1821f07e03c7b5d52e5c3459ad55f4d955a75b64ff15ed4727b7bdb4f71"
CANDIDATE="436bfb4d071bbbcff9526744315ae10163fc613796365a9f079ecc633fc14ac0"
ROWS={
    "approach":high.DESCEND_APPROACH,
    "cap":high.DESCEND_CAP,
    "cap_north":(27,9),
    "cap_south":(27,11),
    "landing":high.LOWER_LANDING,
}
MOTION={2:(0,1),4:(-1,0),6:(1,0),8:(0,-1)}
LAYER=1
MARKER="MAPID_PALDEA_A03I_ONE_WAY_LEDGE_MODEL_ONLY"


def vector(pos,distance,delta):
    return tuple(i+distance*j for i,j in zip(pos,delta))


def evaluate_local_move(tiles,shape,observations,at,d):
    """Only for the five audited dry positions and one-tile actors, not a runtime shim."""
    w,h=shape
    def row(pos):
        x,y=pos
        kanto.need(0<=x<w and 0<=y<h,"out of local subgraph")
        return [tiles[x+y*w+i*w*h] for i in (0,1,2)]

    def terrain(pos):
        # All nonempty tiles used in this local proof have audited priority zero.
        for v in reversed(row(pos)):
            if v:
                item=observations[v]
                kanto.need(item["priority"]==0,"unknown top layer priority")
                return item
        raise ValueError("empty local terrain")

    def stand(pos,direction):
        a=terrain(pos)
        bit=(1<<((direction//2)-1))&15 if direction else 0
        return a["mask"]!=15 and a["mask"]&bit==0

    direction=MOTION[d]
    edge=vector(at,1,direction)
    if not stand(at,d) or not stand(edge,10-d):
        return "blocked",at
    if terrain(edge)["terrain"]==1:
        landing=vector(at,2,direction)
        return ("jump",landing) if stand(landing,0) else ("blocked",at)
    return "walk",edge


def audit(frontier_poco,frontier_grotto,receipt,previous):
    kanto.need(receipt["source_archive"]==high.ARCHIVE and receipt["slot"]==SLOT and
               (receipt["pass_sha"],receipt["terrain_sha"],receipt["priority_sha"])==
               tuple(kanto.TABLE_HASHES[p] for p in ("@passages","@terrain_tags","@priorities")) and
               receipt["baseline_sha"]==BASE and receipt["candidate_sha"]==CANDIDATE and not receipt["native_verified"],
               "unknown Kanto source ledge evidence")
    examples=receipt["kanto_east_examples"]
    kanto.need([(v["map_id"],v["label"],v["tile"],v["at"]) for v in examples]==[
        (33,"Route 4",EAST_TILE,[112,17]),(53,"Route 24",EAST_TILE,[25,7])],
        "Kanto authored east ledge analogies changed")
    exact={int(k):v for k,v in receipt["used"].items()}
    kanto.need(exact[EAST_TILE]==dict(mask=13,priority=0,terrain=1),"not the authored east-ledge tile")
    masks=[0]*4400
    for v,mask in previous["used_passage_nibbles"].items():
        masks[int(v)]=mask
    prior,proof=high.plan(frontier_poco,frontier_grotto,high.poco.terrain(frontier_poco),
                          high.cave.terrain(frontier_grotto),masks,SLOT)
    kanto.need(proof["candidate_sha256"]==BASE and proof["actual_transfer_events"]==0,
               "A03h no longer the closed preimage")
    m=kanto.loads(prior)
    w,h=m.attrs["@width"],m.attrs["@height"]
    cells=list(kanto.table(m.attrs["@data"],3,w,h,3))
    for role,(x,y) in ROWS.items():
        expected=receipt["positions"][role]
        kanto.need(expected==[cells[x+y*w+i*w*h] for i in (0,1,2)],"altered local ledge preimage")
    kanto.need(evaluate_local_move(cells,(w,h),exact,ROWS["approach"],6)==("blocked",ROWS["approach"]),
               "the original sealed candidate was already open")
    work=cells.copy()
    x,y=ROWS["cap"]
    at=x+y*w+LAYER*w*h
    kanto.need(work[at]==high.CAP and not work[at+w*h],"ledge must replace only a single solid foreground cap")
    work[at]=EAST_TILE
    downhill=evaluate_local_move(work,(w,h),exact,ROWS["approach"],6)
    uphill=evaluate_local_move(work,(w,h),exact,ROWS["landing"],4)
    sides=[evaluate_local_move(work,(w,h),exact,ROWS[name],d)
         for name,d in (("cap_north",2),("cap_south",8))]
    kanto.need(downhill==("jump",ROWS["landing"]) and uphill==("blocked",ROWS["landing"]) and
               all(t[0]=="blocked" for t in sides),"one-way edge or lateral guard does not hold")
    kanto.need([j for j,(a,b) in enumerate(zip(cells,work)) if a!=b]==[at],
               "detached proof modified other edges or map terrain")
    raw=kanto.pack(frontier_poco,SLOT,[work[k*w*h:(k+1)*w*h] for k in range(3)])
    kanto.need(sha256(raw).hexdigest()==CANDIDATE and not kanto.loads(raw).attrs["@events"] and
               not kanto.loads(raw).attrs["@encounter_list"],"unexpected ledge hash or runtime actions")
    return dict(marker=MARKER,engine_model="essentials_v21_1_dry_same_map_only",
                map_id=8028,descent=downhill,reverse=uphill,side_inputs_blocked=2,changed_candidate_cells=1,
                original_map_still_closed=True,original_sha=BASE,discarded_candidate_sha=CANDIDATE,
                transfer_events=0,events=0,files_written=0,native_executed=False,installed=False)


def inputs():
    p,c,*_=high.source_inputs()
    return p,c,kanto.json_read(kanto.HERE/"paldea_grotto_descent_palette_receipt.json"),\
        kanto.json_read(kanto.HERE/"paldea_grotto_high_ledge_receipt.json")
