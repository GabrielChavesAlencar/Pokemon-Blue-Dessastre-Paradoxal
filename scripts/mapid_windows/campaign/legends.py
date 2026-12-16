"""Adapt the reviewed Legends trial geometry from 3029edc0 to the Windows roles."""
from collections import deque
from copy import deepcopy
from pathlib import Path
import json
import re
import struct
from PIL import Image
from server.ruby_marshal import RubyData, RubyObject
from scripts.mapid_windows.celadon_windows import check as require, sha, loads, serialize
from scripts.mapid_windows.poco_kanto_west_stage import EVENT_CLASSES
from scripts.mapid_windows.audit_regional_candidate import walk, table
from scripts.mapid_windows.campaign.west import (
    HERE, I, T, P, R, S, U, C, one, floors, occupied, samples, survey, center, dry, ROAD, shortest,
)
from scripts.mapid_windows.campaign.asado import png, reseal

TRIALS={
    "sky": (8018,"exteriores/22-paldea-west-area-1/mapa.png","cavernas/a06-herba-amarga-bombirdier/mapa.png",(47,57)),
    "steel": (8023,"exteriores/21-paldea-east-area-3/mapa.png","cavernas/a07-herba-salgada-orthworm/mapa.png",(48,37)),
    "dragon": (8036,"exteriores/38-lago-casseroya/mapa.png","cavernas/a09-herba-picante-casseroya/mapa.png",(41,50)),
}
# Local preferences are not collision authority. The compiler signs pixels, then
# requires actual connected floor and reserves distinct adjacent standing cells.
PREFER={
 "sky":(("first",(30,37)),("rematch",(22,30)),("den_in",(17,26))),
 "steel":(("den_in",(66,25)),("rematch",(63,27)),("trace4",(60,25)),("trace3",(58,28)),
          ("first",(56,30)),("trace2",(52,32)),("trace1",(48,36))),
 "dragon":(("bait",(38,32)),("first",(39,30)),("rematch",(42,30)),
           ("tatsugiri",(41,31)),("den_in",(37,30))),
}
WATER={(77,143,164),(82,141,164),(66,123,141),(117,182,185)}
LAKE_LAND={(131,167,111),(119,159,111),(113,156,108)}

def neighbors(p):
    x,y=p
    return ((x,y-1),(x-1,y),(x+1,y),(x,y+1))

def signed(image,box,predicate,min_pixels=48):
    return {(x,y) for x in range(box[0],box[2]+1) for y in range(box[1],box[3]+1)
            if sum(predicate(*p) for p in samples(image,(x,y)))>=min_pixels}

def place(floor,anchor,preferences,reserved=()):
    taken=set()
    stands=set(reserved)
    rows={}
    for step,target in preferences:
        rank=lambda pos:(abs(pos[0]-target[0])+abs(pos[1]-target[1]),pos[1],pos[0])
        candidates=sorted(floor-{anchor}-taken-stands,key=rank)
        for position in candidates:
            if rank(position)[0]>12:break
            safe=connected(floor-taken-{position},anchor)
            choices=sorted((set(neighbors(position))&safe)-stands,key=rank)
            if choices and stands<=safe:
                rows[step]=(position,choices[0])
                taken.add(position)
                stands.add(choices[0])
                break
        require(step in rows,f"Could not bind {step} to connected approved floor near {target}: {rows}")
    return rows

