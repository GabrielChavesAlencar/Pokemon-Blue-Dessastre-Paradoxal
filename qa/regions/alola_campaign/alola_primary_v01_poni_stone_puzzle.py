"""Ruins of Hope puzzle and altar, preserving the shared tileset and approved paint."""
import json
from copy import deepcopy
from hashlib import sha256
from struct import pack_into
from alola_primary_v01_meadow_path import compile_map
from alola_primary_v01_opening import add_new,command,connected,dry,ev,layout,masks,need
from alola_primary_v01_route2_seam import portal
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

M,OWNER=6108,"alola:usum:ruins_of_hope_interior"
PARENT="alola:usum:ruins_of_hope"
EVIDENCE="alola:hope:qa-child-of-6077:approved-puzzle-and-altar-v01"
ART="8f7ac2c3e2ca76eac02a2cd02d46b3752b11878f50c4fd6f779a0a51521fe274"
ATLAS="6859a06d9ccf43ed8ccc8fe62c527b14981ae8b273d761079c2a2155dc7ffa7b"
SIZE=(39,28)
MOD="BlueAlolaV01PoniStonePuzzle"
RAIL_A=[(9,15),(9,14),(9,13),(9,12),(9,11)]
RAIL_B=[(10,12),(11,12),(11,11),(11,10)]
PORTS={
    "into_shrine":(6077,4,(28,11),(28,12),M,(9,25),8,"Exterior para santuário da Esperança"),
    "back_to_exterior":(M,1,(9,26),(9,25),6077,(28,12),2,"Santuário para exterior da Esperança"),
    "into_altar":(M,2,(9,3),(9,4),M,(29,13),8,"Puzzle para altar de Hapu"),
    "back_to_puzzle":(M,3,(29,14),(29,13),M,(9,4),2,"Altar de Hapu para puzzle"),
}

def source(raw,reg):
    b=raw.replace(b"\r\n",b"\n");r=reg["maps"]
    for key,mid in ((OWNER,M),(PARENT,6077)):
        need([k for k,v in r.items() if v["id"]==mid]==[key] and r[key]["owner"]=="alola" and r[key]["state"]=="reserved",
             "Hope puzzle child or exterior not reserved in registry")
    need(EVIDENCE in r[OWNER]["history"][-1] and sha256(b).hexdigest()==ART,"approved shrine source differs")
    j=json.loads(b); parts=j["sectors"]
    need(j["map_id"]==6077 and j["number"]==21 and not j["functional_transfers"] and
         [s["size"] for s in parts]==[[18,28],[19,16]] and all(s["atlas_sha256"]==ATLAS for s in parts),
         "Hope approved altar and lobby geometry mismatch")
    return parts

def isolated_floor(tiles):
    ix=[i for i,o in enumerate(tiles) if getattr(o,"attrs",{}).get("@tileset_name")==b"Ruins interior" and
        o.attrs.get("@name")!=b"Alola QA: Ruins of Hope"]
    need(len(ix)==1,"Ruins interior needs a unique stock palette")
    stock=tiles[ix[0]]
    need(all(masks(stock,"@passages",i)&15==15 for i in (384,401,403,417,472,473)),
         "check new stock collision defaults before cloning Hope")
    t=deepcopy(stock); t.attrs["@id"]=len(tiles); t.attrs["@name"]=b"Alola QA: Ruins of Hope"
    table=t.attrs["@passages"]; buf=bytearray(table.data)
    pack_into("<H",buf,20+2*384,masks(stock,"@passages",384)&~15)
    table.data=bytes(buf)
    need(masks(t,"@passages",384)&15==0 and masks(stock,"@passages",384)&15==15 and
         all(masks(t,"@passages",i)&15==15 for i in (401,403,417,472,473)),
         "floor alias changed shared collisions or opened walls")
    return [*tiles,t],t,ix[0]

def combine(parts,t):
    a,b=deepcopy(parts)
    # Two painted stones become movable actors. The second hole moves to the only
    # navigable column that preserves the reviewed internal walls.
    aw=18
    old={(8,15):472,(10,12):472,(10,11):473}
    for (x,y),i in old.items():
        need(a["layers"][2][y*aw+x]==i,"Hope blocker art moved")
        a["layers"][2][y*aw+x]=0
    need(a["layers"][0][10*aw+11]==384 and a["layers"][2][10*aw+11]==0,"Hope hole location must be clear")
    a["layers"][2][10*aw+11]=473
    w,h=SIZE
    layers=[[403]*(w*h),[0]*(w*h),[0]*(w*h)]
    for dx,s in [(0,a),(20,b)]:
        sw,sh=s["size"]
        for z in range(3):
            for y in range(sh):
                offset=w*y+dx
                layers[z][offset:offset+sw]=s["layers"][z][y*sw:(y+1)*sw]
    return compile_map({"size":[w,h],"layers":layers},t)

def mount(raw,reg,inside,outside,index,files,exterior):
    need(M not in index and f"map{M}.rxdata" not in {p.casefold() for p in files},"Hope shrine may not overwrite live map")
    outer=loads(exterior);go=layout(outer);old=dict(outer.attrs["@events"])
    need(go[:2]==(52,43) and set(old)=={1,2,3},"Hope shrine requires Lillie and Mudsdale in the approved exterior")
    inner=combine(source(raw,reg),inside)
    m={6077:outer,M:inner}; d={6077:dry(outer,outside),M:dry(inner,inside)}
    for key,(mid,i,xy,st,to,land,face,label) in PORTS.items():
        need({xy,st}<=d[mid] and land in d[to],"Hope portal intersects a wall or pit")
        add_new(m[mid],{i:portal(i,"Alola V01: "+label,xy,to,land,face,f"{MOD}.cross?(:{key})")})
    for i,k,xy in [(4,"a",RAIL_A[0]),(5,"b",RAIL_B[0])]:
        v=ev(i,"Alola V01: Pedra "+k.upper()+" de Machamp",xy,[command(355,f"{MOD}.hint(:{k})".encode()),command(0)],
             "Object boulder",repeats=i==4)
        add_new(inner,{i:v})
    f=d[M]-{(9,26),(9,3),(29,14)}
    need(set(RAIL_A)<=f and set(RAIL_B[:-1])<=f and RAIL_B[-1] not in f and
         not connected((9,25),f)&connected((29,13),f),"Hope puzzle, hole or physical sector boundaries invalid")
    steps={
      "first":path((9,25),(9,16),f-{RAIL_A[0],RAIL_B[0]}),
      "loop":path((10,12),(11,13),f-{RAIL_A[-1],RAIL_B[1]}),
      "altar":path((11,11),(9,4),f-{RAIL_A[-1]}),
      "altar_actors":path((29,13),(29,8),f),
    }
    a,b=serialize(outer,extra_classes=CLASSES),serialize(inner,extra_classes=CLASSES)
    need(loads(a)==outer and loads(b)==inner and go==layout(outer) and all(outer.attrs["@events"][i]==v for i,v in old.items()),
         "Hope interior changed the approved exterior or old events")
    return a,b,steps
