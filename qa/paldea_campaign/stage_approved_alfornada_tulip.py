"""Integrate the approved Alfornada plaza, court and registration room."""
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

MID=8010
CITY="exteriores/05-alfornada/mapa.png"
HALL="interiores/15-paldea-15-recepcao-alfornada/mapa.png"
ORIGIN=(18,26)
DOOR=(44,25)
DOOR_STAND=(44,26)
COURT={(182,141,156),(242,221,217),(219,194,131)}
PLAZA={(203,158,118),(208,172,134),(215,188,151),(226,218,197),(177,139,146),
       (128,171,179),(208,178,124)}|COURT
ROLES={
 "dendra":((42,27),(43,27),"Dendra and Medicham","PaldeaQAAlfornadaCoach"),
 "emily":((44,29),(44,28),"Gym Trainer Emily","trainer_PALDEA_QA_ALFORNADA_TRAINER"),
 "rafael":((49,30),(48,30),"Gym Trainer Rafael","trainer_PALDEA_QA_ALFORNADA_TRAINER"),
 "tulip":((48,31),(47,31),"Tulip at the Alfornada court","trainer_PALDEA_QA_TULIP"),
}

def emitted(out):
    for key,hair,shirt in [("PaldeaQAAlfornadaCoach","#4d424d","#80a9a2"),
          ("trainer_PALDEA_QA_ALFORNADA_TRAINER","#8b6c4d","#9388b7"),
          ("trainer_PALDEA_QA_TULIP","#986287","#64548e")]:
        person=Image.new("RGBA",(28,36))
        d=ImageDraw.Draw(person)
        d.rounded_rectangle((5,15,23,30),3,fill=shirt,outline="#3c334f")
        d.ellipse((4,1,24,21),fill=hair,outline="#665584")
        d.ellipse((9,9,21,21),fill="#ba8761")
        d.point((15,12),fill="#332236")
        d.point((19,12),fill="#332236")
        d.rectangle((7,29,12,35),fill="#392e42")
        d.rectangle((16,29,21,35),fill="#392e42")
        sheet=Image.new("RGBA",(112,144))
        for i in range(4):
            for j in range(4):sheet.paste(person,(i*28,j*36))
        portrait=out/"Graphics/Characters"/(key+".png")
        require(not portrait.exists(),"Current Alfornada actor artwork already exists")
        sheet.save(portrait)
        if key.startswith("trainer_"):
            frame=out/"Graphics/Trainers"/(key.removeprefix("trainer_")+".png")
            require(not frame.exists(),"Current Alfornada trainer portrait already exists")
            person.resize((112,144),Image.Resampling.NEAREST).save(frame)

