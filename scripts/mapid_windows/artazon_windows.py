"""Rebase the reviewed Artazon road, Sunflora and Brassius scripts on the Windows court."""
import ast
from collections import deque
from copy import deepcopy
import hashlib
from io import BytesIO
import json
from pathlib import Path
import re
import struct
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from PIL import Image,ImageDraw
from server.ruby_marshal import RubyData,RubyObject
from scripts.mapid_windows.celadon_windows import check as require, verified, loads, serialize, replace_comp
from scripts.mapid_windows.kitakami_windows import ARTIFACT
from scripts.mapid_windows.poco_kanto_west_stage import EVENT_CLASSES

ARTAZON = 8004
CANYON = 8014
SCRIPT = "PaldeaArtazonBrassius"
TYPE = "PALDEA_QA_BRASSIUS"
PINS = {
    "stage_approved_artazon_road.py":"30731e18945f1eebe22336edbffe03e04bdb745ca2fa66bcf89f80f9de8eb86d",
    "paldea_artazon_brassius.rb":"a47d1d6bfa0a392377b7ee8302bf3a9958abc9cdafe305b6d8e619391de2d2d7",
    "paldea_artazon_sunflora.rb":"3b8380539289a23bc2a2555e1249e5120f6a82daf64c53bd4d68fe7fc7f3481c"
}
DIRECTIONS=((1,0),(-1,0),(0,1),(0,-1))
TOWN_PATH={(198,174,132),(210,187,153),(130,127,99),(226,214,178)}
SUNFLORA_BLOB = "b80e49a7ec6f294ebadfbcc68fd36964a7955cd5"
ZONES = [
  (26,30,38,41), # enrollment by the southern paved approach
  (4,8,28,30), (10,14,28,30), (16,18,27,29), (12,15,31,33), (17,19,34,37),
  (16,20,32,34), (23,27,35,37), (24,29,37,41), (28,33,40,45), (28,33,45,50),
]
PROTECT = {(1,29),(30,49)}
METHOD = "PaldeaArtazonSunflora"
MAP = f"Data/Map{ARTAZON}.rxdata"


def neighbors(p):
    x,y=p
    return [(x-1,y),(x+1,y),(x,y-1),(x,y+1)]

COURT={(x,y) for x in range(31,36) for y in range(33,39)}
SPAWN=(31,38)
EXIT=(31,39)
LEADER=(33,34)
STAND=(33,35)
DESK=b"Paldea: Artazon Sunflora registration [QA]"

def samples(image, point):
    # Match the independently surveyed 8x8 interior pixel grid.
    x, y = point
    return [image.getpixel((32*x+i,32*y+j)) for i in range(2,31,4) for j in range(2,31,4)]

def shortest(cells,source,dest):
    require(source in cells and dest in cells,"Candidate gate or plaza obstructed")
    parents={source:None}
    work=deque([source])
    while work:
        n=work.popleft()
        if n==dest:
            route=[]
            while n is not None:
                route.append(n)
                n=parents[n]
            return route[::-1]
        for dx,dy in DIRECTIONS:
            p=n[0]+dx,n[1]+dy
            if p in cells and p not in parents:
                parents[p]=n
                work.append(p)
    raise ValueError("Approved plaza road is disconnected")

def outline(out):
    """Original disposable stand-in; the project can later swap the approved sprite."""
    piece=Image.new("RGBA",(28,36))
    d=ImageDraw.Draw(piece)
    d.ellipse((6,4,22,21),fill="#cfab91",outline="#633f33")
    d.polygon([(6,13),(3,3),(12,8),(15,1),(19,8),(24,6),(22,16),(17,11)],
              fill="#547455",outline="#2c4b3b")
    d.rounded_rectangle((6,17,22,32),3,fill="#59475c",outline="#2d3443",width=2)
    d.line(((8,20),(20,31)),fill="#814a72",width=3)
    d.rectangle((7,30,12,35),fill="#292936")
    d.rectangle((16,30,21,35),fill="#292936")
    sheet=Image.new("RGBA",(112,144))
    for y in range(4):
        for x in range(4):
            sheet.paste(piece,(28*x,36*y))
    chars=out/"Graphics"/"Characters"/f"trainer_{TYPE}.png"
    front=out/"Graphics"/"Trainers"/f"{TYPE}.png"
    require(not chars.exists() and not front.exists(),"Would replace an existing Brassius sprite")
    sheet.save(chars)
    piece.resize((112,144),Image.Resampling.NEAREST).save(front)


