"""Author only the sealed Mesagoza south gate, approaches and academy facade."""
from collections import deque
import hashlib

import paldea_cabo_poco as cabo

ID=8002
KEY="paldea:sv:mesagoza"
LAYOUT="paldea_mesagoza_layout.json"
MARKER="MAPID_PALDEA_A04E_MESAGOZA_SEALED_KANTO_GEOMETRY_OK"
BOUNDARIES=(
    ("south_gate",(26,42),(26,43),"paldea:sv:province_01",8012),
    ("west_gate",(1,26),(0,26),"paldea:sv:province_02",8013),
    ("east_gate",(52,26),(53,26),"paldea:sv:province_03",8014),
    ("academy_front",(26,9),(26,8),"paldea:sv:academy",8031),
)
MARKS={"south_gate":(26,42),"west_gate":(1,26),"east_gate":(52,26),"plaza":(26,25),
       "stair_foot":(26,18),"top_landing":(26,11),"academy_front":(26,9),
       "west_promenade":(13,26),"east_promenade":(40,26)}
STAIR_TOP=(1153,1154)
STAIR_BOTTOM=(1161,1162)
STONE=1185
CAP=1668
PAVED=(652,653,654,655)
TREE=((872,873,874),(880,881,882),(888,889,890))
SHELL=((1968,1969,*([1970]*9),1971,1972),
       (1968,1969,*([1970]*9),1971,1972),
       (1976,1977,*([1978]*9),1979,1980),
       (1984,1985,*([1986]*9),1987,1988),
       (2000,2001,*([2005]*9),2006,2007),
       (2008,2009,*([2005]*9),2006,2007))


def own_slot(reg,catalog):
    ids=cabo.validate(reg)
    cabo.need(catalog["owner"]=="paldea","wrong catalog owner")
    for key,mid in ((KEY,ID),*((key,mid) for _,_,_,key,mid in BOUNDARIES)):
        row=reg["maps"].get(key,{})
        matches=[m for m in catalog["maps"] if m["key"]==key or m["id"]==mid]
        cabo.need(ids.get(mid)==key and row.get("owner")=="paldea" and row.get("state")=="reserved"
            and row.get("evidence")==cabo.PLAN and len(matches)==1 and matches[0]["key"]==key
            and matches[0]["id"]==mid and matches[0]["state"]=="reference_only",
            f"unconfirmed Mesagoza identity or neighbor: {key}")


def validate_layout(doc):
    cabo.need((doc["format"],doc["key"],doc["map_id"],doc["width"],doc["height"])==
         ("blue-mapid-paldea-mesagoza-a04e-v1",KEY,ID,54,44),"unexpected Mesagoza bounds")
    cabo.need(doc["edges"]==[dict(role=r,approach=list(a),cap=list(c),target=k)
         for r,a,c,k,_ in BOUNDARIES],"unreviewed boundary or wrong geographic neighbor")
    cabo.need(doc["landmarks"]=={k:list(v) for k,v in MARKS.items()} and
         doc["stairs"]==[24,28,12,17] and doc["terrace"]==[1,52,12,14] and
         doc["schoolshell"]==[20,3],"unreviewed plaza-to-academy geography")


def terrain(doc):
    validate_layout(doc)
    w,h=doc["width"],doc["height"]
    planes=[[0]*(w*h) for _ in range(3)]

    def i(x,y):
        cabo.need(type(x) is int and type(y) is int and 0<=x<w and 0<=y<h,"tile outside boundary")
        return x+w*y

    def rect(box):
        x0,x1,y0,y1=box
        cabo.need(x0<=x1 and y0<=y1,"reversed urban bounds")
        return ((x,y) for y in range(y0,y1+1) for x in range(x0,x1+1))

    for x,y in rect((0,w-1,0,h-1)):
        at=i(x,y)
        planes[0][at]=385+(x+7*y+x*y)%5
        if x in (0,w-1) or y in (0,h-1):
            planes[1][at]=STONE
    for box in doc["axes"]:
        for x,y in rect(box):
            planes[0][i(x,y)]=PAVED[(x+2*y+x*y)%len(PAVED)]
    x0,x1,y0,y1=doc["plaza_ring"]
    for x,y in rect(doc["plaza_ring"]):
        if x in (x0,x1) or y in (y0,y1):
            planes[0][i(x,y)]=653
        elif x in (25,26,27) and y in (24,25,26):
            planes[0][i(x,y)]=655 if (x+y)%2==0 else 654
    sx0,sx1,sy0,sy1=doc["stairs"]
    for x,y in rect(doc["terrace"]):
        if not sx0<=x<=sx1:
            planes[1][i(x,y)]=STONE
    for x,y in rect(doc["stairs"]):
        at=i(x,y)
        cabo.need(not planes[1][at],"stairs overlap the solid terrace")
        pair=STAIR_TOP if y<sy1 else STAIR_BOTTOM
        planes[0][at]=pair[(x-sx0)%2]
    ox,oy=doc["schoolshell"]
    for dy,row in enumerate(SHELL):
        for dx,tile in enumerate(row):
            at=i(ox+dx,oy+dy)
            cabo.need(not planes[1][at] and not planes[2][at],"facade overlaps other built geometry")
            # Essentials may stop at the topmost priority-zero tile. Do
            # not put a passable roof or door above a wall and count on it.
            planes[1][at]=tile
    for stamp,origins in ((TREE,doc["trees"]),(((1446,1447),),doc["benches"]),
                          (((1185,),(1185,)),doc["wall_pillars"])):
        for x,y in origins:
            for dy,row in enumerate(stamp):
                for dx,tile in enumerate(row):
                    at=i(x+dx,y+dy)
                    cabo.need(not planes[1][at] and not planes[2][at] and (x+dx,y+dy) not in MARKS.values(),
                             "decor overlaps pass or known landmark")
                    planes[1][at]=tile
    for role,_,(x,y),_,_ in BOUNDARIES:
        at=i(x,y)
        cabo.need(planes[1][at]!=0,"boundary not anchored to a wall")
        planes[1][at]=CAP

    return planes


