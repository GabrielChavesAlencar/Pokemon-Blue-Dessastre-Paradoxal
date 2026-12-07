"""A07d: authored inland approach to the closed Schedar road; no mission or travel."""
from collections import deque
import json

import paldea_a07c_east_one as base

W,H = base.W,base.H
cabo = base.cabo
CAP = base.prior.CAP  # documented blocked Kanto tile
SHOULDERS = {(22,y) for y in range(1,10)} | {(34,y) for y in range(1,10)}
SHOULDERS |= {(x,9) for x in (*range(23,26),*range(31,34))}
TERMINAL = {(x,1) for x in range(26,31)}
MOUTH = {(x,9) for x in range(26,31)}
COURT = (28,4)
END = (28,2)


def geometry():
    grid=base.geometry()
    for x,y in SHOULDERS | TERMINAL:
        n=x+y*W
        cabo.need(grid[1][n]==grid[2][n]==0 and grid[0][n] not in base.prior.DIRT,
                  "proposed road shoulder overlaps the A07c route or prop")
        grid[1][n]=CAP if (x,y) in TERMINAL else base.prior.STONE
    return grid


def proof(grid, receipt):
    total=base.verify(grid,receipt=receipt)
    original=base.geometry()
    cabo.need(grid[0]==original[0] and grid[2]==original[2],
              "baseline ground or props changed")
    changes={(i%W,i//W) for i,(a,b) in enumerate(zip(grid[1],original[1])) if a!=b}
    cabo.need(changes==SHOULDERS|TERMINAL, "unreviewed road shoulder or blocked terminal change")
    cabo.need(all(grid[1][x+y*W]==CAP for x,y in TERMINAL), "terminal marker changed")
    flags={int(k):v for k,v in receipt["passage"].items()}
    def ok(x,y,mask):
        return 0<=x<W and 0<=y<H and not any(
            layer[x+y*W] and flags[layer[x+y*W]]&mask for layer in grid)
    def distance(first,last,denied=()):
        q=deque([(first,0)])
        seen={first}
        while q:
            (x,y),d=q.popleft()
            if (x,y)==last:
                return d
            for dx,dy,a,b in cabo.DIR:
                p=(x+dx,y+dy)
                if p not in seen and p not in denied and ok(x,y,a) and ok(*p,b):
                    seen.add(p)
                    q.append((p,d+1))
        return None
    fork=base.LANDMARKS["inland_fork"]
    length=distance(fork,END)
    cabo.need(length is not None and distance(END,fork)==length and distance(fork,COURT) is not None,
              "no reversible dry approach")
    cabo.need(distance(fork,END,MOUTH) is None, "unreviewed bypass of the road approach")
    cabo.need(all(not any(ok(x,y,bit) for bit in (1,2,4,8)) for x,y in TERMINAL),
              "closed Schedar terminal became walkable")
    blob=cabo.pack({"width":W,"height":H},receipt["palette_id"],grid)
    model=cabo.loads(blob).attrs
    cabo.need(not model["@events"] and not model["@encounter_list"] and
              cabo.table(model["@data"],3,W,H,3)==tuple(v for layer in grid for v in layer),
              "sealed study gained events, encounters, or tile changes on serialization")
    return {"id":base.ID,"static_cells":total,"road_steps_each_way":length,
            "approach_width":len(MOUTH),"blocked_terminal_tiles":len(TERMINAL),
            "sha256":cabo.sha(blob),"mission_implemented":False,"transfers":0,
            "native_gameplay_tested":False,"files_written":0}


if __name__=="__main__":
    receipt=cabo.json_read(cabo.HERE/"paldea_artazon_palette_receipt.json")
    print("MAPID_PALDEA_A07D_SCHEDAR_APPROACH_OK "+json.dumps(proof(geometry(),receipt),sort_keys=True))
