"""A07c: authored, sealed dry inland study of Paldea's East Province Area One."""
from collections import deque
import json

import paldea_artazon as prior

cabo = prior.cabo
ID = 8021  # existing reservation; this study does not allocate or register it
W, H = 52, 36
ROADS = ((8,13,26,32),(8,30,24,27),(27,30,14,25),(26,30,3,15),
         (29,37,14,16))
LANDMARKS = {"artazon_facing_apron":(10,30), "inland_fork":(29,15),
             "separate_area_one_center_front":(37,16), "schedar_road_lookout":(28,4),
             "raised_inland_viewpoint":(20,12)}
CENTER_X, CENTER_Y = 34, 10
TREES = ((4,7),(7,5),(5,16),(11,16),(15,18),(39,24),(36,27),(19,30))
RIDGES = ((13,21,7,9),(13,15,10,12),(15,20,6,6),(35,40,5,6),(34,39,22,22))


def geometry():
    p = [[0]*(W*H) for _ in range(3)]
    def stamp(x,y,rows):
        for dy,row in enumerate(rows):
            for dx,tile in enumerate(row):
                if tile:
                    n = x+dx+(y+dy)*W
                    cabo.need(p[1][n]==0 and p[0][n] not in prior.DIRT,
                              "decoration intersects inland road or cliff")
                    p[1][n],p[2][n] = prior.STONE,tile
    for y in range(H):
        for x in range(W):
            n = x+y*W
            p[0][n] = 385+(x+3*y+x*y)%5
            if x in (0,W-1) or y in (0,H-1) or x>=44:
                p[1][n] = prior.STONE   # no coastal reconstruction or hidden dry route
    for x0,x1,y0,y1 in RIDGES:
        for y in range(y0,y1+1):
            for x in range(x0,x1+1):
                p[1][x+y*W] = prior.STONE
    for x0,x1,y0,y1 in ROADS:
        for y in range(y0,y1+1):
            for x in range(x0,x1+1):
                n=x+y*W
                cabo.need(p[1][n]==0, "road cuts a sealed edge")
                p[0][n]=prior.DIRT[(x+2*y)%len(prior.DIRT)]
    stamp(CENTER_X,CENTER_Y,prior.STAMPS["center"])
    for x,y in TREES:
        stamp(x,y,prior.STAMPS["tree"])
    return p


def verify(p, *, receipt):
    cabo.need(len(p)==3 and all(len(layer)==W*H for layer in p),"wrong map shape")
    passage={int(k):v for k,v in receipt["passage"].items()}
    priority={int(k):v for k,v in receipt["priority"].items()}
    cabo.need(receipt["palette_id"]==1 and receipt["table_sha256"]==cabo.TABLE_HASHES,
              "wrong pinned Kanto Outside palette")
    cabo.need(all(v==0 or v in passage and v in priority for layer in p for v in layer),
              "unverified tile")
    def allows(x,y,mask):
        return (0<=x<W and 0<=y<H and
                all(not layer[x+y*W] or not passage[layer[x+y*W]] & mask for layer in p))
    for y in range(H):
        for x in range(W):
            n=x+y*W
            if x in (0,W-1) or y in (0,H-1) or x>=44:
                cabo.need(not any(allows(x,y,bit) for bit in (1,2,4,8)),
                          "open edge or invented coast")
            if p[2][n]:
                cabo.need(p[1][n]==prior.STONE and
                          (passage[p[2][n]]==15 or priority[p[2][n]]>0),
                          "walkable building or tree footprint")
    def visit(seed):
        cabo.need(allows(*seed,15),"blocked landmark")
        seen={seed}
        q=deque([seed])
        while q:
            x,y=q.popleft()
            for dx,dy,a,b in cabo.DIR:
                t=(x+dx,y+dy)
                if t not in seen and allows(x,y,a) and allows(*t,b):
                    q.append(t)
                    seen.add(t)
        return seen
    start=LANDMARKS["artazon_facing_apron"]
    reached=visit(start)
    for label,pos in LANDMARKS.items():
        cabo.need(pos in reached and allows(*pos,15) and start in visit(pos),
                  "landmark disconnected: "+label)
    return len(reached)


def study():
    receipt=cabo.json_read(cabo.HERE/"paldea_artazon_palette_receipt.json")
    reg=cabo.json_read(cabo.HERE/"extended_registry.json")
    catalog=cabo.json_read(cabo.HERE/"paldea_lab_candidate.json")
    ref=cabo.json_read(cabo.HERE/"paldea_a07b_east_one_reference.json")
    owner=cabo.validate(reg)
    key=owner[ID]
    row=reg["maps"][key]
    listing=[e for e in catalog["maps"] if e["id"]==ID]
    cabo.need(row["owner"]=="paldea" and row["state"]=="reserved" and row["evidence"]==cabo.PLAN
              and len(listing)==1 and (listing[0]["key"],listing[0]["state"])==(key,"reference_only"),
              "reservation changed")
    cabo.need(ref["ids"]["area_one"]==ID and all(r["endpoints"] is None for r in ref["routes"].values()),
              "references now have different reviewed endpoints")
    planes=geometry()
    n=verify(planes,receipt=receipt)
    blob=cabo.pack({"width":W,"height":H},receipt["palette_id"],planes)
    out=cabo.loads(blob).attrs
    cabo.need((out["@width"],out["@height"],out["@tileset_id"])==(W,H,1) and
              not (out["@events"] or out["@encounter_list"] or out["@autoplay_bgm"] or out["@autoplay_bgs"]),
              "unexpected dimensions/palette or behavior in serialized study")
    cabo.need(cabo.table(out["@data"],3,W,H,3)==tuple(v for p in planes for v in p),
              "tile serialization changed a layer")
    return {"map":ID,"static_cells":n,"landmarks":len(LANDMARKS),"sha256":cabo.sha(blob),
            "allocations":0,"transfers":0,"events":0,"files_written":0,"native_gameplay_tested":False}


if __name__=="__main__":
    print("MAPID_PALDEA_A07C_INLAND_STUDY_OK "+json.dumps(study(),sort_keys=True))
