"""Wire the Levincia reception, the three owned sightings and two trainers, and Iono's court."""
import argparse
import json
from pathlib import Path
import shutil
import struct
import subprocess

from PIL import Image, ImageDraw
from compose_approved_opening_transfers import read_cells
from build_johto_events import EVENT_CLASSES, event_page
from mount_approved_cabo_poco_path import ROOT
from mount_approved_gym_towns import crop, RECEPTION
from mount_approved_player_home import connected
from paldea_cabo_poco import RubyData, serialize
from stage_approved_artazon_road import samples
from stage_approved_cove_descent import actor
from stage_approved_farewell_gate import command
from stage_approved_opening_art import child, require

CITY=8005
MAP=f"Data/Map{CITY}.rxdata"
ART="exteriores/10-levincia/mapa.png"
HALL="interiores/11-paldea-11-recepcao-levincia/mapa.png"
CITY_COLORS={(200,212,194),(117,136,132),(206,220,206),(225,232,230),(120,144,127),(123,150,136)}
HALL_COLORS=RECEPTION[1]|{(164,166,151),(170,179,166),(124,138,130),(201,207,189),
                           (200,210,197),(142,153,144),(166,173,167),(168,170,158)}
COURT_COLORS={(102,174,205),(238,242,223),(229,201,92)}
PLATFORM_LIP={(216,211,197),(237,228,206)}
WALK=(28,91)
DOOR=(49,52)
DOOR_STAND=(49,53)
HALL_SPAWN=(114,20)
HALL_EXIT=(114,21)
DESK=(115,9)
DESK_STAND=(115,10)
PITCH_BOX={(x,y) for x in range(39,49) for y in range(38,45)}
PITCH_SPAWN=(41,44)
PITCH_EXIT=(41,45)
BOSS=(43,39)
SPECS={
    "street": ((46,54),"Mr Walksabout by the gym street","PaldeaQALevinciaDirector"),
    "marti": ((47,56),"Gym Trainer Marti","trainer_PALDEA_QA_IONO_FAN"),
    "center": ((33,64),"Mr Walksabout by the Pokemon Center","PaldeaQALevinciaDirector"),
    "michael": ((35,65),"Gym Trainer Michael","trainer_PALDEA_QA_IONO_FAN"),
    "court": ((47,42),"Mr Walksabout beside the central court","PaldeaQALevinciaDirector"),
}
TRIAL="PaldeaLevinciaStream"
LEADER="PaldeaLevinciaIono"


def transfer(method,xy,face,fallback=None):
    p=event_page(warp=(CITY,*xy))
    seq=[(111,0,[12,f"{LEADER}.{method}?(@event_id,get_character(0))".encode()]),
         (201,1,[0,CITY,*xy,face,0])]
    if fallback:
        seq += [(411,0,[]),(355,1,[fallback.encode()])]
    p.attrs["@list"]=[command(*row) for row in [*seq,(412,0,[]),(0,0,[])]]
    return p


def emit_assets(out):
    # Original render placeholders, not stock portraits from the retail game.
    for name,head,shirt,small in [
        ("PaldeaQALevinciaDirector","#e4dec9","#7b7754","#9a602c"),
        ("trainer_PALDEA_QA_IONO_FAN","#8a664d","#d0a431","#262f5b"),
        ("trainer_PALDEA_QA_IONO","#f2cedf","#e5bd56","#8abaca"),
    ]:
        png=Image.new("RGBA",(28,36))
        dr=ImageDraw.Draw(png)
        dr.rounded_rectangle((5,16,23,30),3,fill=shirt,outline="#383742",width=2)
        dr.rectangle((8,29,12,35),fill="#59597a")
        dr.rectangle((16,29,20,35),fill="#59597a")
        dr.ellipse((6,2,22,21),fill=head,outline="#534856",width=2)
        dr.ellipse((10,8,19,19),fill="#cc9b7f")
        dr.point((11,12),fill="#383742")
        dr.point((17,12),fill="#383742")
        dr.line(((6,24),(22,24)),fill=small,width=3)
        if name.endswith("_IONO"):
            dr.ellipse((3,3,8,11),fill=small)
            dr.ellipse((20,3,25,11),fill="#dc82bc")
        sheet=Image.new("RGBA",(112,144))
        for y in range(4):
            for x in range(4):
                sheet.paste(png,(x*28,y*36))
        char=out/"Graphics/Characters"/(name+".png")
        require(not char.exists(),"Existing overworld sprite must not be replaced")
        sheet.save(char)
        if name.startswith("trainer_"):
            portrait=out/"Graphics/Trainers"/(name.removeprefix("trainer_")+".png")
            require(not portrait.exists(),"Existing trainer art must not be replaced")
            png.resize((112,144),Image.Resampling.NEAREST).save(portrait)


