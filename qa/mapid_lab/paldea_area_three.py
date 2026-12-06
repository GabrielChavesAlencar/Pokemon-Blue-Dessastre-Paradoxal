"""A04w · Sealed eastward rocky corridor drawn in the pinned Kanto palette."""
from collections import deque
import hashlib

import paldea_cabo_poco as cabo
from paldea_area_two import FOOTPRINTS, CAP, STONE

ID, KEY = 8014, "paldea:sv:province_03"
W, H = 60, 38
EMARK = "MAPID_PALDEA_A04W_AREA_THREE_KANTO_TERRAIN_OK"
MAP, INDEX = "Data/Map8014.rxdata", "Data/MapInfos.rxdata"
EDGES = {"mesagoza_east_gate": ((1,15),(0,15),"paldea:sv:mesagoza",8002),
         "artazon_west": ((58,25),(59,25),"paldea:sv:artazon",8004)}
LANDMARKS = {"center_front": (10,23), "canyon_turn": (31,21),
             "watchtower_foot": (35,20), "artazon_approach": (55,25)}
ROAD = ((1,31,13,17),(29,33,18,27),(34,58,23,27))
NARROWS = {20: range(13,18), 42: range(23,28)}
RIDGE_FACES = ((3,15,7),(24,36,8),(45,56,10),(5,16,31),(29,39,32),(50,55,33))
PROPS = {"center": ((7,19), FOOTPRINTS["center"][1]),
         "watchtower": ((34,14), FOOTPRINTS["watchtower"][1])}


def own(registry,catalog):
    occupied=cabo.validate(registry)
    cabo.need(catalog["owner"]=="paldea","wrong Area Three catalog")
    for key,mid in [(KEY,ID),*((r[2],r[3]) for r in EDGES.values())]:
        record=registry["maps"].get(key,{})
        rows=[x for x in catalog["maps"] if x["key"]==key or x["id"]==mid]
        cabo.need(occupied.get(mid)==key and record.get("owner")=="paldea"
                  and record.get("state")=="reserved" and record.get("evidence")==cabo.PLAN
                  and len(rows)==1 and (rows[0]["key"],rows[0]["id"],rows[0]["state"])==
                  (key,mid,"reference_only"),f"Area Three reservation changed: {key}")


def geometry():
    planes=[[0]*(W*H) for _ in range(3)]
    for y in range(H):
        for x in range(W):
            n=x+y*W
            planes[0][n]=540+(x*5+y*7+x*y)%4
            if x in (0,W-1) or y in (0,H-1) or x in NARROWS and y not in NARROWS[x]:
                planes[1][n]=STONE
    for x1,x2,y1,y2 in ROAD:
        for y in range(y1,y2+1):
            for x in range(x1,x2+1):
                n=x+y*W
                cabo.need(not planes[1][n],"road overlaps the canyon wall")
                planes[0][n]=484+(x+3*y)%4
    for x1,x2,y in RIDGE_FACES:
        for x in range(x1,x2+1):
            n=x+y*W
            cabo.need(not planes[1][n] and planes[0][n]>=540,"a rock face cuts the road")
            planes[1][n]=1184 if x==x1 else 1178 if x==x2 else STONE
    for (x0,y0), facade in PROPS.values():
        for dy,row in enumerate(facade):
            for dx,tile in enumerate(row):
                n=x0+dx+(y0+dy)*W
                cabo.need(not planes[1][n] and planes[0][n]>=540,"facade overlaps the road or rocks")
                planes[1][n],planes[2][n]=STONE,tile
    for _approach,(x,y),_key,_id in EDGES.values():
        n=x+y*W
        cabo.need(planes[1][n]==STONE and not planes[2][n],"unprotected closure")
        planes[1][n]=CAP
    return planes


def verify(planes,passages,priorities):
    cabo.need(len(planes)==3 and all(len(p)==W*H for p in planes),"invalid Area Three dimensions")
    def permits(pos,bit):
        x,y=pos
        return 0<=x<W and 0<=y<H and all(not p[x+y*W] or not passages[p[x+y*W]]&bit for p in planes)
    def visit(start,closed=frozenset()):
        todo,seen=deque([start]),{start}
        while todo:
            x,y=here=todo.popleft()
            for dx,dy,outward,inward in cabo.DIR:
                to=(x+dx,y+dy)
                if to not in seen and to not in closed and permits(here,outward) and permits(to,inward):
                    todo.append(to)
                    seen.add(to)
        return seen
    west,east=(row[0] for row in EDGES.values())
    reachable=visit(west)
    for label,p in ((*LANDMARKS.items(),("eastern_cap_approach",east),("western_cap_approach",west))):
        cabo.need(permits(p,15) and p in reachable and west in visit(p),f"missing dry round trip: {label}")
    for label,(inside,cap,_key,_id) in EDGES.items():
        cabo.need(sum(abs(a-b) for a,b in zip(inside,cap))==1 and
                  all(not permits(cap,bit) for bit in (1,2,4,8)) and cap not in reachable,
                  f"unsealed Area Three cap: {label}")
    cabo.need(all(0<x<W-1 and 0<y<H-1 for x,y in reachable),"Area Three has an unreviewed exit")
    for x,rows in NARROWS.items():
        cut={(x,y) for y in rows}
        cabo.need(cut<=reachable and east not in visit(west,cut) and
                  {(a,b) for a,b in reachable if a==x}==cut,
                  f"the canyon can bypass its only dry gap at x={x}")
    for (x0,y0),facade in PROPS.values():
        for dy,row in enumerate(facade):
            for dx,tile in enumerate(row):
                p=(x0+dx,y0+dy)
                n=p[0]+p[1]*W
                cabo.need(planes[2][n]==tile and p not in reachable and
                          ((passages[tile]&15)==15 or priorities[tile]>0) and
                          all(not permits(p,bit) for bit in (1,2,4,8)),
                          "facade would provide a ground-level passage")
    return len(reachable)


def prepare(read,mode,registry,catalog):
    own(registry,catalog)
    old,slot,passage,art=cabo.anchor_pallet(read,mode,expected_open_id=ID)
    palette=cabo.loads(read("Data/Tilesets.rxdata"))[slot]
    priority=cabo.table(palette.attrs["@priorities"],1,4400,1,1)
    planes=geometry()
    count=verify(planes,passage,priority)
    world=cabo.pack({"width":W,"height":H},slot,planes)
    m=cabo.loads(world).attrs
    cabo.need(not m["@events"] and not m["@encounter_list"] and not m["@autoplay_bgm"]
              and not m["@autoplay_bgs"],"unexpected Area Three map behavior")
    info=cabo.RubyObject("RPG::MapInfo",{"@name":b"South Province (Area Three)","@parent_id":0,
                                       "@expanded":False,"@scroll_x":W*16,"@scroll_y":H*16,
                                       "@order":max(x.attrs["@order"] for x in old.values())+1})
    index=cabo.serialize({**old,ID:info})
    cabo.need(cabo.loads(index)=={**old,ID:info},"Area Three changed an existing MapInfo")
    return {MAP:world,INDEX:index},{
        "marker":EMARK,"map_id":ID,"width":W,"height":H,
        "walkable_cells_static":count,"preserved_index_entries":len(old),
        "map_sha256":hashlib.sha256(world).hexdigest(),"palette":art,
        "canyon_gaps":[len(x) for x in NARROWS.values()],"landmarks":len(LANDMARKS),
        "sealed_caps":len(EDGES),"events":0,"transfers":0,
        "materialized_to_installation":False,"native_gameplay_tested":False,
    }
