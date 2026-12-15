
"""Link the remaining Path of Legends trials to reviewed local MapID footprints."""
import argparse, json, shutil, struct, subprocess
from pathlib import Path

from compose_approved_opening_transfers import read_cells
from build_johto_events import EVENT_CLASSES, event_page
from mount_approved_cabo_poco_path import ROOT, table
from mount_approved_gym_towns import crop
from mount_approved_player_home import connected
from paldea_cabo_poco import RubyData, loads, serialize
from stage_approved_artazon_road import samples
from stage_approved_asado_titan import marker_assets, CHAMBER_TRAIL, INT
from stage_approved_cove_descent import actor
from stage_approved_farewell_gate import command
from stage_approved_opening_art import child, require
from PIL import Image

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
LABELS={
 "first":"Titã", "rematch":"Reencontro com Arven", "meal":"Sanduíche de Erva Mística",
 "den_in":"Entrada da câmara", "den_out":"Saída da câmara", "tatsugiri":"Titã verdadeiro",
 "bait":"Isca de Tatsugiri", "trace1":"Rastro 1", "trace2":"Rastro 2", "trace3":"Rastro 3","trace4":"Rastro 4",
 "coast_launch":"Embarque da margem", "island_launch":"Embarque da ilha",
 "enter":"Entrada do laboratório", "leave":"Saída do laboratório", "lab":"Mensagem do professor",
 "duel":"Duelo final de Arven",
}

def neighbors(p):
    x,y=p
    return ((x,y-1),(x-1,y),(x+1,y),(x,y+1))

def signed(image,box,predicate,min_pixels=48):
    return {(x,y) for x in range(box[0],box[2]+1) for y in range(box[1],box[3]+1)
            if sum(predicate(*p) for p in samples(image,(x,y)))>=min_pixels}

def proven(art,base,archive,mid,filename):
    rows=json.loads(child(base,"provincial-caves-and-eatery-receipt.json").read_bytes())["maps"]
    sector=[s for r in rows if r["mapid"]==mid for s in r["sectors"] if s["file"]==filename]
    require(len(sector)==1 and not sector[0]["portal_open"],"Herba chamber not originally sealed")
    im,meta=crop(archive,art,filename)
    require(meta["sha256"]==sector[0]["sha256"] and tuple(meta["tiles"])==(28,22),"Changed Herba art")
    return im.convert("RGB"),sector[0]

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
    def __init__(self,base,mid):
        self.mid=mid
        self.path=f"Data/Map{mid}.rxdata"
        raw=child(base,self.path).read_bytes()
        self.m,(self.w,self.h),self.cells=read_cells(raw)
        self.old,_,self.before=read_cells(raw)
        self.size=self.w*self.h
        self.events=self.m.attrs["@events"]
        self.occupied={(e.attrs["@x"],e.attrs["@y"]) for e in self.events.values()}
        self.floor={(i%self.w,i//self.w) for i,c in enumerate(self.cells[:self.size]) if c==385}
        require(not self.m.attrs["@encounter_list"],f"Unexpected native encounters on {mid}")
        self.touched={}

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
        name=f"Paldea: Legends {q} {LABELS[step]} [QA]"
        args=f":{q},:{step},@event_id,get_character(0)"
        if goto:
            mid,(x,y),direction=goto
            e=event_page(warp=(mid,x,y))
            e.attrs["@list"]=[command(*row) for row in [
                (111,0,[12,f"PaldeaLegendsTrail.guard?({args})".encode()]),
                (201,1,[0,mid,x,y,direction,0]),(412,0,[]),(0,0,[])]]
        else:
            sname="trainer_PALDEA_QA_ARVEN" if step in ("meal","duel","lab") else "PaldeaQAAsadoTraces"
            code=f"PaldeaLegendsTrail.action({args})"
            if swim:
                code=f"PaldeaLegendsTrail.swim(@event_id,get_character(0),:{step},{swim[0]},{swim[1]})"
            e=event_page(script=code,sprite=sname)
            if swim:e.attrs["@through"]=True
        eid=actor(self.events,p,name.encode(),[e])
        self.occupied.add(p)
        bindings.append([q,step,self.mid,eid,name,*p,*s])

    def write(self,out):
        self.m.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,self.w,self.h,3,len(self.cells))+
                                      struct.pack(f"<{len(self.cells)}H",*self.cells))
        payload=serialize(self.m,EVENT_CLASSES)
        check,_,reread=read_cells(payload)
        require(check==self.m and all(self.events[k]==v for k,v in self.old.attrs["@events"].items()) and
                {i for i,(a,b) in enumerate(zip(reread,self.before)) if a!=b}==
                {x+y*self.w for x,y in self.touched},"Modified unrelated native cells or events")
        (out/self.path).write_bytes(payload)

