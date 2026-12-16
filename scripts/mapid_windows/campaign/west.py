"""Compile the Cortondo - West One - Cascarrafa route for the signed Windows candidate."""
from collections import deque
from copy import deepcopy
import io
import json
import os
from pathlib import Path
import re
import struct
import sys
import zipfile

from PIL import Image, ImageDraw
from server.ruby_marshal import RubyData, RubyObject
from scripts.mapid_windows.celadon_windows import check, sha, loads, serialize, replace_comp
from scripts.mapid_windows.poco_kanto_west_stage import EVENT_CLASSES
from scripts.mapid_windows.audit_regional_candidate import walk, table

HERE = Path(__file__).resolve().parent
DATA = "Data/"
I,T,P,C,R,U,S = ("Data/MapInfos.rxdata", "Data/Tilesets.rxdata",
                 "Plugins/ZZZZ Blue Story and Presentation/RegionStart.rb",
                 "Data/PluginScripts.rxdata","Data/MapIDRegional.rb",
                 "Data/blue-windows-unova-native-receipt.json","Data/Scripts.rxdata")
BEFORE = {
    I:"29dd81baaf29fba8030f0f0c50d587c02cdeab50d5c49a965515d2582ed2e45a",
    T:"330c0e945a087032f7e21d6c85a437bd9faa6b6d30beed7a482150e6d2347398",
    P:"ab3f99c27d2d4f2b0ec78925915133d042a0db2c1e75d80bd4035d36a472d5e5",
    C:"7ba7250d27d42abd8b23fe550b80f21ff0717e48aa469a5030408604baa95a78",
    R:"d73a7f5d96115d4fee5edd89d31c39939c9559731484fb43c0e461741108ba3f",
    U:"b172e6b9c6eecb3d9b28cebf049e11a95c63fa5fe0fabc52a23451825f2dd55e",
    S:"d6dc924ccf9172a6783d0f920b11775fac64c6e4487a336eaf19da83c4f8b84c",
    "Data/Map8003.rxdata":"707cc67c140cdd815de2c69573a741f5720bc79b9e63ac9f23ecfaf14efe4b17",
    "Data/Map8006.rxdata":"8d35ffd95168966c4f0cd615cd2398fdfa6c78d11a976641456c666d6daf6883"
}
ROAD = {(198,171,114),(145,125,88),(181,155,104)}
TOWN = {(196,175,135),(141,124,93),(226,214,178),(208,188,139),(218,204,180)}
STONE = {(199,214,209),(225,232,230),(178,204,208),(110,156,171)}
GATES = [
    (8003,11,(0,23),"Cortondo road to West Province One",8018,(100,62),4),
    (8018,1,(101,62),"West Province One road to Cortondo",8003,(1,23),6),
    (8018,2,(46,5),"West Province One trail to Cascarrafa",8006,(62,67),4),
    (8006,7,(63,67),"Cascarrafa southeast road to West Province One",8018,(46,6),2),
]


def shortest(cells,start,end):
    parents={start:None}
    queue=deque([start])
    check(start in cells, "Occupied start")
    while queue:
        x,y = queue.popleft()
        if (x,y)==end:
            path=[]
            while end is not None:
                path.append(end)
                end=parents[end]
            return path[::-1]
        for p in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
            if p in cells and p not in parents:
                parents[p]=(x,y)
                queue.append(p)
    return []


def samples(image,point):
    x,y=point
    return [image.getpixel((32*x+i,32*y+j)) for i in range(2,31,4) for j in range(2,31,4)]


def survey(image,x,y):
    return [image.getpixel((32*x+i,32*y+j)) for i in range(6,27,4) for j in range(6,27,4)]


def center(image,x,y):
    return image.getpixel((32*x+16,32*y+16))


def dry(image,x,y):
    for r,g,b in image.crop((32*x,32*y,32*x+32,32*y+32)).getdata():
        if (g-r>=45 and b-r>=25) or (r,g,b)==(204,216,158):
            return False
    return True


