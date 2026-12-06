"""One sealed Southern Province Area One terrain, no Los Platos bypass."""
from collections import deque
import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile

import paldea_cabo_poco as cabo
import paldea_los_platos as town

ID=8012
KEY="paldea:sv:province_01"
MARKER="MAPID_PALDEA_A04B_SEALED_AREA_ONE_KANTO_TERRAIN_OK"
WATER=96
STONE=1185
FIXED_TARGETS={KEY:8012,"paldea:sv:poco_path":8028,"paldea:sv:los_platos":8001,"paldea:sv:mesagoza":8002}
EDGES={
 "poco_path":([28,50],[28,51],"paldea:sv:poco_path"),
 "los_platos_south":([28,30],[28,29],"paldea:sv:los_platos"),
 "los_platos_west":([16,27],[16,28],"paldea:sv:los_platos"),
 "los_platos_north":([36,27],[36,28],"paldea:sv:los_platos"),
 "mesagoza_south_gate":([28,1],[28,0],"paldea:sv:mesagoza"),
 "grasswither_optional":([50,47],[51,47],None),
}
STAMPS={"center":town.STAMPS["center"],"tree":town.STAMPS["tree"],
        "cap":((1668,),),"shrine":((1185,),)}
WOOD=((717,718,719),(725,726,727),(725,726,727))


def ownership(reg,catalog):
    taken=cabo.validate(reg)
    cabo.need(catalog["owner"]=="paldea","unexpected Area One catalog owner")
    for key,mid in FIXED_TARGETS.items():
        r=reg["maps"].get(key,{})
        more=[x for x in catalog["maps"] if x["key"]==key or x["id"]==mid]
        cabo.need(taken.get(mid)==key and r["state"]=="reserved" and r["evidence"]==cabo.PLAN
             and len(more)==1 and more[0]["id"]==mid and more[0]["key"]==key
             and more[0]["state"]=="reference_only",f"unreviewed Area One identity {key}")


def terrain(doc):
    w,h=doc["width"],doc["height"]
    cabo.need((doc["format"],doc["key"],doc["map_id"],w,h)==
         ("blue-mapid-paldea-area-one-v1",KEY,ID,58,52),"wrong South Area One geometry")
    planes=[[0]*(w*h) for _ in range(3)]
    def idx(x,y):
        cabo.need(type(x) is int and type(y) is int and 0<=x<w and 0<=y<h,"coordinate outside Valley")
        return x+y*w
    def rect(values,callback):
        a,b,c,d=values
        cabo.need(a<=b and c<=d,"invalid landscape span")
        for y in range(c,d+1):
            for x in range(a,b+1):
                callback(x,y,idx(x,y))

    divider=doc["town_divider_rows"]
    cabo.need(divider==[28,29],"lower and upper Area One must not bypass Los Platos")
    for y in range(h):
        for x in range(w):
            i=idx(x,y)
            planes[0][i]=385+(x+7*y+x*y)%5
            if x in (0,w-1) or y in (0,h-1) or y in divider:
                planes[1][i]=STONE
    def dirt(x,y,i):
        planes[0][i]=484+(x+11*y+x*y)%4
    for region in doc["roads"]:
        rect(region,dirt)
    def wet(_x,_y,i):
        cabo.need(not planes[1][i],"water overlaps a protected edge")
        planes[0][i]=WATER
    cabo.need(doc["river"]==[1,56,40,42] and doc["bridge"]==[27,29,40,42],
              "unreviewed bridge or river footprint")
    for region in [doc["river"],*doc["ponds"]]:
        rect(region,wet)
    x0,_,y0,_=doc["bridge"]
    for dy,row in enumerate(WOOD):
        for dx,tile in enumerate(row):
            i=idx(x0+dx,y0+dy)
            cabo.need(planes[0][i]==WATER,"bridge does not cross river")
            planes[0][i]=tile
    for x1,x2,y in doc["ridges"]:
        cabo.need(x1<x2,"invalid cliff span")
        for x in range(x1,x2+1):
            i=idx(x,y)
            cabo.need(not planes[1][i] and planes[0][i]!=WATER,"cliff overlays another wall or a river")
            planes[1][i]=1184 if x==x1 else 1178 if x==x2 else STONE
    used=set()
    for stamp in doc["stamps"]:
        n=stamp["pattern"]
        a,b=stamp["at"]
        for dy,row in enumerate(STAMPS[n]):
            for dx,tile in enumerate(row):
                i=idx(a+dx,b+dy)
                cabo.need(i not in used and planes[0][i]!=WATER and
                    (not planes[1][i] or n in ("cap","shrine")),"overlapping Area One stamp")
                used.add(i)
                if n=="center" and dy==0:
                    planes[1][i],planes[2][i]=STONE,tile
                else:
                    planes[1][i]=tile
    return planes


