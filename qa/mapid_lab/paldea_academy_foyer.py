"""A04x · Detached Academy foyer made from the verified Kanto Museum palette."""
from collections import deque
from hashlib import sha256
from struct import unpack_from

import paldea_cabo_poco as cabo

ID, KEY = 8031, "paldea:sv:academy"
CITY, CITY_KEY = 8002, "paldea:sv:mesagoza"
W,H = 32,24
INDEX, MAP = "Data/MapInfos.rxdata", "Data/Map8031.rxdata"
MARKER = "MAPID_PALDEA_A04X_ACADEMY_FOYER_KANTO_TERRAIN_OK"
ANCHOR, SLOT = 29,18
ART = "Graphics/Tilesets/Museum interior.png"
ART_SHA = "ecc61dafa3f5ba3cad06ed60d7729085d09ef3c3743c3cea9db948d8d3f98a81"
TABLES = {
    "@passages":"851bde36cc48e7efaac373e9dc85a16a65f0c4f6577d7ca06e27dff001e00b3f",
    "@priorities":"a731379978fdb1022c3182566e0926d70a848b9d9541ec0847b1c70c584b770b",
    "@terrain_tags":"976e2e3016dd98aafb4032f58b8590fba4f8bac21cb96ae6fc9792dc343d6dfb",
}
WALL = 394
LANDMARKS = {"entrance_approach":(15,22),"reception_front":(15,9),
             "west_books":(6,13),"east_books":(25,13),"eastern_reading":(24,17),
             "west_stair_front":(8,4),"east_stair_front":(23,4)}
DOOR = (15,23)
STAIRS = ((7,3),(8,3),(9,3),(22,3),(23,3),(24,3))
# Only confirmed non-walkable tiles are assigned as solid furniture.
OBJECTS = (((14,7),((451,452,453,454),(459,460,461,462))),
           ((5,8),((536,537,538),)), ((5,12),((536,537,538),)),
           ((24,8),((536,537,538),)), ((24,12),((536,537,538),)),
           ((24,16),((525,526),)))


def ownership(registry,catalog):
    ids=cabo.validate(registry)
    cabo.need(catalog["owner"]=="paldea","unexpected foyer owner")
    for k,i in ((KEY,ID),(CITY_KEY,CITY)):
        row=registry["maps"].get(k,{})
        entries=[x for x in catalog["maps"] if x["id"]==i or x["key"]==k]
        cabo.need(ids.get(i)==k and row.get("owner")=="paldea" and row.get("state")=="reserved"
                  and row.get("evidence")==cabo.PLAN and len(entries)==1 and
                  (entries[0]["id"],entries[0]["key"],entries[0]["state"])==(i,k,"reference_only"),
                  f"unreviewed Academy reservation: {k}")


def anchor(read):
    old=cabo.loads(read(INDEX))
    cabo.need(type(old) is dict and ID not in old and ANCHOR in old and
              cabo.text(old[ANCHOR].attrs["@name"])=="Pewter Museum","Academy ID occupied or Museum anchor differs")
    source=cabo.loads(read("Data/Map029.rxdata"))
    cabo.need(source.name=="RPG::Map" and source.attrs["@tileset_id"]==SLOT,"wrong Museum map palette")
    tiles=cabo.loads(read("Data/Tilesets.rxdata"))
    p=tiles[SLOT]
    cabo.need(p.name=="RPG::Tileset" and p.attrs["@id"]==SLOT and
              cabo.text(p.attrs["@tileset_name"])=="Museum interior" and
              tuple(cabo.text(name) for name in p.attrs["@autotile_names"])==("",)*7,
              "unexpected Museum tileset identity")
    art=read(ART)
    cabo.need(sha256(art).hexdigest()==ART_SHA and unpack_from(">2I",art,16)==(256,736),
              "Museum graphic differs from the authorized Kanto source")
    for key,val in TABLES.items():
        cabo.need(sha256(p.attrs[key].data).hexdigest()==val,f"Museum {key} differs")
    return old,*(cabo.table(p.attrs[k],1,568,1,1) for k in ("@passages","@priorities"))


