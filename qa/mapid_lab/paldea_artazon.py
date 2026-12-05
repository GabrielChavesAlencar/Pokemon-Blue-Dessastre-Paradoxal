"""A07a · Artazon exterior in the pinned Kanto palette; isolated landmark study."""
from collections import deque
from hashlib import sha256

import paldea_cabo_poco as cabo
import paldea_area_three as area
from paldea_los_platos import STAMPS

ID,KEY=8004,"paldea:sv:artazon"
W,H=60,38
MAP,INDEX="Data/Map8004.rxdata","Data/MapInfos.rxdata"
MARK="MAPID_PALDEA_A07A_ARTAZON_CLOSED_EXTERIOR_OK"
STONE,CAP=1185,1668
STREET=(652,653,654,655)
DIRT=(484,485,486,487)
# Retain only directions supported by the city/canyon references. The eastern
# Center is a landmark, not an asserted connection to an unmatched map.
MARKS={"west_center_front":(8,19),"east_center_front":(53,19),
       "central_court":(29,21),"windmill_foot":(29,15),"gym_front":(33,32),
       "sunflora_lawn":(48,31),"north_hedge_fringe":(25,7)}
ENDS={"south_province_three_west":((1,25),(0,25),area.KEY)}
ROADS=((1,9,24,26,STREET),(8,51,20,23,STREET),(25,35,17,22,STREET),
       (27,31,14,16,STREET),(31,35,32,33,STREET),(46,51,30,32,DIRT))
# Original pixel composition from authenticated Kanto tiles, not captured
# geometry or imported sprites. Extend the roof with symmetric blade motifs.
WINDMILL=((0,0,1853,0,0),
          (1853,0,1853,0,1853),
          (0,1853,1853,1853,0),
          (0,0,1853,0,0),
          (1961,1962,1962,1962,1963),
          (1969,1970,1970,1970,1971),
          (1977,1978,1978,1978,1979),
          (1992,1994,1995,1994,1996))
GYM=((1960,1961,1962,1962,1962,1963,1964),
     (1968,1969,1970,1970,1970,1971,1972),
     (1976,1977,1978,1978,1978,1979,1980),
     (1984,1985,1986,1985,1987,1987,1988),
     (1984,1985,1986,1985,1987,1987,1988),
     (1992,1994,1994,1995,1994,1994,1996))
PROPS={"west_center":((5,15),STAMPS["center"]),
       "east_center":((50,15),STAMPS["center"]),
       "windmill":((27,6),WINDMILL),"gym":((30,25),GYM)}
HEDGES=((15,3),(18,3),(21,3),(24,3),(15,6),(15,9),(18,9),(21,9))
LAWN_FENCE=frozenset({(x,y) for x in range(43,55) for y in (27,34)}
                   | {(x,y) for x in (43,54) for y in range(28,34)
                      if (x,y)!=(43,31)})


def own(reg,catalog):
    owners=cabo.validate(reg)
    cabo.need(catalog["owner"]=="paldea","wrong Artazon owner")
    for k,i in ((KEY,ID),(area.KEY,area.ID)):
        row=reg["maps"].get(k,{})
        expected=[e for e in catalog["maps"] if e["key"]==k or e["id"]==i]
        cabo.need(owners.get(i)==k and row.get("state")=="reserved" and row.get("owner")=="paldea"
                  and row.get("evidence")==cabo.PLAN and len(expected)==1
                  and (expected[0]["key"],expected[0]["id"],expected[0]["state"])==(k,i,"reference_only"),
                  f"Artazon has an unreviewed reservation {k}")
    area_side=area.EDGES.get("artazon_west")
    cabo.need(area_side==((58,25),(59,25),KEY,ID),
              "Area Three Artazon source geometry changed")
    at,stop,_dst=ENDS["south_province_three_west"]
    inside,cap=area_side[:2]
    cabo.need((stop[0]-at[0],stop[1]-at[1])==(inside[0]-cap[0],inside[1]-cap[1]),
              "west city approach and east canyon cap do not face each other")