class NativeMap:
    def __init__(self,mid,m,template):
        self.mid=mid
        self.m=m
        self.template=template
        self.old=deepcopy(m)
        self.w,self.h=m.attrs["@width"],m.attrs["@height"]
        self.cells=list(table(m.attrs["@data"]))
        self.before=self.cells[:]
        self.size=self.w*self.h
        self.events=m.attrs["@events"]
        self.occupied=occupied(m)
        self.floor=floors(m)
        self.touched={}
        require(not m.attrs["@encounter_list"],"Unexpected native encounters")

    def paint(self, coords, tile):
        for x,y in coords:
            require(0<=x<self.w and 0<=y<self.h and (x,y) not in self.occupied,"Unsafe floor overlay")
            i=x+y*self.w
            if self.cells[i]==tile:continue
            require(self.cells[i]==384 and self.cells[i+self.size]==self.cells[i+2*self.size]==0,
                    f"Collision with prior native terrain at {self.mid}:{x},{y}")
            self.cells[i]=tile
            self.touched[x,y]=tile

    def event(self,bindings,q,step,pair,goto=None,swim=None):
        p,s=pair
        require(p not in self.occupied and s not in self.occupied and p!=s,"Actor collision")
        require(abs(p[0]-s[0])+abs(p[1]-s[1])==1,"Non-adjacent actor")
        name=f"Paldea: Legends {q} {step} [QA]"
        args=f":{q},:{step},@event_id,get_character(0)"
        if goto:
            mid,(x,y),direction=goto
            e=deepcopy(self.template.attrs["@pages"][0])
            e.attrs["@list"]=[command(*row) for row in [
                (111,0,[12,f"PaldeaLegendsTrail.guard?({args})".encode()]),
                (201,1,[0,mid,x,y,direction,0]),(412,0,[]),(0,0,[])]]
        else:
            sname="trainer_PALDEA_QA_ARVEN" if step in ("meal","duel","lab") else "PaldeaQAAsadoTraces"
            code=f"PaldeaLegendsTrail.action({args})"
            if swim:
                code=f"PaldeaLegendsTrail.swim(@event_id,get_character(0),:{step},{swim[0]},{swim[1]})"
            e=deepcopy(self.template.attrs["@pages"][0])
            e.attrs["@graphic"].attrs["@character_name"]=sname.encode()
            e.attrs["@list"]=[command(355,0,[code.encode()]),command(0,0,[])]
            if swim:e.attrs["@through"]=True
        eid=max(self.events,default=0)+1
        obj=deepcopy(self.template)
        obj.attrs.update({"@id":eid,"@x":p[0],"@y":p[1],"@name":name.encode(),"@pages":[e]})
        self.events[eid]=obj
        self.occupied.add(p)
        bindings.append([q,step,self.mid,eid,name,*p,*s])

    def export(self):
        self.m.attrs["@data"]=grid(self.w,self.h,self.cells)
        payload=serialize(self.m,EVENT_CLASSES)
        require(loads(payload)==self.m and all(self.events[k]==v for k,v in self.old.attrs["@events"].items()),
                "Foreign event or failed roundtrip")
        return payload


def command(code,indent,params):
    return RubyObject("RPG::EventCommand",{"@code":code,"@indent":indent,"@parameters":params})


def connected(options,anchor):
    require(anchor in options,f"Missing anchor {anchor}")
    seen={anchor}
    queue=deque([anchor])
    while queue:
        for point in neighbors(queue.popleft()):
            if point in options and point not in seen:
                seen.add(point)
                queue.append(point)
    return seen


def grid(width,height,cells):
    return RubyData("Table",struct.pack("<5I",3,width,height,3,len(cells))+struct.pack(f"<{len(cells)}H",*cells))


def vector(row):
    return RubyData("Table",struct.pack("<5I",1,len(row),1,1,len(row))+struct.pack(f"<{len(row)}H",*row))


def grassy(source,existing):
    # Keep strictly off the two water-edge cells on the diagonal. The small
    # detour at y=34 uses the dry meadow above the drawn road.
    options=set()
    for x in range(17,67):
        for y in range(24,40):
            pixels=samples(source,(x,y))
            def meadow(rgb):
                r,g,b=rgb
                return rgb in ROAD or (123<=r<=152 and g-r==38 and r-b==47)
            if not dry(source,x,y):
                continue
            if sum(p in ROAD for p in pixels)>=25 or (
                    meadow(center(source,x,y)) and sum(map(meadow,pixels))>=48):
                options.add((x,y))
    road=shortest(existing|options,(66,39),(20,26))
    require(len(road)==72 and not set(road)&{(40,35),(41,35)},"North ridge survey")
    return connected(options,(20,26))


INT={(r,r-g,r-g-b) for r in range(59,110) for g in range(8) for b in range(5,15)}
CHAMBER_TRAIL=[(13,y) for y in range(14,21)]+[(14,14)]