def geometry():
    p=[[0]*(W*H) for _ in range(3)]
    for y in range(H):
        for x in range(W):
            i=x+y*W
            p[0][i]=(387,395,396,397,398)[(x*3+y)%5]
            if x in (0,W-1) or y in (0,H-1) or 1<=y<=2:
                p[1][i]=WALL
    for (x0,y0),art in OBJECTS:
        for dy,row in enumerate(art):
            for dx,tile in enumerate(row):
                i=x0+dx+(y0+dy)*W
                cabo.need(not p[1][i],"foyer furniture overlaps")
                p[1][i]=tile
    for x,y in STAIRS:
        i=x+y*W
        p[1][i],p[2][i]=WALL,391
    return p


def verify(planes,passage,priority):
    cabo.need(len(planes)==3 and all(len(p)==W*H for p in planes),"wrong foyer dimensions")
    def enter(pos,bit):
        x,y=pos
        return 0<=x<W and 0<=y<H and all(not p[x+y*W] or not passage[p[x+y*W]] & bit for p in planes)
    def visit(start):
        got={start}
        queue=deque([start])
        while queue:
            x,y=here=queue.popleft()
            for dx,dy,out,into in cabo.DIR:
                dest=x+dx,y+dy
                if dest not in got and enter(here,out) and enter(dest,into):
                    got.add(dest)
                    queue.append(dest)
        return got
    seed=LANDMARKS["entrance_approach"]
    seen=visit(seed)
    for key,pos in LANDMARKS.items():
        cabo.need(enter(pos,15) and pos in seen and seed in visit(pos),f"no foyer round trip: {key}")
    cabo.need(DOOR not in seen and all(not enter(DOOR,b) for b in (1,2,4,8)),"Academy entrance must stay sealed")
    for x,y in STAIRS:
        top=planes[2][x+y*W]
        cabo.need(top==391 and priority[top]>0 and (x,y) not in seen and
                  all(not enter((x,y),b) for b in (1,2,4,8)),"foyer staircase may not be traversed")
    for (x0,y0),art in OBJECTS:
        for dy,row in enumerate(art):
            for dx,tile in enumerate(row):
                i=x0+dx+(y0+dy)*W
                cabo.need(planes[1][i]==tile and planes[2][i]==0 and passage[tile]&15==15,
                          "furniture could be walked through")
    cabo.need(all(0<x<W-1 and 2<y<H-1 for x,y in seen),"foyer perimeter leak")
    return len(seen)


def prepare(read,registry,catalog):
    ownership(registry,catalog)
    old,passage,priority=anchor(read)
    gp=geometry()
    total=verify(gp,passage,priority)
    raw=cabo.pack({"width":W,"height":H},SLOT,gp)
    m=cabo.loads(raw).attrs
    cabo.need(not m["@events"] and not m["@encounter_list"] and not m["@autoplay_bgm"] and not m["@autoplay_bgs"],
              "foyer source must not contain an active actor or service")
    info=cabo.RubyObject("RPG::MapInfo",{"@name":b"Academy Entrance Hall","@parent_id":0,"@expanded":False,
                                       "@scroll_x":W*16,"@scroll_y":H*16,
                                       "@order":max(x.attrs["@order"] for x in old.values())+1})
    idx=cabo.serialize({**old,ID:info})
    cabo.need(cabo.loads(idx)=={**old,ID:info},"an existing map index row was changed")
    return {MAP:raw,INDEX:idx},{
        "marker":MARKER,"map_id":ID,"width":W,"height":H,"static_cells":total,"landmarks":len(LANDMARKS),
        "palette_id":SLOT,"palette_art_sha256":ART_SHA,"map_sha256":sha256(raw).hexdigest(),
        "preserved_index_entries":len(old),"sealed_door":1,"sealed_stair_tiles":len(STAIRS),
        "native_gameplay_tested":False,"campaign_advanced":False,"events":0,"transfers":0,
    }