def audit(doc,planes,passage):
    validate_layout(doc)
    w,h=doc["width"],doc["height"]
    def allows(p,m):
        x,y=p
        return 0<=x<w and 0<=y<h and all(not row[x+y*w] or not passage[row[x+y*w]]&m for row in planes)

    def reach(start,exclude=frozenset()):
        seen={start}
        todo=deque([start])
        while todo:
            x,y=a=todo.popleft()
            for dx,dy,out,into in cabo.DIR:
                b=x+dx,y+dy
                if b not in seen and b not in exclude and allows(a,out) and allows(b,into):
                    seen.add(b)
                    todo.append(b)
        return seen

    seed=MARKS["south_gate"]
    reached=reach(seed)
    cabo.need(all(allows(a,15) and a in reached and seed in reach(a) for a in MARKS.values()),
              "missing geography or physically blocked plaza, gates or academy landing")
    cabo.need(all(0<x<w-1 and 0<y<h-1 for x,y in reached),"outer border leaked")
    def first_mask(x,y):
        at=x+y*w
        return next((passage[row[at]]&15 for row in reversed(planes) if row[at]),None)

    ox,oy=doc["schoolshell"]
    cabo.need(all(first_mask(ox+dx,oy+dy)==15
        for dy,row in enumerate(SHELL) for dx in range(len(row))),
        "passable top layer may mask an academy facade barrier in the engine")
    for role,approach,cap,_,_ in BOUNDARIES:
        j=cap[0]+cap[1]*w
        cabo.need(approach in reached and cap not in reached and planes[1][j]==CAP and first_mask(*cap)==15 and not allows(cap,15),
                 f"unsealed {role}")
    sx0,sx1,sy0,sy1=doc["stairs"]
    stairs={(x,y) for y in range(sy0,sy1+1) for x in range(sx0,sx1+1)}
    cabo.need(all(allows(p,15) and p in reached for p in stairs) and
         MARKS["academy_front"] not in reach(seed,stairs),"stair flight blocked or side route bypasses the terrace")
    cabo.need(all(planes[0][x+y*w] in STAIR_TOP+STAIR_BOTTOM for x,y in stairs),"stairs not built from the audited art")
    return dict(walkable_cells_static=len(reached),stairs_cells=len(stairs),closed_caps=4)


def prepare(read_file,mode,doc,reg,catalog):
    own_slot(reg,catalog)
    index,slot,passes,art=cabo.anchor_pallet(read_file,mode,expected_open_id=ID)
    geometry=terrain(doc)
    info=cabo.RubyObject("RPG::MapInfo",{"@name":b"Mesagoza","@parent_id":0,"@expanded":False,
        "@scroll_x":doc["width"]*16,"@scroll_y":doc["height"]*16,
        "@order":max(row.attrs["@order"] for row in index.values())+1})
    figures=audit(doc,geometry,passes)
    mapraw=cabo.pack(doc,slot,geometry)
    indexraw=cabo.serialize({**index,ID:info})
    cabo.need(cabo.loads(indexraw)=={**index,ID:info},"protected Kanto index changed")
    m=cabo.loads(mapraw).attrs
    cabo.need(m["@events"]=={} and m["@encounter_list"]==[],"sealed Mesagoza gained events or encounters")
    return {"Data/Map8002.rxdata":mapraw,"Data/MapInfos.rxdata":indexraw},{
        "marker":MARKER,"map_id":ID,"palette":art,"map_sha256":hashlib.sha256(mapraw).hexdigest(),
        "previous_index_entries_preserved":len(index), **figures,
        "physical_files_written":0,"warps":0,"events":0,"active_services":0,
        "native_walk_tested":False,"academy_interior_mounted":False,
    }


def local_inputs():
    return [cabo.json_read(cabo.HERE/n) for n in (LAYOUT,"extended_registry.json","paldea_lab_candidate.json")]