def compile_trial(game,archive,index,base,q,binding):
    mid,visual,chamber,anchor=TRIALS[q]
    source,meta=crop(archive,index,visual)
    source=source.convert("RGB")
    cave,sector=proven(index,base,archive,mid,chamber)
    require(anchor in game.floor,"Expected signed entrance to province")
    opened=None
    if q=="sky":
        extent=signed(source,(15,22,53,60),lambda r,g,b:(123<=r<=152 and g-r==38 and r-b==47)
                      or (r,g,b) in {(198,171,114),(145,125,88),(181,155,104),(197,166,119)},40)
        paths=connected((game.floor|extent)-game.occupied,anchor)
        require(min(x for x,y in paths)<=27,"Bombirdier approach does not reach the lower ridge")
        playable=paths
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
    return {"id":mid,"art_sha256":meta["sha256"],"cave_sha256":sector["sha256"],
            "connected_trial_cells":len(playable),"chamber_cells":len(room),
            "swimmable_cells":sum(t==386 for t in game.touched.values())}

def stage(base,archive,out):
    base,archive=(p.resolve(strict=True) for p in (base,archive))
    require(not out.exists() and not out.resolve().is_relative_to(base),"Need fresh Legends output")
    previous=json.loads(child(base,"asado-titan-story-receipt.json").read_bytes())
    require(previous["mapid"]==8034 and not previous["campaign_installed"],"Expected the Asado predecessor")
    index=json.loads(child(archive,"index.json").read_bytes())["maps"]
    maps={mid:NativeMap(base,mid) for mid in (8018,8023,8036,8028,8030)}
    bindings=[]
    stats=[compile_trial(maps[mid],archive,index,base,q,bindings) for q,(mid,*_) in TRIALS.items()]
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

    shutil.copytree(base,out)
    for game in maps.values():game.write(out)
    png=out/"Graphics/Characters/PaldeaQAAsadoTraces.png"
    if not png.exists():marker_assets(out)
    tiles_path="Data/Tilesets.rxdata"
    tiles=loads(child(base,tiles_path).read_bytes())
    prior=loads(child(base,tiles_path).read_bytes())
    shared=maps[8036].m.attrs["@tileset_id"]
    require(tiles[shared].attrs["@tileset_name"]==b"PaldeaApprovedGeometry8036","Wrong lake tileset")
    require(all(read_cells(p.read_bytes())[0].attrs["@tileset_id"]!=shared for p in (base/"Data").glob("Map*.rxdata")
                if p.name!="Map8036.rxdata" and p.stem[3:].isdigit()),"Lake collision tileset is shared")
    for prop,row in {"@passages":[15]*385+[0,0],"@priorities":[0]*387,
                     "@terrain_tags":[0]*386+[7]}.items():
        tiles[shared].attrs[prop]=table(row)
    ts_raw=serialize(tiles)
    require(loads(ts_raw)==tiles and all(a==b for i,(a,b) in enumerate(zip(prior,tiles)) if i!=shared),
            "Changed unrelated tilesets")
    (out/tiles_path).write_bytes(ts_raw)
    Image.new("RGBA",(256,32)).save(out/"Graphics/Tilesets/PaldeaApprovedGeometry8036.png")
    rb=child(out,"paldea-opening-starter.rb")
    bind="PaldeaLegendsTrail.bind!([\n"+",\n".join(
         f"[:{q},:{step},{mid},{eid},{json.dumps(name,ensure_ascii=False)},{x},{y},{sx},{sy}]"
         for q,step,mid,eid,name,x,y,sx,sy in bindings)+"\n])\n"
    runtime=(ROOT/"qa/paldea_campaign/paldea_legends_trail.rb").read_text(encoding="utf-8")
    rb.write_text(rb.read_text(encoding="utf-8")+"\n"+runtime+"\n"+bind,encoding="utf-8")
    subprocess.run(["ruby","-c",str(rb)],check=True)
    expected={tiles_path}|{m.path for m in maps.values()}
    require(all(f.read_bytes()==(out/"Data"/f.name).read_bytes() for f in (base/"Data").iterdir()
                if f"Data/{f.name}" not in expected),"A foreign campaign changed")
    (out/"legends-trail-story-receipt.json").write_text(json.dumps({
        "phases":stats,"events":bindings,"finale":"Five earned Titan/meal receipts + Lab + Arven victory",
        "receipt":"paldea.story.legends.arven_final.v1","global_movement_implemented":False,
        "swim":"two owned launch sites, local Casseroya surface, not a global license",
        "native_gameplay_tested":False,"campaign_installed":False},indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print("PALDEA_REMAINING_LEGENDS_STATIC_OK",len(maps),len(bindings),stats)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("base","archive","out"):
        p.add_argument("--"+key,type=Path,required=True)
    stage(**vars(p.parse_args()))
