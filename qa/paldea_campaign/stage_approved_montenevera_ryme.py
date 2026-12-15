"""Attach 2D Montenevera authored events on the verified snow and stage sectors."""
import argparse,json,shutil,struct,subprocess
from pathlib import Path
from PIL import Image,ImageDraw
from compose_approved_opening_transfers import read_cells
from build_johto_events import EVENT_CLASSES,event_page
from mount_approved_cabo_poco_path import ROOT
from mount_approved_gym_towns import crop
from mount_approved_player_home import connected
from paldea_cabo_poco import RubyData,serialize
from stage_approved_artazon_road import samples
from stage_approved_cove_descent import actor
from stage_approved_farewell_gate import command
from stage_approved_medali_larry import path,HALL_PALETTE
from stage_approved_opening_art import child,require

MID=8011
CITY="exteriores/12-montenevera/mapa.png"
HALL="interiores/14-paldea-14-recepcao-montenevera/mapa.png"
START=(15,16)
DOOR=(20,24)
DOOR_STAND=(20,25)
STAGE=(25,36)
STAGE_STAND=(24,36)
ENTER=(26,36)
RET=(25,38)
RET_STAND=(26,38)
SNOW={(184,202,217),(186,203,215),(225,232,230),(191,210,227),(125,150,173)}
PAINT={(119,123,152),(222,216,222),(229,189,113)}
ROLES={
    "tas":((28,35),(28,36),"Tas warm-up","trainer_PALDEA_QA_MONTENEVERA_TRAINER"),
    "lani":((30,35),(30,36),"Lani warm-up","trainer_PALDEA_QA_MONTENEVERA_TRAINER"),
    "sledge":((33,35),(33,36),"MC Sledge warm-up","trainer_PALDEA_QA_MONTENEVERA_TRAINER"),
    "ryme":((31,37),(31,38),"Ryme at the stage","trainer_PALDEA_QA_RYME"),
}

def figure(out):
    for key,hat,coat in [
       ("trainer_PALDEA_QA_MONTENEVERA_TRAINER","#8a6e81","#7b6297"),
       ("trainer_PALDEA_QA_RYME","#ccc4d8","#482937"),
    ]:
        p=Image.new("RGBA",(28,36))
        d=ImageDraw.Draw(p)
        d.rounded_rectangle((5,15,23,30),3,fill=coat,outline="#3c334f")
        d.ellipse((4,1,24,21),fill=hat,outline="#665584")
        d.ellipse((9,9,21,21),fill="#ba8761")
        d.point((15,12),fill="#332236")
        d.point((19,12),fill="#332236")
        d.rectangle((7,29,12,35),fill="#392e42")
        d.rectangle((16,29,21,35),fill="#392e42")
        d.line(((9,25),(22,27)),fill="#cbaf72",width=2)
        sheet=Image.new("RGBA",(112,144))
        for i in range(4):
            for j in range(4):sheet.paste(p,(i*28,j*36))
        overworld=out/"Graphics/Characters"/(key+".png")
        trainer=out/"Graphics/Trainers"/(key.removeprefix("trainer_")+".png")
        require(not overworld.exists() and not trainer.exists(),"Montenevera sprite already exists")
        sheet.save(overworld)
        p.resize((112,144),Image.Resampling.NEAREST).save(trainer)


