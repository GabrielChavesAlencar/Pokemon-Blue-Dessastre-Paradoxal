"""Author a sealed first Inlet Grotto terrain at reserved Paldea Map8029."""
from collections import deque
import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile

from paldea_cabo_poco import (DIR, HERE, PLAN, RubyObject, anchor_pallet, json_read, loads,
                              need, pack, read, serialize, validate)

ID = 8029
KEY = "paldea:sv:inlet_grotto"
POCO = "paldea:sv:poco_path"
MARKER = "MAPID_PALDEA_A03A_INLET_GROTTO_AUTHORED_STATIC_OK"
SOLID = 1185
POOL = 96
STONE = (776, 777, 778, 784, 785, 786)
SAND = (540, 541, 542, 543)
MOSS = (385, 386, 387, 388, 389)
ROCK = (1184, 1185, 1178)


def own_slot(registry, candidate):
    taken=validate(registry)
    need(candidate["owner"]=="paldea","wrong Inlet Grotto candidate owner")
    for map_id,key in ((ID,KEY),(8028,POCO)):
        row=registry["maps"].get(key,{})
        matching=[i for i in candidate["maps"] if i["id"]==map_id or i["key"]==key]
        need(taken.get(map_id)==key and row["state"]=="reserved" and row["evidence"]==PLAN
             and len(matching)==1 and matching[0]["id"]==map_id and matching[0]["key"]==key
             and matching[0]["state"]=="reference_only", f"owner review required for {key}")


def terrain(doc):
    w,h=doc["width"],doc["height"]
    need((doc["format"],doc["map_id"],doc["key"],w,h)==
         ("blue-mapid-paldea-inlet-grotto-v1",ID,KEY,36,29),"wrong gruta geometry")
    ground, detail, top=[SOLID]*(w*h), [0]*(w*h), [0]*(w*h)

    def pos(x,y):
        need(type(x) is int and type(y) is int and 0 < x < w-1 and 0 < y < h-1,
             f"unsafe border coordinate: {x},{y}")
        return x+y*w

    def rect(span,write):
        x1,x2,y1,y2=span
        need(x1<=x2 and y1<=y2,"inverted terrain rectangle")
        for y in range(y1,y2+1):
            for x in range(x1,x2+1):
                write(x,y,pos(x,y))

    def fill(span, palette, must_be_stone):
        def draw(x,y,i):
            if must_be_stone:
                need(ground[i] in STONE,"surface patch outside carved passage")
            ground[i]=palette[(x*11+y*17+x*y)%len(palette)]
        rect(span,draw)

    for bounds in doc["stone_rooms"]:
        fill(bounds,STONE,False)
    for bounds,palette in ((doc["beach"],SAND),(doc["pool"],(POOL,))):
        fill(bounds,palette,True)
    for bounds in doc["moss"]:
        fill(bounds,MOSS,True)

    def obstruct(x,y,i):
        need(ground[i] in STONE and not detail[i],"obstruction outside its stone passage")
        detail[i]=ROCK[(x+y)%len(ROCK)]

    for x,y in doc["columns"]:
        obstruct(x,y,pos(x,y))
    for wall in doc["story_walls"]:
        rect(wall["span"],obstruct)
    return [ground,detail,top]


