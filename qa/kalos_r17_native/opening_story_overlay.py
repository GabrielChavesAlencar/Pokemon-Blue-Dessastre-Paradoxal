"""Detached starter / letter / Route 2 fixture from existing authored inputs."""
import json
from pathlib import Path
import struct
import sys

from build_johto_events import EVENT_CLASSES,event_page,ruby
from dry_overlay import BASE_INDEX,ROLE5_PNG,ROLE5_PASSAGE,digest,need,read
from kalos_opening_terrain import opening_extension
from kalos_opening_story_events import bind_story,route2_gate,MARKERS
from opening_corridor_overlay import direction
from server.ruby_marshal import RubyData,loads,text
from stage import serialize

IDS={"TERREO":297,"AQUACORDE":298,"R02":299}
IN_PNG="4676b506cd3b59014056e99ed8517cc9116a28a8c15f0728a4a0a8eeabedc440"
IN_PASS="0295d5c3d2f4600dd39084eff57eb3a2bc260e901a254479437a171486d3f1bd"


def build(original,sheets,sprite):
    out={}
    layout=opening_extension()
    layout["TERREO"]=original["TERREO"]
    for label,i in IDS.items():
        indoor=(label=="TERREO")
        tile_id,known,passage=sheets["7" if indoor else "5"]
        low=lambda tile:struct.unpack_from("<H",passage,20+2*tile)[0]&15
        spec=layout[label]
        arr=spec["local_tile_slots"]
        w,h=len(arr[0]),len(arr)
        need(w>0 and len(arr)==h and all(len(row)==w for row in arr),"Invalid authored rows")
        n=w*h
        words=[0]*(n*3)
        ground=set()
        for y,row in enumerate(arr):
            for x,cell in enumerate(row):
                tiles=[cell] if type(cell) is int else cell
                masks=set()
                need(1<=len(tiles)<=2 and set(tiles)<=known,"Unobserved tiles")
                for z,t in enumerate(tiles):
                    words[x+y*w+z*n]=t
                    if t:
                        masks.add(low(t))
                need(masks and masks<={0,15},"Directional/unknown tile mask")
                if masks=={0}:
                    ground.add((x,y))
        events,ports={},[]
        for n_event,(target,port) in enumerate(sorted(spec["links"].items()),1):
            trigger=tuple(port["trigger"])
            start=tuple(port["standing"])
            need({trigger,start}<=ground,"Port outside verified walkable area")
            if target not in IDS:
                tile=542 if indoor else 808
                need(tile in known and low(tile)==15,"Unrelated exits must stay closed")
                x,y=trigger
                words[x+y*w],words[x+y*w+n]=tile,0
                ground.remove(trigger)
                continue
            p2=layout[target]["links"][label]
            landing=tuple(p2["standing"])
            page=event_page(warp=(IDS[target],*landing),touch=True)
            page.attrs["@list"][0].attrs["@parameters"][4]=direction(p2["trigger"],landing)
            if label=="AQUACORDE":
                route2_gate(page)
            events[n_event]=ruby("RPG::Event",id=n_event,name=b"Kalos detached R2 gate",x=trigger[0],y=trigger[1],pages=[page])
            ports.append(port)
        audio=lambda:ruby("RPG::AudioFile",name=b"",volume=100,pitch=100)
        m=ruby("RPG::Map",width=w,height=h,tileset_id=tile_id,
               data=RubyData("Table",struct.pack("<5I",3,w,h,3,len(words))+struct.pack(f"<{len(words)}H",*words)),
               events=events,encounter_step=30,encounter_list=[],autoplay_bgm=False,autoplay_bgs=False,bgm=audio(),bgs=audio())
        bind_story(m,label,ground,ports,sprite)
        out[f"Map{i:03d}.rxdata"]=serialize(m,EVENT_CLASSES)
    return out


def stage(base,output,authored):
    base=base.resolve(strict=True)
    output=output.absolute()
    need(base.name=="BlueFontes" and output.name=="kalos-opening-story-overlay" and
         output.parent==base.parent and not output.exists(),"Expected fresh isolated story overlay")
    original=read(base,"Data/MapInfos.rxdata")
    need(digest(original)==BASE_INDEX,"Different published fixture index")
    infos=loads(original)
    used=set(IDS.values())
    need(not infos.keys()&used and not {p.name.casefold() for p in (base/"Data").iterdir()}&
         {f"map{i}.rxdata" for i in used},"Fixture overlap; no substitute IDs")
    k=json.loads(read(base,"Data/blue-kanto-install.json"))["maps"]
    tiles=loads(read(base,"Data/Tilesets.rxdata"))
    sheets={}
    for role,name,art,table in (("5","Outside",ROLE5_PNG,ROLE5_PASSAGE),("7","Interior general",IN_PNG,IN_PASS)):
        donor=k[role]
        need(type(donor) is int and donor in infos,"Missing official Kanto role")
        m=loads(read(base,f"Data/Map{donor:03d}.rxdata")).attrs
        t=m["@tileset_id"]
        a=tiles[t].attrs
        present=text(a["@tileset_name"])
        need(present in (name,"FRLG_Preview_"+name,"FRLG_Pilot_"+name),"Unexpected tileset role name")
        passage=a["@passages"].data
        need(digest(passage)==table and digest(read(base,f"Graphics/Tilesets/{present}.png"))==art,"Different donor palette")
        sheets[role]=(t,{key for (key,) in struct.iter_unpack("<H",m["@data"].data[20:])},passage)
    sprites=[]
    for m in (*MARKERS,"Object ball"):
        p=base/f"Graphics/Characters/{m}.png"
        if p.is_file() and read(base,f"Graphics/Characters/{m}.png").startswith(b"\x89PNG\r\n\x1a\n"):
            sprites.append(m)
    need(sprites,"No official installed QA event marker")
    out=build(json.loads(read(authored.resolve(strict=True).parent,authored.name)),sheets,sprites[0])
    saved=infos.copy()
    order=max(i.attrs["@order"] for i in infos.values())
    for seq,(label,i) in enumerate(IDS.items(),1):
        infos[i]=ruby("RPG::MapInfo",name=f"QA {label} story".encode("ascii"),parent_id=0,order=order+seq,
                      expanded=False,scroll_x=0,scroll_y=0)
    index=serialize(infos)
    check=loads(index)
    need(set(check)-set(saved)==used and all(check[i]==v for i,v in saved.items()),"Existing map index changed")
    out["MapInfos.rxdata"]=index
    out["KalosOpeningStory.rb"]=read(Path(__file__).resolve().parent,"KalosOpeningStory.rb")
    output.mkdir()
    for name,body in out.items():
        (output/name).write_bytes(body)
    need(read(base,"Data/MapInfos.rxdata")==original,"Source index changed")
    print("KALOS_STARTER_STORY_OVERLAY_ONLY:3_MAPS")


if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