def floors(m):
    a=m.attrs
    w,h=a["@width"],a["@height"]
    return {(i%w,i//w) for i,v in enumerate(table(a["@data"])[:w*h]) if v==385}


def occupied(m):
    return {(e.attrs["@x"],e.attrs["@y"]) for e in m.attrs["@events"].values()}


def paint(m,extra):
    a=m.attrs
    w,h=a["@width"],a["@height"]
    cells=list(table(a["@data"]))
    for x,y in extra:
        i=y*w+x
        check(0<=x<w and 0<=y<h and cells[i::w*h]==[384,0,0], "Terrain collision")
        cells[i]=385
    a["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(cells))+struct.pack(f"<{len(cells)}H",*cells))


def deck():
    # Original timber deck and two rope rails. No external stock graphic.
    im=Image.new("RGBA",(32,64))
    draw=ImageDraw.Draw(im)
    draw.rectangle((1,0,30,63),"#493f3c")
    for i in range(8):
        y=8*i
        draw.rectangle((2,y,29,y+6),("#bb814c","#bc8654","#bb8250")[i%3])
        draw.line((3,y,28,y),fill="#efc57c")
        draw.line((6,y+5,25,y+5),fill="#966441")
        draw.line((7+i%3,y+2,15+i%5,y+2),fill="#d99b5b")
        for x in (6,25):
            draw.point((x,y+3),fill="#503c31")
    for x in (2,29):
        draw.line((x,0,x,63),fill="#523f30",width=3)
        draw.line((x,0,x,63),fill="#edc064")
        for y in (2,21,42,61):
            draw.rectangle((x-2,y-2,x+2,y+2),fill="#5c4432")
            draw.rectangle((x-1,y-2,x+1,y),fill="#d9a064")
    return im


def raster(west,cave,files):
    canvas=Image.new("RGBA",(143*32,81*32))
    canvas.paste(west,(0,0))
    canvas.paste(cave,(115*32,0))
    pages=[]
    def emit(image,box):
        key=f"Graphics/Pictures/PaldeaApproved8018/{len(pages):03}.png"
        buf=io.BytesIO()
        image.save(buf,format="PNG")
        files[key]=buf.getvalue()
        pages.append(box)
    for y in range(0,canvas.height,512):
        for x in range(0,canvas.width,512):
            box=(x,y,min(x+512,canvas.width),min(y+512,canvas.height))
            tile=canvas.crop(box)
            if tile.getchannel("A").getbbox():
                emit(tile,box)
    check(len(pages)==46, f"Unexpected sector count {len(pages)}")
    emit(deck(),(2112,1264,2144,1328,-19))
    return pages


def one(text,old,new):
    check(text.count(old)==1,"Unexpected source marker "+str(old)[:75])
    return text.replace(old,new)


def gate(m,template,eid,xy,title,guard,dest,land,direction):
    events=m.attrs["@events"]
    check(eid==max(events,default=0)+1 and xy not in occupied(m)|floors(m), "Gate conflict")
    event=deepcopy(template)
    event.attrs.update({"@x":xy[0],"@y":xy[1],"@id":eid,"@name":f"Paldea: {title} [QA]".encode()})
    page,=event.attrs["@pages"]
    p=page.attrs
    check(not p["@through"] and p["@trigger"]==0 and not p["@graphic"].attrs["@character_name"],"Bad page")
    p["@list"]=[RubyObject("RPG::EventCommand",{"@code":code,"@indent":indent,"@parameters":params})
                for code,indent,params in [(111,0,[12,guard.encode()]),(201,1,[0,dest,*land,direction,0]),
                                           (412,0,[]),(0,0,[])]]
    events[eid]=event


def verify_paths(maps,roles):
    ground={mid:m.attrs for mid,m in maps.items()}
    lengths=[]
    for mid,a,b in [(8003,(67,26),(1,23)),(8018,(100,62),(46,6)),(8006,(62,67),(33,42)),
                    (8006,(33,42),(1,39)),(8034,(80,31),(1,22)),(8007,(52,16),(33,40))]:
        steps=walk({mid:ground[mid]},roles,(mid,*a),(mid,*b),False)
        check(steps and walk({mid:ground[mid]},roles,(mid,*b),(mid,*a),False)==steps,
              f"Blocked road {mid} {a} -> {b}")
        lengths.append(steps)
    check(lengths[1:3]==[116,54],"West route shifted")
    return lengths


def build(work):
    base=work/"dot-west-one-windows-20261216"
    root=work/"dot-windows-campaign-witness-20261215/candidate"
    def read(key):
        raw=(root/key).read_bytes()
        if key in BEFORE:
            check(sha(raw)==BEFORE[key],"Changed predecessor "+key)
        return raw
    def pin(file,digest):
        raw=file.read_bytes()
        check(sha(raw)==digest,"Bad input "+str(file))
        return raw
    def art(file,digest):
        return Image.open(io.BytesIO(pin(base/file,digest))).convert("RGBA")
    registry=json.loads(pin(base/"registry.json","64e5f1340cf296e22557a878dda0a528305169d40448af22f2e578870735a75d"))["maps"]
    owner,=[k for k,v in registry.items() if v["id"]==8018]
    check(owner=="paldea:sv:province_07" and registry[owner]["owner"]=="paldea" and
          registry[owner]["state"]=="reserved","Registry conflict")
    archive=zipfile.ZipFile(io.BytesIO(pin(work/"paldea/16919072549.zip","18b9b8d68551952d6f0c53f601d7ea1e17cc95d4d6671c93d73b089b97db0d95")))
    proof=json.loads(archive.read("paldea-cortondo-west/paldea-cortondo-west-one-receipt.json"))["edges"]
    outer=json.loads(archive.read("paldea-west-one-cascarrafa/paldea-west-one-cascarrafa-receipt.json"))["reciprocal"]
    west=art("west.png",proof["8018"]["approved_art_sha256"])
    cave=art("cave.png","e330bb7dc187a4285b58a8df0d381e3543668b31b886ee478f6f4b8f8a2727ed")
    town=art("cortondo.png",proof["8003"]["approved_art_sha256"]).convert("RGB")
    approved=zipfile.ZipFile(work/"dot-kofu-source-proof-20261215/mapid-paldea-artes-verificadas-kofu-blueberry.zip")
    raw=approved.read("cascarrafa.png")
    check(sha(raw)==outer["8006"]["art_sha256"],"City drawing mismatch")
    city=Image.open(io.BytesIO(raw)).convert("RGB")
    idx=loads(read(I))
    slots=loads(read(T))
    check(len(idx)==1028 and len(slots)==266 and 8018 not in idx and 8018 not in loads(read("Data/map_metadata.dat")),
          "Map ID is already in use")
    files={}
    pages=raster(west,cave,files)
    im=west.convert("RGB")
    den=cave.convert("RGB")
    maps={i:loads(read(f"Data/Map{i}.rxdata")) for i in (8003,8006,8034,8007)}
    role=deepcopy(slots[265])
    label=b"PaldeaApprovedGeometry8018"
    check(not any(x and x.attrs["@tileset_name"]==label for x in slots),"Occupied tileset")
    role.attrs.update({"@id":266,"@name":label,"@tileset_name":label})
    slots.append(role)
    files["Graphics/Tilesets/PaldeaApprovedGeometry8018.png"]=read("Graphics/Tilesets/PaldeaApprovedGeometry8034.png")
    m=deepcopy(maps[8034])
    m.attrs.update({"@events":{},"@tileset_id":266,"@width":143,"@height":81,
                    "@data":RubyData("Table",struct.pack("<5I",3,143,81,3,143*81*3)+
                                     struct.pack("<H",384)*(143*81)+bytes(143*81*4))})
    check(not m.attrs["@autoplay_bgm"] and not m.attrs["@encounter_list"],"Wrong template")
    maps[8018]=m
    idx[8018]=deepcopy(idx[8006])
    idx[8018].attrs.update({"@name":"Província Oeste 1 [QA]".encode(),"@order":1+max(x.attrs["@order"] for x in idx.values())})
    initial={(x,y) for x in range(44,55) for y in range(55,74)
             if sum(v in ROAD for v in survey(im,x,y))>=25}
    initial={p for p in initial if shortest(initial,(47,57),p)}
    herbs={(115+x,y) for x in range(10,18) for y in range(14,19)
           if sum(59<=r<=109 and 0<=r-g<=7 and 5<=g-b<=14 for r,g,b in survey(den,x,y))>=27}
    check(len(initial)==24 and len(herbs)==40 and (51,73) in initial,"Unexpected provincial terrain")
    paint(m,initial|herbs)
    for mid,image,palette,limit in [(8003,town,TOWN,42),(8018,im,ROAD,25)]:
        edge=proof[str(mid)]
        road=[tuple(pt) for pt in edge["witness"]]
        check(len(road)==edge["path_steps"]+1 and len(set(road)-floors(maps[mid]))==edge["dry_tiles_added"],
              "Road count mismatch")
        check(not occupied(maps[mid]).intersection(road) and all(abs(x-a)+abs(y-b)==1 for (x,y),(a,b) in zip(road,road[1:])),
              "Road collision")
        for x,y in road:
            check(center(image,x,y) in palette and dry(image,x,y) and
                  sum(p in palette for p in samples(image,(x,y)))>=limit,"Unverified path")
        paint(maps[mid],set(road)-floors(maps[mid]))
    def north(x,y):
        rgb=center(im,x,y)
        r,g,b=rgb
        green={(38,85),(16,76),(21,79)}
        colors=samples(im,(x,y))
        road=sum(v in ROAD for v in colors)
        grass=sum((g-r,g-b) in green for r,g,b in colors)
        return (rgb in ROAD or (g-r,g-b) in green) and (road>=25 or road+grass==64) and dry(im,x,y)
    path=shortest({(x,y) for x in range(45,67) for y in range(6,40) if north(x,y)},(66,39),(46,6))
    check(len(path)==60 and not dry(im,66,40) and (66,41) in floors(m),"Bridge banks")
    paint(m,set(path)|{(66,40)})
    check(not shortest(floors(m)-{(66,40)},(100,62),(46,6)),"Unverified water crossing")
    options={(x,y) for x in range(27,63) for y in range(41,68) if center(city,x,y) in STONE and
             sum(p in STONE for p in samples(city,(x,y)))>=60}
    path=shortest(options-occupied(maps[8006]),(33,42),(62,67))
    extra=set(path)-floors(maps[8006])
    check(len(path)==55 and len(extra)==54,"City ramp")
    paint(maps[8006],extra)
    for mid,eid,xy,title,dest,land,face in GATES:
        group="PaldeaWestOneFromCortondo" if 8003 in (mid,dest) else "PaldeaWestOneCascarrafa"
        gate(maps[mid],maps[8006].attrs["@events"][2],eid,xy,title,
             group+".guard?(@event_id,get_character(0))",dest,land,face)
    distances=verify_paths(maps,slots)
    for mid in (8003,8006,8018):
        key=f"Data/Map{mid}.rxdata"
        files[key]=serialize(maps[mid],EVENT_CLASSES)
        check(loads(files[key])==maps[mid],"Map round trip")
        if mid!=8018:
            prior=loads(read(key)).attrs["@events"]
            check(all(maps[mid].attrs["@events"][k]==v for k,v in prior.items()),"Event replacement")
    files[I]=serialize(idx)
    files[T]=serialize(slots)
    check(loads(files[T])[:266]==loads(read(T)) and loads(files[I])==idx,"Index round trip")
    def extend(text):
        pattern=r"(module BlueWindowsPaldeaPrologue\n  IDS = )(\[[0-9, ]+\])(\.freeze)"
        row,=re.findall(pattern,text)
        old=json.loads(row[1])
        check(old==sorted(i for i in idx if 8000<=i<9000 and i!=8018),"Paldea provider mismatch")
        text=one(text,"".join(row),row[0]+json.dumps(sorted(old+[8018]))+row[2])
        text=one(text,"BLUE_PALDEA_RASTER_PLAN={","BLUE_PALDEA_RASTER_PLAN={\n8018=>"+json.dumps([143,81,pages])+",")
        text=one(text,"|(x,y,r,b),i|","|(x,y,r,b,layer),i|")
        return one(text,"sprite.z=-20","sprite.z=layer || -20")
    files[P]=extend(read(P).decode()).encode()
    files[C]=replace_comp(read(C),b"RegionStart.rb",extend)
    files[R]=(one(one(read(R).decode(),BEFORE[I],sha(files[I])),"(expansion ? 1028 : 1015)",
                 "(expansion ? 1029 : 1015)")+'load "Data/MapIDWestOne.rb"\n').encode()
    files["Data/MapIDWestOne.rb"]=(HERE/"runtime/MapIDWestOne.rb").read_bytes().replace(b"\r\n",b"\n")
    receipt=json.loads(read(U))
    check(all(sha(read(k))==digest for k,digest in receipt.items()),"Invalid incoming seal")
    check(set(receipt)&set(files)=={T},"Unexpected shared dependency")
    receipt[T]=sha(files[T])
    files[U]=json.dumps(receipt,sort_keys=True,separators=(",",":")).encode()
    files[S]=replace_comp(read(S),b"Main",lambda t:one(t,BEFORE[U].encode().hex(),sha(files[U]).encode().hex()))
    check({key for key in files if (root/key).exists()}==set(BEFORE),"Conflicting asset")
    return files,dict(files={key:dict(before=BEFORE.get(key),after=sha(raw)) for key,raw in sorted(files.items())},
                      paths=distances,tileset=266,bridge=[66,40],cave_open=False,gameplay=False)