def verify(doc,planes,passage):
    w,h=doc["width"],doc["height"]
    a,b,c,d=doc["bridge"]
    deck={(x,y) for y in range(c,d+1) for x in range(a,b+1)}
    def permit(p,mask):
        x,y=p
        return 0<=x<w and 0<=y<h and all(not plane[x+y*w] or not
             (passage[plane[x+y*w]]&mask) for plane in planes)
    def reach(start,blocked=frozenset()):
        cabo.need(permit(start,15),"unreachable Area One seed")
        seen={start}
        fifo=deque([start])
        while fifo:
            a=fifo.popleft()
            for dx,dy,out,into in cabo.DIR:
                b=(a[0]+dx,a[1]+dy)
                if b not in seen and b not in blocked and permit(a,out) and permit(b,into):
                    seen.add(b)
                    fifo.append(b)
        return seen
    marks={k:tuple(v) for k,v in doc["landmarks"].items()}
    cabo.need(set(doc["seeds"])==set(doc["zones"])=={"lower","upper"},"wrong valley component names")
    seeds={k:tuple(v) for k,v in doc["seeds"].items()}
    parts={name:reach(start) for name,start in seeds.items()}
    low,high=parts["lower"],parts["upper"]
    cabo.need(not (low & high),"a footpath bypasses Los Platos between lower and upper approach")
    cabo.need(all(marks[label] in parts[name] and seeds[name] in reach(marks[label])
                  for name,zones in doc["zones"].items() for label in zones),"a native landmark role lost access")
    cabo.need(deck.issubset(low) and marks["north_bank"] not in reach(seeds["lower"],deck),
              "river crossing bypasses the nominated bridge")
    visited=low|high
    cabo.need(all(0<x<w-1 and 0<y<h-1 and planes[0][x+y*w]!=WATER for x,y in visited),
              "a route escaped to the sealed border or pond")
    cabo.need(len(doc["edges"])==len(EDGES) and {r["role"] for r in doc["edges"]}==set(EDGES),"wrong cap set")
    for e in doc["edges"]:
        a,b=e["approach"],e["blocked"]
        cabo.need((a,b,e["target"])==EDGES[e["role"]] and tuple(a) in visited and
           not permit(tuple(b),15) and tuple(b) not in visited,"unreviewed or open Area One exit")
    return {"lower_cells":len(low),"upper_cells":len(high),"bridge_tiles":len(deck)}


def prepare(read_file,mode,doc,reg,catalog):
    ownership(reg,catalog)
    index,slot,passage,art=cabo.anchor_pallet(read_file,mode,expected_open_id=ID)
    p=terrain(doc)
    counts=verify(doc,p,passage)
    raw=cabo.pack(doc,slot,p)
    info=cabo.RubyObject("RPG::MapInfo",{"@name":b"South Province (Area One)","@parent_id":0,"@expanded":False,
        "@scroll_x":doc["width"]*16,"@scroll_y":doc["height"]*16,
        "@order":max(v.attrs["@order"] for v in index.values())+1})
    raw_index=cabo.serialize({**index,ID:info})
    cabo.need(cabo.loads(raw_index)=={**index,ID:info} and not cabo.loads(raw).attrs["@events"],
              "unexpected index or event mutation")
    return {"Data/Map8012.rxdata":raw,"Data/MapInfos.rxdata":raw_index},{
        "marker":MARKER,"map_id":ID,"palette":art,"static_components":counts,
        "map_sha256":hashlib.sha256(raw).hexdigest(),"old_index_preserved":len(index),
        "warps":0,"live_services":0,"events":0,"los_platos_bypass":False,"native_gameplay_tested":False,
    }


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--kanto-root",required=True,type=Path)
    p.add_argument("--mode",required=True,choices=("source","installed"))
    p.add_argument("--out",required=True,type=Path)
    a=p.parse_args()
    root,out=a.kanto_root.resolve(strict=True),a.out.resolve()
    cabo.need(not os.path.lexists(a.out) and not out.is_relative_to(root) and not root.is_relative_to(out)
         and not os.path.lexists(root/"Data/Map8012.rxdata"),"separate scratch and free 8012 required")
    data,proof=prepare(lambda n:cabo.read(root,n),a.mode,cabo.json_read(cabo.HERE/"paldea_area_one_layout.json"),
        cabo.json_read(cabo.HERE/"extended_registry.json"),cabo.json_read(cabo.HERE/"paldea_lab_candidate.json"))
    with tempfile.TemporaryDirectory(prefix=".blue-paldea-area-one-",dir=out.parent) as work:
        tmp=Path(work)/"payload"
        (tmp/"Data").mkdir(parents=True)
        for name,raw in data.items():
            (tmp/name).write_bytes(raw)
        with (tmp/"receipt.json").open("x",encoding="utf8") as f:
            json.dump(proof,f,indent=2)
            f.write("\n")
        cabo.need(not os.path.lexists(out),"Area One output now occupied")
        tmp.rename(out)
    print(MARKER)


if __name__=="__main__":
    main()