def stage(base,archive,out):
    base,archive=(p.resolve(strict=True) for p in (base,archive))
    require(not out.exists() and not out.resolve().is_relative_to(base),"Use a fresh Levincia build")
    proof=json.loads(child(base,"gym-terrain-receipt.json").read_bytes())
    require(any(r["mapid"]==CITY and not r["linked"] for r in proof["maps"]) and
            not proof["campaign_installed"],"Expected the independently reviewed reception")
    approved=json.loads(child(archive,"index.json").read_bytes())["maps"]
    exterior,meta=crop(archive,approved,ART)
    interior,rmeta=crop(archive,approved,HALL)
    exterior,interior=(i.convert("RGB") for i in (exterior,interior))
    raw=child(base,MAP).read_bytes()
    map_obj,(w,h),data=read_cells(raw)
    old,_,prior=read_cells(raw)
    require((w,h)==(133,94) and tuple(meta["tiles"])==(92,94) and tuple(rmeta["tiles"])==(34,20) and
            not map_obj.attrs["@events"] and not map_obj.attrs["@encounter_list"],
            "Existing territory/event ownership changed")
    floor={(i%w,i//w) for i,c in enumerate(data[:w*h]) if c==385}
    street={(x,y) for x in range(27,55) for y in range(53,74)
            if sum(px in CITY_COLORS for px in samples(exterior,(x,y)))>=42}
    require(sum(px in {(82,123,148),(214,209,190)} for px in samples(exterior,DOOR))>=45 and
            sum(px==(118,138,112) for px in samples(exterior,DOOR_STAND))>=32 and
            sum(px in HALL_COLORS for px in samples(interior,(16,18)))>=31 and
            sum(px==(164,166,151) for px in samples(interior,(16,19)))>=31,
            "Gym threshold no longer matches the painted door or entrance mat")
    wing={(x+98,y+2) for x in range(15,19) for y in range(8,19)
          if sum(px in HALL_COLORS for px in samples(interior,(x,y)))>=35}
    pitch={p for p in PITCH_BOX if sum(px in COURT_COLORS for px in samples(exterior,p))>=36}
    require(not floor & (pitch|{PITCH_EXIT,DOOR,HALL_EXIT}) and
            sum(px in PLATFORM_LIP for px in samples(exterior,PITCH_EXIT))>=50,
            "Court boundary is not verified")
    court_actors={BOSS,SPECS["court"][0],PITCH_EXIT}
    city_actors={p[0] for key,p in SPECS.items() if key!="court"}
    new=(floor|street|wing|{DOOR_STAND,HALL_SPAWN}|pitch)-court_actors-{DOOR,HALL_EXIT,DESK}
    require(PITCH_SPAWN in new and HALL_SPAWN in new and DESK_STAND in connected(new,HALL_SPAWN) and
            HALL_SPAWN not in connected(new,WALK) and
            connected(new,PITCH_SPAWN)==pitch-court_actors,
            f"A hall or court became unreachable or unguarded ({PITCH_SPAWN in new}, {DESK_STAND in connected(new,HALL_SPAWN)}, {len(connected(new,PITCH_SPAWN))}/{len(pitch-court_actors)})")
    city_floor=connected(new-city_actors,WALK)
    near=lambda pos, live: any((pos[0]+a,pos[1]+b) in live for a,b in ((0,1),(1,0),(0,-1),(-1,0)))
    require(DOOR_STAND in city_floor and all(p in street and near(p,city_floor) for p in city_actors) and
            near(SPECS["court"][0],pitch-court_actors) and (43,40) in pitch-court_actors and
            floor<=new, "An existing approach or one of the physical search witnesses is blocked")
    extras=new-floor
    for x,y in extras:
        i=y*w+x
        require(data[i]==384 and data[i+w*h]==data[i+2*w*h]==0,"New path would overwrite a distinct layer")
        data[i]=385
    events=map_obj.attrs["@events"]
    mount=lambda p,name,pages: actor(events,p,("Paldea: "+name+" [QA]").encode(),pages)
    ids={}
    ids["gym_door"]=mount(DOOR,"Levincia gym door",[transfer("lobby",HALL_SPAWN,8)])
    ids["hall_exit"]=mount(HALL_EXIT,"Exit Levincia reception",[transfer("leave_lobby",DOOR_STAND,2)])
    ids["registration"]=mount(DESK,"Levincia livestream registration",[transfer("court",PITCH_SPAWN,8,
        f"{TRIAL}.run(@event_id,get_character(0),:desk)")])
    ids["court_exit"]=mount(PITCH_EXIT,"Exit Iono's court",[transfer("leave_court",DESK_STAND,2)])
    ids["leader"]=mount(BOSS,"Iono at the Levincia battle court",[event_page(
        script=f"{LEADER}.match(@event_id,get_character(0))",sprite="trainer_PALDEA_QA_IONO")])
    visible={}
    for key,(pos,label,sprite) in SPECS.items():
        off=event_page(script="nil")
        off.attrs["@list"]=[command(0,0,[])]
        off.attrs["@through"]=True
        page=event_page(script=f"{TRIAL}.run(@event_id,get_character(0),:{key})",sprite=sprite)
        page.attrs["@condition"].attrs.update({"@self_switch_valid":True,"@self_switch_ch":b"B"})
        visible[key]=mount(pos,label,[off,page])
    map_obj.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(data))+
                                   struct.pack(f"<{len(data)}H",*data))
    encoded=serialize(map_obj,EVENT_CLASSES)
    new_map,_,actual=read_cells(encoded)
    require(new_map==map_obj and len(events)==10 and not new_map.attrs["@encounter_list"] and
            {i for i,(x,y) in enumerate(zip(prior,actual)) if x!=y}=={x+y*w for x,y in extras},
            "Round-trip did not preserve city and other tables")
    shutil.copytree(base,out)
    (out/MAP).write_bytes(encoded)
    emit_assets(out)
    script=child(out,"paldea-opening-starter.rb")
    loc=ROOT/"qa/paldea_campaign"
    actors=", ".join(f"{key}: {n}" for key,n in sorted(visible.items()))
    stash=f"\nPaldeaLevinciaStream::IDS={{{actors}}}.freeze\n"
    code="\n".join((loc/f).read_text(encoding="utf-8") for f in
                   ("paldea_levincia_stream.rb","paldea_levincia_iono.rb"))
    script.write_text(script.read_text(encoding="utf-8")+"\n"+code+stash,encoding="utf-8")
    subprocess.run(["ruby","-c",str(script)],check=True)
    require(all(f.read_bytes()==(out/"Data"/f.name).read_bytes() for f in (base/"Data").iterdir()
                if f"Data/{f.name}"!=MAP),"Shared or unrelated map data changed")
    (out/"levincia-iono-receipt.json").write_text(json.dumps({
        "mapid":CITY,"city_sha256":meta["sha256"],"reception_sha256":rmeta["sha256"],
        "cases":visible,"portals_and_leader":ids,"collision_tiles":len(extras),
        "guard":"three physical sightings plus two genuine fan wins and report to reception",
        "badge":"regional only","reward":"MT048/Volt Switch","new_intercity_portals":0,
        "sprite":"original QA stand-in","engine_tested":False,"campaign_installed":False,
        "reference":"https://www.youtube.com/watch?v=lHdoYL3ibAU&t=11756s",
    },indent=2)+"\n",encoding="utf-8")
    print("PALDEA_APPROVED_LEVINCIA_IONO_STATIC_OK",CITY,len(events),len(extras))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("base","archive","out"):
        parser.add_argument("--"+name,type=Path,required=True)
    args=parser.parse_args()
    stage(args.base,args.archive,args.out)
