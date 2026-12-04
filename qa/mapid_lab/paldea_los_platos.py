"""Author Los Platos as a sealed A04 exterior, never as a bypass to Mesagoza."""
from collections import deque
import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile

import paldea_cabo_poco as cabo

ID=8001
KEY="paldea:sv:los_platos"
AREA="paldea:sv:province_01"
MARKER="MAPID_PALDEA_A04A_LOS_PLATOS_SEALED_KANTO_TERRAIN_OK"
POOL=96
STONE=1185
GROUND={"roads":(484,485,486,487),"plaza":(652,652,653,652,654,655)}
STAMPS={
    "center":(
        (1960,1961,1962,1962,1962,1963,1964),
        (1968,1969,1970,1970,1970,1971,1972),
        (1976,1977,1978,1978,1978,1979,1980),
        (1984,1369,1985,1430,1987,1370,1988),
    ),
    "food_cart":((1368,1369,1370),(1429,1430,1431)),
    "tree":((872,873,874),(880,881,882),(888,889,890)),
    "bench":((1446,1447),),
    "north_cap":((1668,),),"west_cap":((1668,),),"south_cap":((1668,),),
}
EDGES={
    "toward_poco_path_via_south_province":([15,28],[15,29]),
    "mesagoza_via_west_road":([1,15],[0,15]),
    "mesagoza_via_north_road":([21,1],[21,0]),
}


def own_slot(reg,catalog):
    taken=cabo.validate(reg)
    cabo.need(catalog["owner"]=="paldea","wrong catalog owner")
    for mid,key in ((ID,KEY),(8012,AREA)):
        r=reg["maps"].get(key,{})
        items=[row for row in catalog["maps"] if row["key"]==key or row["id"]==mid]
        cabo.need(taken.get(mid)==key and r["state"]=="reserved" and r["evidence"]==cabo.PLAN
             and len(items)==1 and items[0]["key"]==key and items[0]["id"]==mid
             and items[0]["state"]=="reference_only",f"slot needs owner review: {key}")


def terrain(doc):
    w,h=doc["width"],doc["height"]
    cabo.need((doc["format"],doc["key"],doc["map_id"],w,h)==
        ("blue-mapid-paldea-los-platos-v1",KEY,ID,38,30),"wrong Los Platos geometry")
    planes=[[0]*(w*h) for _ in range(3)]

    def i(x,y):
        cabo.need(type(x) is int and type(y) is int and 0<=x<w and 0<=y<h,"invalid Los Platos coordinate")
        return x+y*w

    for y in range(h):
        for x in range(w):
            loc=i(x,y)
            planes[0][loc]=385+(x+7*y+x*y)%5
            if x in (0,w-1) or y in (0,h-1):
                planes[1][loc]=STONE
    for kind,palette in GROUND.items():
        for x1,x2,y1,y2 in doc[kind]:
            cabo.need(x1<=x2 and y1<=y2,"reversed road/plaza")
            for y in range(y1,y2+1):
                for x in range(x1,x2+1):
                    planes[0][i(x,y)]=palette[(x+11*y+x*y)%len(palette)]
    for x1,x2,y1,y2 in doc["lagoons"]:
        cabo.need(x1<=x2 and y1<=y2,"reversed water shape")
        for y in range(y1,y2+1):
            for x in range(x1,x2+1):
                loc=i(x,y)
                cabo.need(not planes[1][loc],"pond overlaps border")
                planes[0][loc]=POOL
    for x1,x2,y in doc["ridges"]:
        cabo.need(x1<x2,"required ridge span is empty")
        for x in range(x1,x2+1):
            loc=i(x,y)
            cabo.need(not planes[1][loc] and planes[0][loc]!=POOL,"ridge overlaps another rock or lake")
            planes[1][loc]=1184 if x==x1 else 1178 if x==x2 else STONE
    seen=set()
    for stamp in doc["stamps"]:
        n=stamp["name"]
        a,b=stamp["at"]
        cap=n.endswith("_cap")
        for dy,row in enumerate(STAMPS[n]):
            for dx,tile in enumerate(row):
                loc=i(a+dx,b+dy)
                cabo.need(loc not in seen and planes[0][loc]!=POOL and (cap or not planes[1][loc]),
                          f"overlapping town feature: {n}")
                seen.add(loc)
                if n=="center" and dy==0:
                    planes[1][loc],planes[2][loc]=STONE,tile
                else:
                    planes[1][loc]=tile
    return planes


