"""Detached R02–Santalune Forest–R03 native walking fixture."""
import json
from pathlib import Path
import struct
import sys

from build_johto_events import EVENT_CLASSES,event_page,ruby
from dry_overlay import BASE_INDEX,ROLE5_PNG,ROLE5_PASSAGE,digest,need,read
from kalos_opening_terrain import opening_extension
from opening_corridor_overlay import direction,path
from server.ruby_marshal import RubyData,loads,text
from stage import serialize

IDS={"R02":297,"FLORESTA":298,"R03":299}
STOPS={"R02":(12,17),"FLORESTA":(10,24),"R03":(4,6)}
# Existing production grass_layout rectangles (R02–forest–R03 only).
GRASS={"R02":((10,17,14,18),(10,11,14,12),(10,5,14,6)),
       "FLORESTA":((9,22,12,25),(18,5,20,8),(9,9,11,10)),
       "R03":((4,6,8,9),(16,7,21,10))}


def fixture(index,known,passage,tags,art_height):
    layout=opening_extension()
    read_at=lambda table,t:struct.unpack_from("<H",table,20+2*t)[0]
    mask=lambda t:read_at(passage,t)&15
    cap=min(384+8*(art_height//32),(len(passage)-20)//2,(len(tags)-20)//2)
    grasses=[t for t in range(384,cap) if read_at(tags,t)==2 and mask(t)==0]
    need(grasses and min(grasses,key=lambda t:(t not in known,t))==390,"Expected stock Grass 2 tile")
    known=known|{390}
    files,lands,ports={},{},{}
    for label,i in IDS.items():
        spec=layout[label]
        rows=spec["local_tile_slots"]
        w,h=len(rows[0]),len(rows)
        n=w*h
        need(all(len(row)==w for row in rows),"Jagged authored rows")
        for x0,y0,x1,y1 in GRASS[label]:
            for y in range(y0,y1+1):
                for x in range(x0,x1+1):
                    if tuple(rows[y][x]) in ((385,0),(401,0)):
                        rows[y][x]=(390,0)
        need(tuple(rows[STOPS[label][1]][STOPS[label][0]])==(390,0),"Native grass witness missing")
        ground,words=set(),[0]*(n*3)
        for y,row in enumerate(rows):
            for x,(t,upper) in enumerate(row):
                need(t in known and upper==0 and mask(t) in (0,15),"Unknown/directional tile")
                if mask(t)==0:
                    ground.add((x,y))
                words[y*w+x]=t
        events={}
        for e,(target,item) in enumerate(sorted(spec["links"].items()),1):
            start,trigger=tuple(item["standing"]),tuple(item["trigger"])
            need({start,trigger}<=ground,"Port outside walkable land")
            if target not in IDS:
                need(target in ("AQUACORDE","SANTALUNE") and mask(808)==15,"Unexpected unconnected edge")
                words[trigger[1]*w+trigger[0]]=808
            else:
                peer=layout[target]["links"][label]
                landing=tuple(peer["standing"])
                face=direction(peer["trigger"],landing)
                page=event_page(warp=(IDS[target],*landing),touch=True)
                page.attrs["@list"][0].attrs["@parameters"][4]=face
                events[e]=ruby("RPG::Event",id=e,x=trigger[0],y=trigger[1],name=b"Detached Kalos forest link",pages=[page])
                ports[label,target]=(start,landing,e,direction(start,trigger),face)
            ground.remove(trigger)
        lands[label]=ground
        audio=lambda:ruby("RPG::AudioFile",name=b"",volume=100,pitch=100)
        data=RubyData("Table",struct.pack("<5I",3,w,h,3,len(words))+struct.pack(f"<{len(words)}H",*words))
        m=ruby("RPG::Map",width=w,height=h,tileset_id=index,data=data,events=events,
               encounter_list=[],encounter_step=30,autoplay_bgm=False,autoplay_bgs=False,bgm=audio(),bgs=audio())
        files[f"Map{i:03d}.rxdata"]=serialize(m,EVENT_CLASSES)
    current,at="R02",(12,23)
    itinerary=[]
    grassy=set()

    def walk(toward):
        nonlocal at
        for (x,y),d in path(at,toward,lands[current]):
            itinerary.append(("W",IDS[current],x,y,d))
        at=toward

    for peer in ("FLORESTA","R03","FLORESTA","R02"):
        if current not in grassy:
            walk(STOPS[current])
            itinerary.append(("G",IDS[current],*at))
            grassy.add(current)
        if current=="R03":
            walk((12,1))
            itinerary.append(("B",IDS[current],*at,8))
        start,landing,event,d,face=ports[current,peer]
        walk(start)
        itinerary.append(("T",IDS[current],*at,event,d,IDS[peer],*landing,face))
        current,at=peer,landing
    walk((12,23))
    need(grassy==set(IDS),"Not all native grass points tested")
    files["itinerary.csv"]="".join(",".join(map(str,row))+"\n" for row in itinerary).encode("ascii")
    return files


def stage(base,output):
    base=base.resolve(strict=True)
    output=output.absolute()
    need(base.name=="BlueFontes" and output.name=="kalos-forest-corridor-overlay" and
         base.parent==output.parent and not output.exists(),"Expected own detached copy")
    original=read(base,"Data/MapInfos.rxdata")
    need(digest(original)==BASE_INDEX,"Published map index changed")
    infos=loads(original)
    ids=set(IDS.values())
    need(not infos.keys()&ids and not {p.name.casefold() for p in (base/"Data").iterdir()}&
         {f"map{i}.rxdata" for i in ids},"Previously occupied fixture slot")
    k=json.loads(read(base,"Data/blue-kanto-install.json"))["maps"]["5"]
    need(type(k) is int and k in infos,"Official donor absent")
    m=loads(read(base,f"Data/Map{k:03d}.rxdata")).attrs
    index=m["@tileset_id"]
    known={i for (i,) in struct.iter_unpack("<H",m["@data"].data[20:])}
    sheet=loads(read(base,"Data/Tilesets.rxdata"))[index].attrs
    name=text(sheet["@tileset_name"])
    need(name in ("Outside","FRLG_Preview_Outside","FRLG_Pilot_Outside"),"Role 5 palette name changed")
    art=read(base,f"Graphics/Tilesets/{name}.png")
    passage=sheet["@passages"].data
    need(digest(art)==ROLE5_PNG and digest(passage)==ROLE5_PASSAGE,"Official role 5 fingerprint mismatch")
    tags=sheet["@terrain_tags"].data
    need(digest(tags)=="a4bccaa361437546042ada2f95e4ada614c50c60f024f558b5155dd3ba1727e9","Role 5 terrain tags changed")
    out=fixture(index,known,passage,tags,struct.unpack_from(">I",art,20)[0])
    prior=infos.copy()
    order=max(i.attrs["@order"] for i in infos.values())
    for n,(label,i) in enumerate(IDS.items(),1):
        infos[i]=ruby("RPG::MapInfo",name=f"QA forest {label}".encode("ascii"),parent_id=0,order=order+n,
                      expanded=False,scroll_x=0,scroll_y=0)
    out["MapInfos.rxdata"]=serialize(infos)
    check=loads(out["MapInfos.rxdata"])
    need(set(check)-set(prior)==ids and all(check[i]==v for i,v in prior.items()),"Changed prior MapInfo")
    output.mkdir()
    for name,body in out.items():
        (output/name).write_bytes(body)
    need(read(base,"Data/MapInfos.rxdata")==original,"Published index changed")
    print("KALOS_R02_FOREST_R03_OVERLAY_ONLY:3_MAPS")


if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
