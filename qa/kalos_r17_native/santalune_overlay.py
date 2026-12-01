"""Detached R03–Santalune–Gym native walking fixture."""
import json
from pathlib import Path
import struct
import sys

from build_johto_events import EVENT_CLASSES,event_page,ruby
from dry_overlay import BASE_INDEX,ROLE5_PNG,ROLE5_PASSAGE,digest,need,read
from kalos_opening_terrain import opening_extension
from opening_corridor_overlay import direction,path
from opening_story_overlay import IN_PNG,IN_PASS
from server.ruby_marshal import RubyData,loads,text
from stage import serialize

IDS={"R03":297,"SANTALUNE":298,"GINASIO":299}
STOPS={"SANTALUNE":(15,11),"GINASIO":(11,3)}
BARRIERS={("SANTALUNE","R04"):((15,1),8),("SANTALUNE","R22"):((31,12),6)}


def fixture(sheets):
    layout=opening_extension()
    files,lands,ports={},{},{}
    for label,i in IDS.items():
        tile_id,known,passage=sheets["7" if label=="GINASIO" else "5"]
        mask=lambda t:struct.unpack_from("<H",passage,20+2*t)[0]&15
        spec=layout[label]
        rows=spec["local_tile_slots"]
        w,h=len(rows[0]),len(rows)
        n=w*h
        need(all(len(row)==w for row in rows),"Jagged authored rows")
        ground,words=set(),[0]*(n*3)
        for y,row in enumerate(rows):
            for x,(t,upper) in enumerate(row):
                need({t,upper}<=known and (mask(t) in (0,15)) and mask(upper) in (0,15),
                     "Unknown/directional tile")
                if mask(t)==mask(upper)==0:
                    ground.add((x,y))
                words[y*w+x]=t
                words[n+y*w+x]=upper
        events={}
        for e,(target,item) in enumerate(sorted(spec["links"].items()),1):
            start,trigger=tuple(item["standing"]),tuple(item["trigger"])
            need({start,trigger}<=ground,"Port outside walkable land")
            if target not in IDS:
                need(target in ("FLORESTA","CENTRO") and mask(808)==15,"Unexpected unconnected edge")
                pos=trigger[1]*w+trigger[0]
                words[pos],words[n+pos]=808,0
            else:
                peer=layout[target]["links"][label]
                landing=tuple(peer["standing"])
                face=direction(peer["trigger"],landing)
                page=event_page(warp=(IDS[target],*landing),touch=True)
                page.attrs["@list"][0].attrs["@parameters"][4]=face
                events[e]=ruby("RPG::Event",id=e,x=trigger[0],y=trigger[1],name=b"Detached Kalos Santalune link",pages=[page])
                ports[label,target]=(start,landing,e,direction(start,trigger),face)
            ground.remove(trigger)
        if label=="SANTALUNE":
            for (_, _),((x,y),d) in BARRIERS.items():
                bx,by = (x,y-1) if d==8 else (x+1,y)
                need((x,y) in ground and (bx,by) not in ground and mask(words[by*w+bx])==15,
                     "Future frontier must remain physically blocked")
        lands[label]=ground
        audio=lambda:ruby("RPG::AudioFile",name=b"",volume=100,pitch=100)
        data=RubyData("Table",struct.pack("<5I",3,w,h,3,len(words))+struct.pack(f"<{len(words)}H",*words))
        m=ruby("RPG::Map",width=w,height=h,tileset_id=tile_id,data=data,events=events,
               encounter_list=[],encounter_step=30,autoplay_bgm=False,autoplay_bgs=False,bgm=audio(),bgs=audio())
        files[f"Map{i:03d}.rxdata"]=serialize(m,EVENT_CLASSES)
    current,at="R03",(12,1)
    itinerary=[]
    visited=set()

    def walk(toward):
        nonlocal at
        for (x,y),d in path(at,toward,lands[current]):
            itinerary.append(("W",IDS[current],x,y,d))
        at=toward

    for peer in ("SANTALUNE","GINASIO","SANTALUNE","R03"):
        if current in STOPS and current not in visited:
            walk(STOPS[current])
            itinerary.append(("P",IDS[current],*at))
            visited.add(current)
            if current=="SANTALUNE":
                for (label,_), (p,d) in BARRIERS.items():
                    need(label==current,"Wrong frontier")
                    walk(p)
                    itinerary.append(("B",IDS[current],*at,d))
        start,landing,event,d,face=ports[current,peer]
        walk(start)
        itinerary.append(("T",IDS[current],*at,event,d,IDS[peer],*landing,face))
        current,at=peer,landing
    need(current=="R03" and at==(12,1) and visited==set(STOPS),"Wrong final landing")
    files["itinerary.csv"]="".join(",".join(map(str,row))+"\n" for row in itinerary).encode("ascii")
    return files


def stage(base,output):
    base=base.resolve(strict=True)
    output=output.absolute()
    need(base.name=="BlueFontes" and output.name=="kalos-santalune-corridor-overlay" and
         base.parent==output.parent and not output.exists(),"Expected own detached copy")
    original=read(base,"Data/MapInfos.rxdata")
    need(digest(original)==BASE_INDEX,"Published map index changed")
    infos=loads(original)
    ids=set(IDS.values())
    need(not infos.keys()&ids and not {p.name.casefold() for p in (base/"Data").iterdir()}&
         {f"map{i}.rxdata" for i in ids},"Previously occupied fixture slot")
    receipt=json.loads(read(base,"Data/blue-kanto-install.json"))["maps"]
    native=loads(read(base,"Data/Tilesets.rxdata"))
    sheets={}
    for role,name,art_sha,table_sha in (("5","Outside",ROLE5_PNG,ROLE5_PASSAGE),
                                       ("7","Interior general",IN_PNG,IN_PASS)):
        k=receipt[role]
        need(type(k) is int and k in infos,"Official donor absent")
        m=loads(read(base,f"Data/Map{k:03d}.rxdata")).attrs
        index=m["@tileset_id"]
        known={i for (i,) in struct.iter_unpack("<H",m["@data"].data[20:])}
        sheet=native[index].attrs
        present=text(sheet["@tileset_name"])
        need(present in (name,"FRLG_Preview_"+name,"FRLG_Pilot_"+name),"Role palette name changed")
        art=read(base,f"Graphics/Tilesets/{present}.png")
        passage=sheet["@passages"].data
        need(digest(art)==art_sha and digest(passage)==table_sha,"Official donor fingerprint mismatch")
        sheets[role]=(index,known,passage)
    out=fixture(sheets)
    prior=infos.copy()
    order=max(i.attrs["@order"] for i in infos.values())
    for n,(label,i) in enumerate(IDS.items(),1):
        infos[i]=ruby("RPG::MapInfo",name=f"QA Santalune {label}".encode("ascii"),parent_id=0,order=order+n,
                      expanded=False,scroll_x=0,scroll_y=0)
    out["MapInfos.rxdata"]=serialize(infos)
    check=loads(out["MapInfos.rxdata"])
    need(set(check)-set(prior)==ids and all(check[i]==v for i,v in prior.items()),"Changed prior MapInfo")
    output.mkdir()
    for name,body in out.items():
        (output/name).write_bytes(body)
    need(read(base,"Data/MapInfos.rxdata")==original,"Published index changed")
    print("KALOS_R03_SANTALUNE_GYM_OVERLAY_ONLY:3_MAPS")


if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
