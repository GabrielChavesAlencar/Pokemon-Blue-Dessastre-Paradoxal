"""Read-only audit for the approved Route 2 V2 road polygon, not game collision."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import sys

SOURCE = Path(__file__).resolve().parents[1] / "mapid_lab/unova-r02-v2-geometry.json"

def inside(x, y, polygon):
    odd = False
    a, b = polygon[-1]
    for c, d in polygon:
        if (b > y) != (d > y) and x < (c-a)*(y-b)/(d-b)+a:
            odd = not odd
        a, b = c, d
    return odd

def audit(geometry, png=None):
    g = geometry
    if not (g["mapid"] == 4047 and g["visual_revision"] == "V2" and
            g["preview_size_cells"] == [64,64] and g["native_size"] == [32,34]):
        raise ValueError("Unexpected Route 2 V2 identity")
    src = g["native_events"]
    if (src["ingress"]["map"], src["ingress"]["event"], src["return"]["to"],
        src["shoes"]["event"], src["bianca"]["event"], src["north"]["transfer_written"]) != (4005,3,4005,2,3,False):
        raise ValueError("Expected guarded Route 2 topology")
    if png is not None and sha256(png.read_bytes()).hexdigest() != g["output_sha256"]["map"]:
        raise ValueError("Not the approved clean V2 PNG")
    p = g["preview"]
    cells = {(x,y) for x in range(64) for y in range(64)
             if inside(x+.5,y+.5,p["main_road_polygon"])}
    start = tuple(src["return"]["preview_visual_threshold"])
    nx, ny = src["north"]["preview_heading_xy"]
    end = (nx,ny+1)
    if {start, end} - cells or (nx,ny) in cells:
        raise ValueError("Visual anchors disagree with reference road")
    # Flanks measured from the approved PNG: west of the lowest ledge,
    # east of both upper ledges, without opening terraces or the north.
    flank_rects = [(17,34,18,38),(17,34,20,34),(17,38,20,38),
                   (43,15,43,23),(41,15,43,15),(41,23,43,23)]
    flank_cells = {(i,j) for x,y,X,Y in flank_rects for i in range(x,X+1) for j in range(y,Y+1)}
    candidate = cells | flank_cells
    if (nx,ny) in candidate or any(y==0 or y>=42 or x<=0 or x>=63 for x,y in flank_cells):
        raise ValueError("Visual flank proposal opens an edge or reaches Strength")
    def dist(a, target, honor_ledges, allowed=cells):
        seen = {a}; q = deque([(a,0)])
        while q:
            (x,y),steps = q.popleft()
            if (x,y) == target:
                return steps
            for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
                n = (x+dx,y+dy)
                if n not in allowed or n in seen:
                    continue
                if honor_ledges and dy < 0 and any(lo <= x+.5 <= hi and y-.5 < row < y+.5
                        for lo,hi,row in p["south_only_visual_ledges"]):
                    continue
                seen.add(n); q.append((n,steps+1))
        return None
    return {"mapid":4047,"visual_only":True,"bound_events":False,"north_activated":False,
            "scanned_approved_png":png is not None,"road_cells":len(cells),
            "north_ignoring_ledges":dist(start,end,False),
            "north_with_candidate_one_way_ledges":dist(start,end,True),
            "south_with_candidate_one_way_ledges":dist(end,start,True),
            "flank_grid_cells_added":len(candidate-cells),
            "north_with_candidate_flanks":dist(start,end,True,candidate),
            "south_with_candidate_flanks":dist(end,start,True,candidate),
            "candidate_flanks_mounted":False}

if __name__ == "__main__":
    print(json.dumps(audit(json.loads(SOURCE.read_bytes()),
                           Path(sys.argv[1]) if len(sys.argv)==2 else None), indent=2))