def connected(cells,source):
    require(source in cells,"Blocked arrival")
    seen={source}
    queue=[source]
    while queue:
        for p in neighbors(queue.pop()):
            if p in cells and p not in seen:
                queue.append(p)
                seen.add(p)
    return seen


def command(code,indent,params):
    return RubyObject("RPG::EventCommand",{"@code":code,"@indent":indent,"@parameters":params})


def build_town(model,image,template):
    def event_page(script=None,sprite="",warp=None):
        page=deepcopy(template[3 if sprite else 1].attrs["@pages"][0])
        page.attrs["@graphic"].attrs["@character_name"]=sprite.encode()
        page.attrs["@list"]=[command(355,0,[script.encode()]),command(0,0,[])] if script else []
        return page

    def actor(events,pos,label,pages):
        event=deepcopy(template[1])
        eid=len(events)+1
        event.attrs.update({"@id":eid,"@x":pos[0],"@y":pos[1],"@name":label,"@pages":pages})
        events[eid]=event
        return eid

    def transfer(method,xy,direction,fallback=None):
        page=event_page(warp=(ARTAZON,*xy))
        instructions=[(111,0,[12,f"{SCRIPT}.{method}?(@event_id,get_character(0))".encode()]),
                      (201,1,[0,ARTAZON,*xy,direction,0])]
        if fallback:
            instructions.extend([(411,0,[]),(355,1,[fallback])])
        page.attrs["@list"]=[command(*row) for row in [*instructions,(412,0,[]),(0,0,[])]]
        return page
    m=model
    w,h=m.attrs["@width"],m.attrs["@height"]
    events=m.attrs["@events"]
    require((w,h)==(104,64) and not events and not m.attrs["@encounter_list"],"Artazon shape")
    cells=list(struct.unpack(f"<{3*w*h}H",m.attrs["@data"].data[20:]))
    dry={(x,y) for x in range(1,36) for y in range(27,53)
         if sum(c in TOWN_PATH for c in samples(image,(x,y)))>=38}
    path=shortest(dry|{(30,49)},(30,49),(1,29))
    require(49<=len(path)<=57 and sum(c in TOWN_PATH for c in samples(image,(0,29)))>=40,"West exit")
    for x,y in path:
        i=y*w+x
        require(cells[i] in (384,385) and cells[i+w*h]==cells[i+2*w*h]==0,"Road collision")
        cells[i]=385
    gate=event_page()
    gate.attrs["@list"]=[command(*c) for c in [
        (111,0,[12,b"PaldeaArtazonRoad.allow?(@event_id,get_character(0))"]),
        (201,1,[0,8014,60,18,4,0]),(412,0,[]),(0,0,[])]]
    actor(events,(0,29),b"Paldea: South Province Area Three via Artazon [QA]",[gate])
    meta={"tiles":(63,64)}
    existing={(ev.attrs["@x"],ev.attrs["@y"]) for ev in events.values()}
    prior={(i%w,i//w) for i,v in enumerate(cells[:w*h]) if v==385}
    origin=(1,29)
    original=connected(prior-existing,origin)
    zone={(x,y) for y in range(27,53) for x in range(1,36)
          if sum(value in TOWN_PATH for value in samples(image,(x,y)))>=43}
    active=connected((prior|zone)-existing,origin)
    sw,sh=meta["tiles"]
    require(PROTECT<=original and all(0<x<sw-1 and 0<y<sh-1 for x,y in active),
            "Town sidewalk would leak into sealed sectors")

    # One owner per reviewed neighborhood. Pick a solid paved cell that will
    # not block older paths, another Sunflora, or any already assigned stance.
    taken=set(existing)|PROTECT
    for item,(x0,x1,y0,y1) in enumerate(ZONES):
        possibilities=[]
        for pos in sorted(p for p in active & zone if x0<=p[0]<=x1 and y0<=p[1]<=y1 and p not in taken):
            nt=connected(active-{pos},origin)
            if nt != active-{pos}:
                continue
            for stance in neighbors(pos):
                if stance in nt and stance not in taken:
                    possibilities.append((pos in prior, pos, stance))
        require(possibilities,"No safe walk-up in Artazon neighborhood "+str(item)+
                " candidate cells="+repr(sorted(p for p in active & zone if x0<=p[0]<=x1 and y0<=p[1]<=y1)))
        _,pos,stance=min(possibilities)
        taken.update({pos,stance})
        active.remove(pos)
        step=":desk" if item==0 else str(item)
        label="Artazon Sunflora registration" if item==0 else f"Artazon Sunflora {item}"
        sprite="PaldeaQACortondoStaff" if item==0 else "PaldeaQAArtazonSunflora"
        p=event_page(script=f"{METHOD}.run(@event_id,get_character(0),{step})",sprite=sprite)
        pages=[p]
        if item:
            off=event_page(script="nil")
            off.attrs["@condition"].attrs.update({"@self_switch_valid": True, "@self_switch_ch": b"A"})
            off.attrs["@list"]=[command(0,0,[])]
            off.attrs["@through"]=True
            pages.append(off)
        require(p.attrs["@trigger"]==0,"A Sunflora must be approached on purpose")
        actor(events,pos,("Paldea: "+label+" [QA]").encode(),pages)

    added=active-prior
    for x,y in added:
        k=x+y*w
        require(cells[k]==384 and cells[k+w*h]==cells[k+2*w*h]==0,"A sidewalk would overwrite authored layers")
        cells[k]=385
    pix=image
    names={e.attrs["@name"]:e for e in events.values()}
    desk=names[DESK]
    deskpos=(desk.attrs["@x"],desk.attrs["@y"])
    fallback=b"PaldeaArtazonSunflora.run(@event_id,get_character(0),:desk)"
    page,=desk.attrs["@pages"]
    require(any(fallback in e.attrs["@parameters"] for e in page.attrs["@list"]),
            "Cannot identify the original challenge registration event")
    positions={(e.attrs["@x"],e.attrs["@y"]) for e in events.values()}
    floor={(i%w,i//w) for i,t in enumerate(cells[:w*h]) if t==385}
    safe=connected(floor-positions,(1,29))
    approaches=[p for p in neighbors(deskpos) if p in safe]
    require(approaches,"No safe return location at the same owned registration desk")
    ret=approaches[0]
    green=lambda pixel: 100<=pixel[0]<=165 and 165<=pixel[1]<=210 and 90<=pixel[2]<=155 and \
                       pixel[1]>pixel[0]+23 and pixel[1]>pixel[2]+35
    planks=COURT-{LEADER}
    require(not (COURT|{EXIT}) & (floor|positions) and
            all(sum(green(c) for c in samples(pix,p))>=30 for p in COURT|{EXIT}) and
            connected((floor|planks)-positions,SPAWN)==planks and STAND in planks,
            "Painted arena is not an independent reviewed sector")
    for x,y in planks:
        i=x+y*w
        require(cells[i]==384 and cells[i+w*h]==cells[i+2*w*h]==0,"New pitch overlaps an existing terrain layer")
        cells[i]=385
    page.attrs["@list"]=transfer("court",SPAWN,8,fallback).attrs["@list"]
    out_event=actor(events,EXIT,b"Paldea: Exit Brassius's court [QA]",
                    [transfer("leave_court",ret,2)])
    boss=actor(events,LEADER,b"Paldea: Brassius at the Artazon battle court [QA]",[event_page(
        script=f"{SCRIPT}.match(@event_id,get_character(0))",sprite=f"trainer_{TYPE}")])
    m.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(cells))+
                              struct.pack(f"<{len(cells)}H",*cells))
    require(len(events)==14 and (out_event,boss)==(13,14),"Unexpected Gym event")
    return m


def attach(base,files,kitakami,campaign):
    verified(kitakami,ARTIFACT)
    area=loads(files["Data/Map8014.rxdata"]).attrs
    require(area["@events"][7].attrs["@name"]==b"Paldea: Artazon via South Province Area Three [QA]",
            "West road not connected")
    table="Data/Tilesets.rxdata"
    index="Data/MapInfos.rxdata"
    town="Data/Map8004.rxdata"
    slots=loads(files[table])
    info=loads(files[index])
    require(8004 not in info and 8004 not in loads((base/"Data/map_metadata.dat").read_bytes())
            and not (base/town).exists(),"Artazon conflict")
    def add(key,raw):
        require(key not in files and (not (base/key).exists() or (base/key).read_bytes()==raw),key)
        files[key]=raw
    with ZipFile(kitakami) as z:
        line,=[s for s in z.read("raster.rb").decode().splitlines() if s.startswith("8004=>")]
        width,height,boxes=json.loads(line.split("=>")[1].rstrip(","))
        raster=Image.new("RGB",(width*32,height*32))
        for i,box in enumerate(boxes):
            key=f"Graphics/Pictures/PaldeaApproved8004/{i:03}.png"
            data=z.read(key)
            add(key,data)
            with Image.open(BytesIO(data)) as section:
                raster.paste(section.convert("RGB"),tuple(box))
        model=loads(z.read(town))
        role=loads(z.read(table))[model.attrs["@tileset_id"]]
        require(role.attrs["@tileset_name"]==b"PaldeaApprovedGeometry8004","Palette")
        key="Graphics/Tilesets/PaldeaApprovedGeometry8004.png"
        add(key,z.read(key))
        model.attrs["@tileset_id"]=role.attrs["@id"]=len(slots)
        slots.append(role)
        info[8004]=loads(z.read(index))[8004]
        info[8004].attrs["@order"]=1+max(t.attrs["@order"] for t in info.values())
    template=loads((base/"Data/Map8003.rxdata").read_bytes()).attrs["@events"]
    built=build_town(model,raster,template)
    files[town]=serialize(built,EVENT_CLASSES)
    files[index]=serialize(info)
    files[table]=serialize(slots)
    require(loads(files[town])==built and loads(files[index])==info and loads(files[table])==slots,
            "Artazon round trip")
    sprite=(base/"Graphics/Characters/Object_SUNFLORA.png").read_bytes()
    require(hashlib.sha1(b"blob %d\0"%len(sprite)+sprite).hexdigest()==SUNFLORA_BLOB,"Sunflora graphic")
    add("Graphics/Characters/PaldeaQAArtazonSunflora.png",sprite)
    with TemporaryDirectory() as temp:
        root=Path(temp)
        for name in ("Characters","Trainers"):
            (root/"Graphics"/name).mkdir(parents=True)
        outline(root)
        for p in root.rglob("*.png"):
            add(p.relative_to(root).as_posix(),p.read_bytes())
    def extend(source):
        marker="BLUE_PALDEA_RASTER_PLAN={"
        before="IDS = [8000,8001,8002,8003,8012,"
        require(source.count(marker)==source.count(before)==1 and "8004=>" not in source,"Raster ownership")
        return source.replace(marker,marker+"\n"+line+"\n").replace(before,before.replace("8012","8004,8012"))
    compiled="Data/PluginScripts.rxdata"
    plugin="Plugins/ZZZZ Blue Story and Presentation/RegionStart.rb"
    files[compiled]=replace_comp(files[compiled],b"RegionStart.rb",extend)
    files[plugin]=extend(files[plugin].decode("utf8")).encode()
    road,trial,gym=[verified(campaign/name,digest) for name,digest in PINS.items()]
    binding,=[node for node in ast.parse(road).body if isinstance(node,ast.Assign)
              and isinstance(node.targets[0],ast.Name) and node.targets[0].id=="RUBY"]
    files["Data/MapIDArtazon.rb"]=b"\n".join([ast.literal_eval(binding.value).encode(),gym,trial])
    files["Data/MapIDRegional.rb"]+=b'\nload "Data/MapIDArtazon.rb"\n'