def walk(doc,planes,passage):
    w,h=doc["width"],doc["height"]
    def allows(p,m):
        x,y=p
        return 0<=x<w and 0<=y<h and all(not row[x+y*w] or not (passage[row[x+y*w]]&m) for row in planes)
    def seen_from(start):
        seen={start}
        todo=deque([start])
        while todo:
            a=todo.popleft()
            for dx,dy,out,into in cabo.DIR:
                b=(a[0]+dx,a[1]+dy)
                if b not in seen and allows(a,out) and allows(b,into):
                    seen.add(b)
                    todo.append(b)
        return seen
    marks={k:tuple(p) for k,p in doc["landmarks"].items()}
    south=marks["area_one_south"]
    seen=seen_from(south)
    cabo.need(all(allows(p,15) and p in seen and south in seen_from(p) for p in marks.values()),
             "a service or both-to-Area-One route lost its footpath")
    cabo.need(all(0<x<w-1 and 0<y<h-1 and planes[0][x+y*w]!=POOL for x,y in seen),
             "town route escaped to the sealed border or pond")
    cabo.need(len(doc["edges"])==3 and {e["role"] for e in doc["edges"]}==set(EDGES),"wrong closed edge count")
    for e in doc["edges"]:
        a,b=e["approach"],e["cap"]
        cabo.need((a,b)==EDGES[e["role"]] and e["target"]==AREA and
             tuple(a) in seen and not allows(tuple(b),15) and tuple(b) not in seen,
             "town edge was opened or turned into a direct Mesagoza bypass")
    return len(seen)


def prepare(read_file,mode,doc,reg,catalog):
    own_slot(reg,catalog)
    index,slot,passage,art=cabo.anchor_pallet(read_file,mode,expected_open_id=ID)
    p=terrain(doc)
    count=walk(doc,p,passage)
    m=cabo.pack(doc,slot,p)
    info=cabo.RubyObject("RPG::MapInfo",{"@name":b"Los Platos","@parent_id":0,"@expanded":False,
        "@scroll_x":doc["width"]*16,"@scroll_y":doc["height"]*16,
        "@order":max(v.attrs["@order"] for v in index.values())+1})
    result_index=cabo.serialize({**index,ID:info})
    cabo.need(cabo.loads(result_index)=={**index,ID:info},"prior index entries changed")
    return {"Data/Map8001.rxdata":m,"Data/MapInfos.rxdata":result_index},{
        "marker":MARKER,"map_id":ID,"palette":art,"walkable_cells_static":count,
        "map_sha256":hashlib.sha256(m).hexdigest(),"old_index_preserved":len(index),
        "actual_services":0,"events":0,"warps":0,"native_gameplay_tested":False,
    }


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--mode",choices=("source","installed"),required=True)
    p.add_argument("--kanto-root",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    root,out=a.kanto_root.resolve(strict=True),a.out.resolve()
    cabo.need(not os.path.lexists(a.out) and not out.is_relative_to(root) and not root.is_relative_to(out)
              and not os.path.lexists(root/"Data/Map8001.rxdata"),"separate free candidate output required")
    payload,proof=prepare(lambda rel:cabo.read(root,rel),a.mode,
        cabo.json_read(cabo.HERE/"paldea_los_platos_layout.json"),
        cabo.json_read(cabo.HERE/"extended_registry.json"),cabo.json_read(cabo.HERE/"paldea_lab_candidate.json"))
    with tempfile.TemporaryDirectory(prefix=".blue-los-platos-",dir=out.parent) as work:
        stage=Path(work)/"payload"
        (stage/"Data").mkdir(parents=True)
        for rel,blob in payload.items():
            (stage/rel).write_bytes(blob)
        with (stage/"receipt.json").open("x",encoding="utf8") as f:
            json.dump(proof,f,indent=2)
            f.write("\n")
        cabo.need(not os.path.lexists(out),"scratch stage disappeared")
        stage.rename(out)
    print(MARKER)


if __name__=="__main__":
    main()