def stage(base,archive,out):
    base,archive=(p.resolve(strict=True) for p in (base,archive))
    require(not out.exists() and not out.resolve().is_relative_to(base),"Use fresh Alfornada output")
    cert=json.loads(child(base,"gym-upper-terrain-receipt.json").read_bytes())
    require(not cert["campaign_installed"] and any(r["mapid"]==MID and not r["linked"] for r in cert["maps"]),
            "Expected the approved unbound Alfornada court")
    idx=json.loads(child(archive,"index.json").read_bytes())["maps"]
    city,cm=crop(archive,idx,CITY)
    hall,hm=crop(archive,idx,HALL)
    city,hall=[i.convert("RGB") for i in (city,hall)]
    require(tuple(cm["tiles"])==(72,56) and tuple(hm["tiles"])==(34,20),"Alfornada geometry changed")
    off=lambda x,y:(x+78,y+2)
    inside=off(16,18); exit=off(16,19); clerk=off(16,7); lobby=off(16,8)
    require(sum(px==(82,123,148) for px in samples(city,DOOR))>=45 and
            sum(px==(118,138,112) for px in samples(city,DOOR_STAND))>=35 and
            sum(px==(164,166,151) for px in samples(hall,(16,19)))>=42,
            "Alfornada gym door, threshold or indoor return changed")
    rel=f"Data/Map{MID}.rxdata"
    raw=child(base,rel).read_bytes()
    m,(w,h),cells=read_cells(raw)
    old,_,prev=read_cells(raw)
    events=m.attrs["@events"]
    occupied={(e.attrs["@x"],e.attrs["@y"]) for e in events.values()}
    props={DOOR,exit,clerk,*[v[0] for v in ROLES.values()]}
    floor={(i%w,i//w) for i,p in enumerate(cells[:w*h]) if p==385}
    require((w,h)==(113,56) and len(props)==7 and ORIGIN in floor and
            not occupied&props and not m.attrs["@encounter_list"],"Alfornada owner collision")
    paved={(x,y) for x in range(18,50) for y in range(24,34)
           if sum(px in PLAZA for px in samples(city,(x,y)))>=42}
    # The signed pale overhang borders are walkable, not the red roofs beside them.
    border={(x,24) for x in range(20,24)}|{(42,26),(43,26)}
    paved.update(p for p in border if sum(px in PLAZA|{(118,138,112)} for px in samples(city,p))>=40)
    aisle={off(x,y) for x in range(15,18) for y in range(8,19)
           if sum(px in HALL_PALETTE for px in samples(hall,(x,y)))>=32}
    plan=floor.copy()
    for goal in [DOOR_STAND,*[v[1] for v in ROLES.values()]]:
        plan.update(path(ORIGIN,goal,(floor|paved|{DOOR_STAND})-props-occupied))
    plan.update(path(inside,lobby,(floor|aisle)-props-occupied))
    require(inside not in connected(plan-props-occupied,ORIGIN),"A lobby corridor bypasses its door")
    extra=plan-floor
    for x,y in extra:
        n=x+y*w
        require(cells[n]==384 and cells[n+w*h]==cells[n+2*w*h]==0,"Alfornada has an unrelated nonempty layer")
        cells[n]=385
    ids={}
    for key,p,stand,dst,face,label in [
        ("door",DOOR,DOOR_STAND,inside,8,"Alfornada gym reception door"),
        ("exit",exit,inside,DOOR_STAND,2,"Exit Alfornada reception"),
    ]:
        a=event_page(warp=(MID,*dst))
        a.attrs["@list"]=[command(*row) for row in [
          (111,0,[12,f"PaldeaAlfornada.door?(@event_id,get_character(0),:{key},{stand[0]},{stand[1]})".encode()]),
          (201,1,[0,MID,*dst,face,0]),(412,0,[]),(0,0,[])]]
        ids[key]=actor(events,p,f"Paldea: {label} [QA]".encode(),[a])
    for key,(p,stand,label,sprite) in {**ROLES,"clerk":(clerk,lobby,"Alfornada gym reception","PaldeaQAMedaliHost")}.items():
        a=event_page(script=f"PaldeaAlfornada.run(@event_id,get_character(0),:{key},{stand[0]},{stand[1]})",sprite=sprite)
        ids[key]=actor(events,p,f"Paldea: {label} [QA]".encode(),[a])
    m.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(cells))+
                              struct.pack(f"<{len(cells)}H",*cells))
    packed=serialize(m,EVENT_CLASSES)
    check,_,next_map=read_cells(packed)
    require(check==m and all(v==events[i] for i,v in old.attrs["@events"].items()) and
            {i for i,(p,q) in enumerate(zip(prev,next_map)) if p!=q}=={x+y*w for x,y in extra},
            "Unexpected content was modified in Alfornada")
    shutil.copytree(base,out)
    (out/rel).write_bytes(packed)
    emitted(out)
    boot=child(out,"paldea-opening-starter.rb")
    ruby=(ROOT/"qa/paldea_campaign/paldea_alfornada_tulip.rb").read_text(encoding="utf-8")
    boot.write_text(boot.read_text(encoding="utf-8")+"\n"+ruby,encoding="utf-8")
    subprocess.run(["ruby","-c",str(boot)],check=True)
    require(all(f.read_bytes()==(out/"Data"/f.name).read_bytes() for f in (base/"Data").iterdir()
                if f"Data/{f.name}"!=rel),"Unrelated region data changed")
    (out/"alfornada-tulip-receipt.json").write_text(json.dumps({
        "mapid":MID,"owned_events":ids,"certified_cells":len(extra),
        "adaptation":"four answer menu with 15 seconds per prompt in two rounds; no original animations",
        "leader":"Tulip, four original species and Psychic Tera Florges","reward":"MT120",
        "new_intercity_warps":0,"native_gameplay_tested":False,"campaign_installed":False,
    },indent=2)+"\n",encoding="utf-8")
    print("PALDEA_APPROVED_ALFORNADA_TULIP_STATIC_OK",MID,len(ids),len(extra))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("base","archive","out"):p.add_argument("--"+k,type=Path,required=True)
    stage(**vars(p.parse_args()))