def stage(base,archive,out):
    base,archive=(v.resolve(strict=True) for v in (base,archive))
    require(not out.exists() and not out.resolve().is_relative_to(base),"Need fresh Montenevera output")
    proof=json.loads(child(base,"gym-upper-terrain-receipt.json").read_bytes())
    require(any(r["mapid"]==MID and not r["linked"] for r in proof["maps"]) and
            not proof["campaign_installed"],"Expected the sealed Montenevera reception")
    idx=json.loads(child(archive,"index.json").read_bytes())["maps"]
    c,cm=crop(archive,idx,CITY)
    r,rm=crop(archive,idx,HALL)
    c,r=[o.convert("RGB") for o in (c,r)]
    require(tuple(cm["tiles"])==(55,53) and tuple(rm["tiles"])==(34,20),"Montenevera changed size")
    offset=lambda x,y:(x+61,y+2)
    hall_spawn=offset(16,18)
    hall_exit=offset(16,19)
    hall_actor=offset(16,7)
    hall_stand=offset(16,8)
    rel=f"Data/Map{MID}.rxdata"
    raw=child(base,rel).read_bytes()
    m,(w,h),cells=read_cells(raw)
    old,_,before=read_cells(raw)
    events=m.attrs["@events"]
    occupied={(e.attrs["@x"],e.attrs["@y"]) for e in events.values()}
    floor={(i%w,i//w) for i,z in enumerate(cells[:w*h]) if z==385}
    props={DOOR,STAGE,RET,hall_exit,hall_actor,*[v[0] for v in ROLES.values()]}
    require((w,h)==(96,53) and not m.attrs["@encounter_list"] and
            not occupied&props and START in floor and len(props)==9,"Montenevera sector overlaps")
    require(sum(px in SNOW for px in samples(c,DOOR_STAND))>=40 and
            sum(px in SNOW for px in samples(c,STAGE_STAND))>=50 and
            sum(px==(164,166,151) for px in samples(r,(16,19)))>=42,
            "Guide or stage approach is not on a painted path")
    dry={(x,y) for x in range(14,26) for y in range(17,40)
         if sum(px in SNOW for px in samples(c,(x,y)))>=(36 if 20<=x<=25 and 30<=y<=36 else 43)}
    pitch={(x,y) for x in range(26,35) for y in range(34,39)
           if sum(px in PAINT for px in samples(c,(x,y)))>=42}
    aisle={offset(x,y) for x in range(15,18) for y in range(8,19)
           if sum(px in HALL_PALETTE for px in samples(r,(x,y)))>=32}
    anchors=[START,hall_spawn,ENTER]
    plan=floor.copy()
    for origin,candidates,stands in [(START,dry,[DOOR_STAND,STAGE_STAND]),(hall_spawn,aisle,[hall_stand]),
                                    (ENTER,pitch,[RET_STAND,*[v[1] for v in ROLES.values()]])]:
        for stop in stands:
            plan.update(path(origin,stop,(floor|candidates)-props-occupied))
    require(all(len(connected(plan-props-occupied,start)&set(anchors))==1 for start in anchors),
            "An entrance or the performance stage bypasses its guard")
    extra=plan-floor
    for x,y in extra:
        k=x+y*w
        require(cells[k]==384 and cells[k+w*h]==cells[k+2*w*h]==0,"A Montenevera path overlaps a solid layer")
        cells[k]=385
    ids={}
    for key,(pos,stand,where,face,label) in {
       "door":(DOOR,DOOR_STAND,hall_spawn,8,"Montenevera gym door"),
       "exit":(hall_exit,hall_spawn,DOOR_STAND,2,"Return to Montenevera stage"),
       "start":(STAGE,STAGE_STAND,ENTER,6,"MC Sledge stage welcome"),
       "stage_return":(RET,RET_STAND,STAGE_STAND,4,"Leave Montenevera court"),
    }.items():
        gate=event_page(warp=(MID,*where))
        if key=="start":
            gate.attrs["@graphic"].attrs["@character_name"]=b"trainer_PALDEA_QA_MONTENEVERA_TRAINER"
        x,y=stand
        guard=f"PaldeaMontenevera.start?(@event_id,get_character(0),{x},{y})" if key=="start" else \
              f"PaldeaMontenevera.door?(@event_id,get_character(0),:{key},{x},{y})"
        gate.attrs["@list"]=[command(*row) for row in [
            (111,0,[12,guard.encode()]),(201,1,[0,MID,*where,face,0]),(412,0,[]),(0,0,[])]]
        ids[key]=actor(events,pos,f"Paldea: {label} [QA]".encode(),[gate])
    for key,(pos,stand,label,sprite) in {**ROLES,"reception":
       (hall_actor,hall_stand,"Montenevera gym reception","PaldeaQAMedaliHost")}.items():
        page=event_page(script=f"PaldeaMontenevera.action(@event_id,get_character(0),:{key},{stand[0]},{stand[1]})",sprite=sprite)
        ids[key]=actor(events,pos,f"Paldea: {label} [QA]".encode(),[page])
    m.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(cells))+
                             struct.pack(f"<{len(cells)}H",*cells))
    blob=serialize(m,EVENT_CLASSES)
    check,_,after=read_cells(blob)
    require(check==m and all(v==events[n] for n,v in old.attrs["@events"].items()) and
            {i for i,(a,b) in enumerate(zip(before,after)) if a!=b}=={x+y*w for x,y in extra},
            "Only signed slopes and stage events should change")
    shutil.copytree(base,out)
    (out/rel).write_bytes(blob)
    figure(out)
    source=child(out,"paldea-opening-starter.rb")
    code=(ROOT/"qa/paldea_campaign/paldea_montenevera_ryme.rb").read_text(encoding="utf-8")
    source.write_text(source.read_text(encoding="utf-8")+"\n"+code,encoding="utf-8")
    subprocess.run(["ruby","-c",str(source)],check=True)
    require(all(f.read_bytes()==(out/"Data"/f.name).read_bytes() for f in (base/"Data").iterdir()
                if f"Data/{f.name}"!=rel),"Unrelated map data changed")
    (out/"montenevera-ryme-receipt.json").write_text(json.dumps({
      "mapid":MID,"owned_events":ids,"certified_cells":len(extra),"source":"https://www.youtube.com/watch?v=UwMXCYlkb4o&t=703s",
      "mechanics":"three required doubles, independent loss/retry, genuine badges, post-KO cheer adapts original stats",
      "intercity_portals":0,"native_gameplay_tested":False,"campaign_installed":False,
    },indent=2)+"\n",encoding="utf-8")
    print("PALDEA_APPROVED_MONTENEVERA_RYME_STATIC_OK",MID,len(ids),len(extra))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("base","archive","out"):p.add_argument("--"+key,type=Path,required=True)
    stage(**vars(p.parse_args()))