def geometry():
    planes=[[0]*(W*H) for _ in range(3)]
    for y in range(H):
        for x in range(W):
            n=x+y*W
            planes[0][n]=385+(x+3*y+x*y)%5
            if x in (0,W-1) or y in (0,H-1):
                planes[1][n]=STONE
    for x1,x2,y1,y2,ground in ROADS:
        for y in range(y1,y2+1):
            for x in range(x1,x2+1):
                n=x+y*W
                cabo.need(planes[1][n]==0,"street opens an exterior border")
                planes[0][n]=ground[(x+2*y+x*y)%4]
    for (x0,y0),rows in [*PROPS.values(),*((p,STAMPS["tree"]) for p in HEDGES)]:
        for dy,row in enumerate(rows):
            for dx,tile in enumerate(row):
                if not tile:
                    continue
                n=x0+dx+(y0+dy)*W
                cabo.need(planes[1][n]==0 and planes[0][n]<484,"structure overlaps the authored path")
                planes[1][n],planes[2][n]=STONE,tile
    for x,y in LAWN_FENCE:
        n=x+y*W
        cabo.need(not planes[1][n] and planes[0][n]<484,"fence crosses authored terrain")
        planes[1][n]=STONE
    for _p,(x,y),_dst in ENDS.values():
        n=x+y*W
        cabo.need(planes[1][n]==STONE and planes[2][n]==0,"exterior cap tile was displaced")
        planes[1][n]=CAP
    return planes


def audit(planes,passage,priority):
    cabo.need(len(planes)==3 and all(len(i)==W*H for i in planes),"wrong Artazon dimensions")
    def allows(pt,mask):
        x,y=pt
        return 0<=x<W and 0<=y<H and all(not layer[x+y*W] or not passage[layer[x+y*W]]&mask
                                          for layer in planes)
    def visit(seed,exclude=()):
        seen={seed}
        todo=deque([seed])
        while todo:
            x,y=p=todo.popleft()
            for dx,dy,s,t in cabo.DIR:
                q=x+dx,y+dy
                if q not in seen and q not in exclude and allows(p,s) and allows(q,t):
                    seen.add(q)
                    todo.append(q)
        return seen
    seed=ENDS["south_province_three_west"][0]
    reached=visit(seed)
    for label,p in [*MARKS.items(),*((name,row[0]) for name,row in ENDS.items())]:
        cabo.need(allows(p,15) and p in reached and seed in visit(p),f"Artazon dry route missing: {label}")
    for role,(inside,cap,_dst) in ENDS.items():
        cabo.need(sum(abs(a-b) for a,b in zip(inside,cap))==1 and cap not in reached and
                  not any(allows(cap,n) for n in (1,2,4,8)),f"unsealed Artazon edge: {role}")
    cabo.need(all(0<x<W-1 and 0<y<H-1 for x,y in reached),"unreviewed walk out of Artazon")
    for (x0,y0),rows in [*PROPS.values(),*((p,STAMPS["tree"]) for p in HEDGES)]:
        for dy,row in enumerate(rows):
            for dx,tile in enumerate(row):
                if not tile:
                    continue
                p=(x0+dx,y0+dy)
                n=p[0]+p[1]*W
                cabo.need(p not in reached and planes[1][n]==STONE and planes[2][n]==tile and
                          ((passage[tile]&15)==15 or priority[tile]>0),f"walkable ground-level building overlay: {tile}@{p}")
    cabo.need(all(not allows(p,15) and p not in reached for p in LAWN_FENCE),
              "garden border unlocked")
    gate=(43,31)
    cabo.need(gate in reached and MARKS["sunflora_lawn"] not in visit(seed, exclude={gate}),
              "garden has an unreviewed second entrance")
    return len(reached)


def prepare(read_file,mode,registry,catalog):
    own(registry,catalog)
    old,slot,passage,palette=cabo.anchor_pallet(read_file,mode,expected_open_id=ID)
    palette_object=cabo.loads(read_file("Data/Tilesets.rxdata"))[slot]
    priorities=cabo.table(palette_object.attrs["@priorities"],1,4400,1,1)
    planes=geometry()
    count=audit(planes,passage,priorities)
    out=cabo.pack({"width":W,"height":H},slot,planes)
    m=cabo.loads(out).attrs
    cabo.need(not m["@events"] and not m["@encounter_list"] and not m["@autoplay_bgm"] and
              not m["@autoplay_bgs"],"exterior-only candidate gained in-game behavior")
    info=cabo.RubyObject("RPG::MapInfo",{"@name":b"Artazon","@parent_id":0,"@expanded":False,
                                       "@scroll_x":W*16,"@scroll_y":H*16,
                                       "@order":max(v.attrs["@order"] for v in old.values())+1})
    idx=cabo.serialize({**old,ID:info})
    cabo.need(cabo.loads(idx)=={**old,ID:info},"protected map index changed")
    return {MAP:out,INDEX:idx},{
        "marker":MARK,"map_id":ID,"width":W,"height":H,"static_cells":count,
        "landmarks":len(MARKS),"closed_caps":len(ENDS),"events":0,"transfers":0,
        "preserved_index_entries":len(old),"palette":palette,"map_sha256":sha256(out).hexdigest(),
        "native_gameplay_tested":False,"campaign_advanced":False,
    }