def compile_trial(game,source,cave,offset,q,binding):
    mid,_,_,anchor=TRIALS[q]
    source=source.convert("RGB")
    cave=cave.convert("RGB")
    sector={"offset":(offset,0),"anchor":(offset+12,15),"dry_cells":40}
    require(anchor in game.floor,"Expected signed entrance to province")
    opened=None
    if q=="sky":
        anchor=(66,39)
        extent=grassy(source,game.floor-game.occupied)
        playable=connected(extent|{anchor},anchor)
        require((20,26) in playable,"Ridge disconnected")
    elif q=="steel":
        extent=signed(source,(45,20,74,40),
                      lambda r,g,b:(r,g,b) in {(203,176,132),(145,125,88),(181,155,104)}
                      or (203<=r<=213 and r-g==30 and g-b==53),40)
        paths=connected((game.floor|extent)-game.occupied,anchor)
        require(max(x for x,y in paths)>=67,"Orthworm approach does not reach the mine")
        playable=paths
    else:
        shore=((51,46),(51,47))
        island=((40,33),(40,32))
        surface=signed(source,(31,29,60,49),lambda *px:px in WATER)
        lake=connected(surface,shore[0])
        require(island[0] in lake and len(lake)>=100,
                f"Lake crossing is not continuous: {len(lake)}")
        bank=signed(source,(50,47,53,49),lambda *px:px in LAKE_LAND or px==(178,160,128),40)
        safe_bank=connected((bank|game.floor)-game.occupied,anchor)
        require(shore[1] in safe_bank and safe_bank.isdisjoint(lake),"Missing safe walking approach to the lake")
        game.paint(safe_bank-game.floor,385)
        land=signed(source,(32,29,44,32),lambda *px:px in LAKE_LAND,40)
        playable=connected(land,island[1])
        require(len(playable)>=15 and not playable & game.floor and not playable & lake,
                f"Casseroya island has no distinct safe bank: {len(playable)}")
        game.paint(lake,386)
        opened=[shore,island]
        anchor=island[1]
    require(playable.isdisjoint(game.occupied),"Existing event in titan footprint")
    roles=place(playable,anchor,PREFER[q])
    if q=="sky":
        require(all(p not in game.floor for p,_ in roles.values()),"Western through road occupied")
    game.paint(playable-game.floor,385)
    ox,oy=sector["offset"]
    off=lambda p:(p[0]+ox,p[1]+oy)
    room=connected(game.floor,tuple(sector["anchor"]))
    require(not room & playable and len(room)==sector["dry_cells"],"Expected isolated Herba room")
    for p in CHAMBER_TRAIL:
        require(sum(px in INT for px in samples(cave,p))>=28,f"Unexpected {q} chamber floor at {p}")
    room|={off(p) for p in CHAMBER_TRAIL}
    lab_in=off((13,20))
    require(room==connected(room,lab_in),"Detached Herba chamber approach")
    game.paint(room-game.floor,385)
    meal=(off((14,13)),off((14,14)))
    exit_from=(off((13,21)),lab_in)
    require(meal[0] not in room and exit_from[0] not in room,"Chamber trigger collision")
    for step, pair in roles.items():
        dst=(mid,lab_in,8) if step=="den_in" else None
        game.event(binding,q,step,pair,goto=dst)
    game.event(binding,q,"meal",meal)
    game.event(binding,q,"den_out",exit_from,goto=(mid,roles["den_in"][1],2))
    if opened:
        for step,pair in zip(("coast_launch","island_launch"),opened):
            game.event(binding,q,step,pair,swim=pair[0])
    return len(playable)


LAKE="exteriores/38-lago-casseroya/mapa.png"
EAST="exteriores/21-paldea-east-area-3/mapa.png"
WEST="exteriores/24-paldea-west-area-3/mapa.png"
EAST_DRY={(203,176,132),(145,125,88),(181,155,104)}
LAKE_DECK=(154,155,163)
LAKE_DRY=LAKE_LAND | {(178,160,128),(176,163,120),(138,140,107),
                       LAKE_DECK,(200,202,212)}
NON_WALK_WATER=WATER | {(71,121,141),(48,82,95),(89,166,190),(107,185,215)}