def verify_static(doc,planes,passage):
    w,h=doc["width"],doc["height"]
    need(len(planes)==3 and all(len(state)==w*h for state in planes),"wrong terrain layers")
    need({"lower","middle","upper"}==set(doc["seeds"])==set(doc["zones"]),"wrong chamber inventory")

    def allows(p,mask):
        x,y=p
        return (0<=x<w and 0<=y<h and
                all(not row[x+y*w] or not (passage[row[x+y*w]] & mask) for row in planes))

    def visit(origin):
        need(allows(origin,15),f"blocked point in sealed chamber: {origin}")
        seen={origin}
        todo=deque([origin])
        while todo:
            a=todo.popleft()
            for dx,dy,out,into in DIR:
                b=(a[0]+dx,a[1]+dy)
                if b not in seen and allows(a,out) and allows(b,into):
                    seen.add(b)
                    todo.append(b)
        return seen

    landmark={k:tuple(v) for k,v in doc["landmarks"].items()}
    seen={}
    for name, point in doc["seeds"].items():
        start=tuple(point)
        cells=seen[name]=visit(start)
        for mark in doc["zones"][name]:
            dest=landmark[mark]
            need(dest in cells and start in visit(dest),f"unreachable chamber feature: {mark}")
        need(all(0<x<w-1 and 0<y<h-1 and planes[0][x+y*w]!=POOL for x,y in cells),
             "a chamber leaks to the map border or entrance pool")
    names=tuple(seen)
    need(all(not seen[name].intersection(seen[other])
             for i,name in enumerate(names) for other in names[(i+1):]),"sealed story chambers leak")
    all_cells=set().union(*seen.values())

    def cap(approach,point):
        a,b=tuple(approach),tuple(point)
        need(a in all_cells and abs(a[0]-b[0])+abs(a[1]-b[1])==1 and
             not allows(b,15) and b not in all_cells,f"unsealed boundary at {b}")

    need(len(doc["story_walls"])==2 and len(doc["sealed_exits"])==2 and
         {p["role"] for p in doc["sealed_exits"]}=={"beach_mouth","upper_return"},"missing seal")
    for wall in doc["story_walls"]:
        for approach in wall["approaches"]:
            cap(approach,wall["cap"])
    for edge in doc["sealed_exits"]:
        cap(edge["approach"],edge["cap"])
        need(edge["target_key"]==POCO,"unreviewed off-map destination")
    return {name:len(cells) for name,cells in seen.items()}


def prepare(read_file,mode,doc,registry,candidate):
    own_slot(registry,candidate)
    old,palette,passage,art=anchor_pallet(read_file,mode,expected_open_id=ID)
    planes=terrain(doc)
    counts=verify_static(doc,planes,passage)
    binary=pack(doc,palette,planes)
    entry=RubyObject("RPG::MapInfo", {"@name":b"Inlet Grotto","@parent_id":0,"@expanded":False,
        "@scroll_x":doc["width"]*16,"@scroll_y":doc["height"]*16,
        "@order":max(info.attrs["@order"] for info in old.values())+1})
    index=serialize({**old,ID:entry})
    need(loads(index)=={**old,ID:entry},"gruta rewrote preceding map index")
    return {"Data/Map8029.rxdata":binary,"Data/MapInfos.rxdata":index},{
        "marker":MARKER,"map_id":ID,"palette_id":palette,"palette_graphic":art,
        "terrain_cells_per_fixture":counts,"map_sha256":hashlib.sha256(binary).hexdigest(),
        "events":0,"warps":0,"native_gameplay_tested":False,"campaign_playable":False,
    }


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--kanto-root",type=Path,required=True)
    p.add_argument("--mode",choices=("source","installed"),required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    root,out=a.kanto_root.resolve(strict=True),a.out.resolve()
    need(not os.path.lexists(root/"Data/Map8029.rxdata"),"physical Map8029 is occupied")
    need(not os.path.lexists(a.out) and not out.is_relative_to(root) and not root.is_relative_to(out),
         "new, separate stage required")
    files, proof = prepare(lambda rel:read(root,rel),a.mode,json_read(HERE/"paldea_inlet_grotto_layout.json"),
        json_read(HERE/"extended_registry.json"),json_read(HERE/"paldea_lab_candidate.json"))
    with tempfile.TemporaryDirectory(prefix=".blue-inlet-grotto-",dir=out.parent) as work:
        stage=Path(work)/"payload"
        (stage/"Data").mkdir(parents=True)
        for rel,raw in files.items():
            (stage/rel).write_bytes(raw)
        with (stage/"receipt.json").open("x",encoding="utf8") as f:
            json.dump(proof,f,indent=2)
            f.write("\n")
        need(not os.path.lexists(out),"staging destination became occupied")
        stage.rename(out)
    print(MARKER)


if __name__=="__main__":
    main()
