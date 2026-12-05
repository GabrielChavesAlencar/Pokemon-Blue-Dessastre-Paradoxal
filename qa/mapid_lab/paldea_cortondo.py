"""A06a · Original closed Cortondo exterior in the exact Kanto palette."""
from collections import deque
from hashlib import sha256

import paldea_cabo_poco as cabo
import paldea_area_two as area
from paldea_los_platos import STAMPS

ID,KEY=8003,"paldea:sv:cortondo"
W,H=52,34
MAP,INDEX="Data/Map8003.rxdata","Data/MapInfos.rxdata"
MARK="MAPID_PALDEA_A06A_CORTONDO_CLOSED_EXTERIOR_OK"
STONE,CAP=1185,1668
STREET=(652,653,654,655)
DIRT=(484,485,486,487)
MARKS={"center_east_front":(44,11),"center_west_front":(6,11),
       "main_street":(25,15),"patisserie_front":(19,25),
       "gym_front":(31,29),"olive_fork":(11,6),"orchard_edge":(9,24)}
ENDS={
    "area_two_east":((48,1),(48,0),area.KEY),
    "west_orchard":((1,15),(0,15),None),
    "northwest_olive_roll":((11,1),(11,0),None),
}
ROADS=((1,50,13,16,STREET),(10,12,1,12,DIRT),(48,50,1,12,DIRT),(29,33,17,21,STREET),
       (16,22,24,25,STREET),(28,34,28,30,STREET),(35,37,18,29,STREET))
BAKERY=cabo.PATTERNS["player_home"]
# Artwork only: separate gym building south-central; a taller silhouette so
# its reception is not confused with the bakery or the two Centers.
GYM=((1960,1961,1962,1962,1962,1963,1964),
     (1968,1969,1970,1970,1970,1971,1972),
     (1976,1977,1978,1978,1978,1979,1980),
     (1984,1985,1986,1985,1987,1987,1988),
     (1984,1985,1986,1985,1987,1987,1988),
     (1992,1994,1994,1995,1994,1994,1996))
PROPS={
    "center_west":((3,7),STAMPS["center"]),
    "center_east":((41,7),STAMPS["center"]),
    "bakery":((17,19),BAKERY),
    "gym":((28,22),GYM),
}
ORCHARDS=((2,2),(5,2),(14,3),(2,21),(5,21),(2,27),(5,27))


def own(reg,catalog):
    owners=cabo.validate(reg)
    cabo.need(catalog["owner"]=="paldea","wrong Cortondo owner")
    for k,i in ((KEY,ID),(area.KEY,area.ID)):
        row=reg["maps"].get(k,{})
        expected=[e for e in catalog["maps"] if e["key"]==k or e["id"]==i]
        cabo.need(owners.get(i)==k and row.get("state")=="reserved" and row.get("owner")=="paldea"
                  and row.get("evidence")==cabo.PLAN and len(expected)==1
                  and (expected[0]["key"],expected[0]["id"],expected[0]["state"])==(k,i,"reference_only"),
                  f"Cortondo has an unreviewed reservation {k}")
    area_side=area.ENDS["cortondo_east"]
    cabo.need(area_side==((10,36),(10,37),KEY) and ENDS["area_two_east"][2]==area.KEY,
              "Cortondo may not claim the western terrain using another role")
    at,stop,_dst=ENDS["area_two_east"]
    a,b=area_side[:2]
    cabo.need((stop[0]-at[0],stop[1]-at[1])==(a[0]-b[0],a[1]-b[1]),
              "Cortondo east-side shoulder does not face the Area Two approach")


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
    for (x0,y0),rows in [*PROPS.values(),*((p,STAMPS["tree"]) for p in ORCHARDS)]:
        for dy,row in enumerate(rows):
            for dx,tile in enumerate(row):
                n=x0+dx+(y0+dy)*W
                cabo.need(planes[1][n]==0 and planes[0][n]<484,"structure overlaps the authored path")
                planes[1][n],planes[2][n]=STONE,tile
    for _p,(x,y),_dst in ENDS.values():
        n=x+y*W
        cabo.need(planes[1][n]==STONE and planes[2][n]==0,"exterior cap tile was displaced")
        planes[1][n]=CAP
    return planes


def audit(planes,passage,priority):
    cabo.need(len(planes)==3 and all(len(i)==W*H for i in planes),"wrong Cortondo dimensions")
    def allows(pt,mask):
        x,y=pt
        return 0<=x<W and 0<=y<H and all(not layer[x+y*W] or not passage[layer[x+y*W]]&mask
                                          for layer in planes)
    def visit(seed):
        seen={seed}
        todo=deque([seed])
        while todo:
            x,y=p=todo.popleft()
            for dx,dy,s,t in cabo.DIR:
                q=x+dx,y+dy
                if q not in seen and allows(p,s) and allows(q,t):
                    seen.add(q)
                    todo.append(q)
        return seen
    seed=ENDS["area_two_east"][0]
    reached=visit(seed)
    for label,p in [*MARKS.items(),*((name,row[0]) for name,row in ENDS.items())]:
        cabo.need(allows(p,15) and p in reached and seed in visit(p),f"Cortondo dry route missing: {label}")
    for role,(inside,cap,_dst) in ENDS.items():
        cabo.need(sum(abs(a-b) for a,b in zip(inside,cap))==1 and cap not in reached and
                  not any(allows(cap,n) for n in (1,2,4,8)),f"unsealed Cortondo edge: {role}")
    cabo.need(all(0<x<W-1 and 0<y<H-1 for x,y in reached),"unreviewed walk out of Cortondo")
    for (x0,y0),rows in [*PROPS.values(),*((p,STAMPS["tree"]) for p in ORCHARDS)]:
        for dy,row in enumerate(rows):
            for dx,tile in enumerate(row):
                p=(x0+dx,y0+dy)
                n=p[0]+p[1]*W
                cabo.need(p not in reached and planes[1][n]==STONE and planes[2][n]==tile and
                          ((passage[tile]&15)==15 or priority[tile]>0),"walkable ground-level building overlay")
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
    info=cabo.RubyObject("RPG::MapInfo",{"@name":b"Cortondo","@parent_id":0,"@expanded":False,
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