# Selected on the signed 32-pixel raster. Stay south of the river; cross only
# where the actual gray bridge deck is drawn, not the river one tile east.
ACCESS=((41,50),(41,51),(40,51),(39,51),(39,52),(38,52),(37,52),(36,52),
        (36,53),(35,53),(34,53),(33,53),(33,54),(32,54),(31,54),(30,54),
        (29,54),(28,54),(27,54),(26,54),(26,55),(26,56))
BRIDGE=tuple((27,y) for y in range(47,57))
COAST_LAUNCH=(51,46)
ISLAND_LAUNCH=(40,33)
COAST_STAND=(51,47)
ISLAND_STAND=(40,32)

def compile_lake(game,img):
    total=set(ACCESS)|set(BRIDGE)
    require(ACCESS[0] in game.floor and game.occupied.isdisjoint(total),
            "Unsafe start or prior event on the Casseroya approach")
    for f in total:
        s=samples(img,f)
        require(sum(p in LAKE_DRY for p in s)>=52 and NON_WALK_WATER.isdisjoint(s),
                f"Casseroya tile {f} is not certified dry")
    for f in BRIDGE[1:-1]:
        require(sum(p==LAKE_DECK for p in samples(img,f))>=56,"Missing gray bridge decking")
    def tile(p):
        return game.cells[p[0]+p[1]*game.w]
    for f in ((28,50),(28,51),(28,52)):
        require(tile(f)!=385 and sum(p in WATER for p in samples(img,f))>=27,
                "Unbridged river was unexpectedly walkable")
    require(all(b in neighbors(a) for a,b in zip(ACCESS,ACCESS[1:])) and
            all(b in neighbors(a) for a,b in zip(BRIDGE,BRIDGE[1:])), "Disconnected survey")
    game.paint(total-game.floor,385)
    dry={(i%game.w,i//game.w) for i,c in enumerate(game.cells[:game.size]) if c==385}
    wet={(i%game.w,i//game.w) for i,c in enumerate(game.cells[:game.size]) if c==386}
    require(total | {COAST_STAND} <= connected(dry-game.occupied, ACCESS[0]),
            "The native walk does not reach the dock")
    require(ISLAND_LAUNCH in connected(wet,COAST_LAUNCH) and ISLAND_STAND in dry and
            ISLAND_STAND not in connected(dry,COAST_STAND),"Island must remain a swim-only approach")
    require(not total & wet,
            "Swimming terrain changed")
    return {"map":game.mid,"footprint":sorted(total),"new_dry_cells":len(game.touched),
            "bridge_deck":BRIDGE[1:-1],"swimmable_tiles":len(wet),
            "local_dock_to_bridge":True,"external_transfer_armed":False}


ART={
  8023:("21-paldea-east-area-3","16425c9dc25984dbc6ebf8f7fed7336d40e13a1c834327c6efb25d943a046135",
        "a07-herba-salgada-orthworm","e959a89bb458a500b736d58231f91663660b011d64d3eb589e1a82a6407d67b6"),
  8036:("38-lago-casseroya","adf18a420187bbf6dadc166f963243d812ff7d524d57397a0da98540899f02c1",
        "a09-herba-picante-casseroya","763420d41aac4fb9a840c47315083d3febd6e2a9d53957f535d48406605fe14b"),
  8030:("20-farol-poco-path-laboratorio","522fd27220989f612a791d99ec8a55d7eab5dee4763b96529bba3fae7e3ca131"),
  8018:("west","a94f354cff3f4ad89b7e0bb9e2e0c7e1086c1b0b9fd594229943254354c04654",
        "cave","e330bb7dc187a4285b58a8df0d381e3543668b31b886ee478f6f4b8f8a2727ed"),
}
SITES={
  8023:("province_12","Província Leste 3",(40,54,29,41),{(203,176,132),(145,125,88),(181,155,104)},25,(48,37),14),
  8030:("initial_lighthouse","Laboratório do Farol",(9,14,16,19),{(r,r+19,r+26) for r in range(80,100)},27,(9,16),24),
  8036:("casseroya_lake","Lago Casseroya",(41,58,46,53),{(178,160,128)},27,(41,50),47),
}


def add_site(mid,source,room,offset,files,maps,slots,idx,template,registry):
    key,title,(l,r,t,b),palette,minimum,anchor,count=SITES[mid]
    matches=[k for k,v in registry.items() if v["id"]==mid]
    require(matches==["paldea:sv:"+key] and registry[matches[0]]["owner"]=="paldea"
            and registry[matches[0]]["state"]=="reserved" and mid not in idx,"Wrong registry owner")
    rgb=source.convert("RGB")
    land=connected({(x,y) for x in range(l,r+1) for y in range(t,b+1)
                    if sum(p in palette for p in survey(rgb,x,y))>=minimum},anchor)
    require(len(land)==count,"Initial terrain "+str(mid))
    if room:
        cave=room.convert("RGB")
        herbs={(offset+x,y) for x in range(10,18) for y in range(14,19)
               if sum(p in INT for p in survey(cave,x,y))>=27}
        require(len(herbs)==40,"Herba cave shifted")
        land|=herbs
    width=offset+28 if room else source.width//32
    height=source.height//32
    canvas=Image.new("RGBA",(width*32,height*32))
    canvas.paste(source,(0,0))
    if room:
        canvas.paste(room,(offset*32,0))
    boxes=[]
    for y in range(0,canvas.height,512):
        for x in range(0,canvas.width,512):
            box=(x,y,min(x+512,canvas.width),min(y+512,canvas.height))
            tile=canvas.crop(box)
            if tile.getchannel("A").getbbox():
                files[f"Graphics/Pictures/PaldeaApproved{mid}/{len(boxes):03}.png"]=png(tile)
                boxes.append(box)
    role=deepcopy(slots[266])
    name=f"PaldeaApprovedGeometry{mid}"
    slot=len(slots)
    require(not any(s and s.attrs["@tileset_name"]==name.encode() for s in slots),"Existing role")
    role.attrs.update({"@name":name.encode(),"@tileset_name":name.encode(),"@id":slot})
    if mid==8036:
        for prop,row in {"@passages":[15]*385+[0,0],"@priorities":[0]*387,"@terrain_tags":[0]*386+[7]}.items():
            role.attrs[prop]=vector(row)
    slots.append(role)
    files[f"Graphics/Tilesets/{name}.png"]=png(Image.new("RGBA",(256,32)))
    obj=deepcopy(maps[8018].m)
    cells=[385 if (x,y) in land else 384 for y in range(height) for x in range(width)]+[0]*(width*height*2)
    obj.attrs.update({"@events":{},"@width":width,"@height":height,"@tileset_id":slot,"@data":grid(width,height,cells)})
    maps[mid]=NativeMap(mid,obj,template)
    idx[mid]=deepcopy(idx[8018])
    idx[mid].attrs.update({"@name":(title+" [QA]").encode(),"@order":max(v.attrs["@order"] for v in idx.values())+1})
    return f"{mid}=>"+json.dumps([width,height,boxes])+","


def build(work):
    root=work/"dot-windows-campaign-witness-20261215/candidate"
    west=work/"dot-west-one-windows-20261216"
    before={}
    for stage in ("west","asado"):
        before.update({k:v["after"] for k,v in json.loads((HERE/(stage+".json")).read_bytes())["files"].items()
                       if k in (I,T,P,C,R,S,U,"Data/Map8018.rxdata")})
    before["Data/Map8028.rxdata"]="e4ace12959eadb70983cf383aaf97f28e59c54548f87aabe5dbcaef9e1264d05"
    def read(k):
        raw=(root/k).read_bytes()
        require(k not in before or sha(raw)==before[k],"Wrong predecessor "+k)
        return raw
    raw=(west/"registry.json").read_bytes()
    require(sha(raw)=="64e5f1340cf296e22557a878dda0a528305169d40448af22f2e578870735a75d","Registry")
    registry=json.loads(raw)["maps"]
    idx=loads(read(I))
    slots=loads(read(T))
    require(len(idx)==1029 and len(slots)==267 and not set(SITES)&set(loads(read("Data/map_metadata.dat"))),
            "Occupied map metadata")
    files={}
    template=loads(read("Data/Map8003.rxdata")).attrs["@events"][1]
    maps={mid:NativeMap(mid,loads(read(f"Data/Map{mid}.rxdata")),template) for mid in (8018,8028)}
    art={}
    lines=[]
    for mid,pins in ART.items():
        base=west if mid==8018 else work/"dot-titans-windows-20261216"
        def load(n):
            path=base/(pins[n]+".png")
            require(sha(path.read_bytes())==pins[n+1],pins[n])
            return Image.open(path).convert("RGBA")
        visual=load(0)
        room=load(2) if len(pins)>2 else None
        offset=visual.width//32+6
        art[mid]=(visual,room,offset)
        if mid!=8018:
            lines.append(add_site(mid,visual,room,offset,files,maps,slots,idx,template,registry))
    bindings=[]
    paths={q:compile_trial(maps[mid],*art[mid],q,bindings) for q,(mid,*_) in TRIALS.items()}
    lake=maps[8036]
    lake.touched.clear()
    paths["bridge"]=compile_lake(lake,art[8036][0].convert("RGB"))["new_dry_cells"]
    front,lab=maps[8028],maps[8030]
    entrance,duel=((22,9),(23,9)),((22,12),(23,12))
    exit_from,prof=((9,19),(10,19)),((13,17),(12,17))
    for game,rows,anchor in [(front,(entrance,duel),(24,8)),(lab,(exit_from,prof),(11,18))]:
        dry=connected(game.floor-game.occupied-{p for p,_ in rows},anchor)
        require(all(s in dry for _,s in rows) and all(p in game.floor for p,_ in rows),
                f"No safe return in Map{game.mid}")
    front.event(bindings,"story","enter",entrance,goto=(8030,exit_from[1],8))
    lab.event(bindings,"story","leave",exit_from,goto=(8028,entrance[1],2))
    lab.event(bindings,"story","lab",prof)
    front.event(bindings,"story","duel",duel)
    require(len(bindings)==27,"Missing a physical Legends actor")

    for mid,game in maps.items():
        files[f"Data/Map{mid}.rxdata"]=game.export()
    live=floors(maps[8018].m)-maps[8018].occupied
    require(all((sx,sy) in connected(live,(100,62)) for q,step,mid,eid,name,x,y,sx,sy in bindings
                if mid==8018 and step in ("first","rematch","den_in")),"Bombirdier not reachable")
    files[I]=serialize(idx)
    files[T]=serialize(slots)
    require(loads(files[T])[:267]==loads(read(T)) and loads(files[I])==idx,"Shared table conflict")
    def extend(t):
        pattern=r"(module BlueWindowsPaldeaPrologue\n  IDS = )(\[[0-9, ]+\])(\.freeze)"
        row,=re.findall(pattern,t)
        old=json.loads(row[1])
        require(old==sorted(i for i in idx if 8000<=i<9000 and i not in SITES),"Previous ownership")
        t=one(t,"".join(row),row[0]+json.dumps(sorted(old+list(SITES)))+row[2])
        return one(t,"BLUE_PALDEA_RASTER_PLAN={","BLUE_PALDEA_RASTER_PLAN={\n"+"\n".join(lines)+"\n")
    files[R]=(one(one(read(R).decode(),before[I],sha(files[I])),"(expansion ? 1029 : 1015)","(expansion ? 1032 : 1015)")+
              'load "Data/MapIDLegends.rb"\n').encode()
    bind="PaldeaLegendsTrail.bind!([\n"+",\n".join(
         f"[:{q},:{step},{mid},{eid},{json.dumps(name,ensure_ascii=False)},{x},{y},{sx},{sy}]"
         for q,step,mid,eid,name,x,y,sx,sy in bindings)+"\n])\n"
    runtime=(HERE/"runtime/MapIDLegends.rb").read_text(encoding="utf8")
    files["Data/MapIDLegends.rb"]=(runtime+"\n"+bind).encode()
    reseal(read,files,extend)
    require({key for key in files if (root/key).exists()}==set(before),"Asset conflict")
    return files,dict(files={key:dict(before=before.get(key),after=sha(raw)) for key,raw in sorted(files.items())},
                      paths=paths,events=bindings,open_ingress=[8018,8030],external_links_missing=[8023,8036],gameplay=False)
