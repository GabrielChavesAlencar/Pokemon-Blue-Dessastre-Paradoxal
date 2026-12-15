"""Bind Grusha and the 90-second downhill flags to the approved Glaseado native maps."""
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

MT=8040
ROOM=8041
ROAD="exteriores/36-montanha-glaseado/mapa.png"
HALL="interiores/16-paldea-16-recepcao-glaseado/mapa.png"
ANCHOR=(60,41)
DOOR=(61,36)
PORCH=(61,37)
START=(38,8)
START_STAND=(39,8)
FLAGS=[(39,10),(38,14),(40,17),(43,21),(49,23),(55,26)]
FINISH=(59,31)
GRUSHA=(62,31)
GRUSHA_STAND=(63,31)
UPPER_NPC=(60,32)
UPPER_STAND=(60,31)
LOBBY_UP=(12,11)
LOBBY_UP_STAND=(13,11)
LAND=(16,18)
EXIT=(16,19)
CLERK=(16,7)
DESK=(16,8)
SNOW={(223,222,211),(222,224,213),(215,217,211)}
SUMMIT={(214,218,213)}
FLANK={(199,209,216),(165,191,191),(185,202,210),(167,170,176)}

def evt_warp(dst,where,face,code):
    page=event_page(warp=(dst,*where))
    page.attrs["@list"]=[command(*row) for row in [
        (111,0,[12,code.encode()]),(201,1,[0,dst,*where,face,0]),(412,0,[]),(0,0,[])]]
    return page

def stage(base,archive,out):
    base,archive=(p.resolve(strict=True) for p in (base,archive))
    require(not out.exists() and not out.resolve().is_relative_to(base),"Need fresh Glaseado output")
    cert=json.loads(child(base,"glaseado-terrain-receipt.json").read_bytes())
    require(not cert["campaign_installed"] and cert["portals"]==0 and
            [v["mapid"] for v in cert["maps"]]==[MT,ROOM],"Expected original sealed mountain and lobby")
    md={r["mapid"]:r for r in cert["maps"]}
    sealed=json.loads(child(base,"provincial-caves-and-eatery-receipt.json").read_bytes())
    extension=[row for row in sealed["maps"] if row["mapid"]==MT]
    require(len(extension)==1 and extension[0]["previous_grid"]==md[MT]["grid"] and
            len(extension[0]["sectors"])==3 and
            all(not row["portal_open"] and row["offset"][0]>=md[MT]["grid"][0]+6
                for row in extension[0]["sectors"]),"Approved isolated Glaseado cave sectors are missing")
    idx=json.loads(child(archive,"index.json").read_bytes())["maps"]
    road,a=crop(archive,idx,ROAD)
    hall,b=crop(archive,idx,HALL)
    require(a["sha256"]==md[MT]["sha256"] and b["sha256"]==md[ROOM]["sha256"],"Reviewed Glaseado art changed")
    road,hall=[source.convert("RGB") for source in (road,hall)]
    data={}
    ids={}
    counts={}
    for world in [MT,ROOM]:
        rel=f"Data/Map{world}.rxdata"
        raw=child(base,rel).read_bytes()
        m,(w,h),cells=read_cells(raw)
        old,_,before=read_cells(raw)
        events=m.attrs["@events"]
        floor={(i%w,i//w) for i,x in enumerate(cells[:w*h]) if x==385}
        grid=tuple(extension[0]["grid"] if world==MT else md[world]["grid"])
        require((w,h)==grid and not events and not m.attrs["@encounter_list"],
                "The Glaseado stage would overwrite native contents")
        plan=floor.copy()
        put=lambda xy,text,pages:actor(events,xy,f"Paldea: {text} [QA]".encode(),pages)
        if world==MT:
            seal={DOOR,START,GRUSHA,UPPER_NPC}
            road_cells={(x,y) for x in range(36,66) for y in range(8,42)
                        if sum(px in SNOW for px in samples(road,(x,y)))>=39}
            summit={(x,y) for x in range(38,46) for y in range(8,18)
                    if sum(px in SNOW|SUMMIT for px in samples(road,(x,y)))>=48}
            flank={(x,y) for x in range(62,67) for y in range(30,39)
                   if sum(px in SNOW|FLANK for px in samples(road,(x,y)))>=46}
            space=(floor|road_cells|summit|flank)-seal
            require(sum(px in {(170,174,171),(170,168,161)} for px in samples(road,DOOR))>=48 and
                    sum(px==(223,222,211) for px in samples(road,PORCH))>=48,"Glaseado facade or front path shifted")
            for start,goal in [*zip([ANCHOR,UPPER_STAND,START_STAND,*FLAGS],[PORCH,START_STAND,*FLAGS,FINISH]),
                                (FINISH,GRUSHA_STAND)]:
                plan.update(path(start,goal,space))
            check=connected(plan-seal,ANCHOR)
            require(all(tuple(row["anchor"]) not in check for row in extension[0]["sectors"]),
                    "A closed Glaseado cave would become accessible")
            ids["lobby"]=put(DOOR,"Glaseado gym entrance",[evt_warp(ROOM,LAND,8,
                f"PaldeaGlaseado.gate?(@event_id,get_character(0),:door,{PORCH[0]},{PORCH[1]})")])
            require(UPPER_STAND not in check,"A low path would cross the painted lodge")
            ids["upper_lobby"]=put(UPPER_NPC,"Glaseado upper trail door",[evt_warp(ROOM,LOBBY_UP_STAND,8,
                f"PaldeaGlaseado.gate?(@event_id,get_character(0),:lobby_high,{UPPER_STAND[0]},{UPPER_STAND[1]})")])
            ids["start"]=put(START,"Start Snow Slope Run",[event_page(
                script=f"PaldeaGlaseado.step(@event_id,get_character(0),:start,{START_STAND[0]},{START_STAND[1]})",
                sprite="PaldeaQAAlfornadaCoach")])
            ids["leader"]=put(GRUSHA,"Grusha at the snow court",[event_page(
                script=f"PaldeaGlaseado.step(@event_id,get_character(0),:leader,{GRUSHA_STAND[0]},{GRUSHA_STAND[1]})",
                sprite="trainer_PALDEA_QA_GRUSHA")])
            for i,(x,y) in enumerate([*FLAGS,FINISH],1):
                role=str(i) if i<=len(FLAGS) else ":finish"
                label=f"Snow Slope checkpoint {i}" if i<=len(FLAGS) else "Finish Snow Slope Run"
                marker=event_page(script=f"PaldeaGlaseado.step(@event_id,get_character(0),{role},{x},{y})",
                                  sprite="PaldeaQAGlaseadoGate" if i<=len(FLAGS) else "PaldeaQAGlaseadoFinish")
                marker.attrs["@trigger"]=1  # touch by the actual player, not by an unrelated NPC
                marker.attrs["@through"]=True
                ids[f"flag{i}" if i<=len(FLAGS) else "finish"]=put((x,y),label,[marker])
        else:
            certified={(x,y) for x in range(12,18) for y in range(8,19)
                       if sum(z in HALL_PALETTE for z in samples(hall,(x,y)))>=32}
            require(sum(x==(164,166,151) for x in samples(hall,EXIT))>=42,"Glaseado hall entrance art does not match")
            plan.update(path(LAND,DESK,(floor|certified)-{EXIT,CLERK,LOBBY_UP}))
            plan.update(path(LAND,LOBBY_UP_STAND,(floor|certified)-{EXIT,CLERK,LOBBY_UP}))
            ids["upper_exit"]=put(LOBBY_UP,"Glaseado reception upper exit",[evt_warp(MT,UPPER_STAND,8,
                 f"PaldeaGlaseado.gate?(@event_id,get_character(0),:upper,{LOBBY_UP_STAND[0]},{LOBBY_UP_STAND[1]})")])
            ids["exit"]=put(EXIT,"Glaseado gym return",[evt_warp(MT,PORCH,2,
                f"PaldeaGlaseado.gate?(@event_id,get_character(0),:exit,{LAND[0]},{LAND[1]})")])
            ids["clerk"]=put(CLERK,"Glaseado gym reception",[event_page(
                script=f"PaldeaGlaseado.step(@event_id,get_character(0),:clerk,{DESK[0]},{DESK[1]})",
                sprite="PaldeaQAMedaliHost")])
        additions=plan-floor
        counts[world]=len(additions)
        for x,y in additions:
            i=x+y*w
            require(cells[i]==384 and cells[i+w*h]==cells[i+2*w*h]==0,"A path attempts to overwrite another tile layer")
            cells[i]=385
        m.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(cells))+
                                  struct.pack(f"<{len(cells)}H",*cells))
        raw=serialize(m,EVENT_CLASSES)
        obj,_,after=read_cells(raw)
        require(obj==m and {i for i,(a,b) in enumerate(zip(before,after)) if a!=b}==
                {x+y*w for x,y in additions},"Glaseado modified terrain outside the signed path")
        data[rel]=raw
    shutil.copytree(base,out)
    for name,raw in data.items():(out/name).write_bytes(raw)
    sprites(out)
    runtime=child(out,"paldea-opening-starter.rb")
    code=(ROOT/"qa/paldea_campaign/paldea_glaseado_grusha.rb").read_text(encoding="utf-8")
    runtime.write_text(runtime.read_text(encoding="utf-8")+"\n"+code,encoding="utf-8")
    subprocess.run(["ruby","-c",str(runtime)],check=True)
    require(all(f.read_bytes()==(out/"Data"/f.name).read_bytes() for f in (base/"Data").iterdir()
                if f"Data/{f.name}" not in data),"Unrelated native map data changed")
    (out/"glaseado-grusha-receipt.json").write_text(json.dumps({
        "mapids":[MT,ROOM],"events":ids,"certified_new_tiles":counts,"flags":FLAGS,"finish":FINISH,
        "adaptation":"signed lodge connects the two terrain heights; 90-second 2D slalom, not native ride physics",
        "original_team_and_typed_ace":True,"reward":"MT124","intercity_warps":0,
        "native_gameplay_tested":False,"campaign_installed":False,
    },indent=2)+"\n",encoding="utf-8")
    print("PALDEA_APPROVED_GLASEADO_GRUSHA_STATIC_OK",len(ids),sum(counts.values()))


def sprites(out):
    for key,col in [("PaldeaQAGlaseadoGate","#417bc0"),("PaldeaQAGlaseadoFinish","#a966c4"),
                    ("trainer_PALDEA_QA_GRUSHA","#8ba3bc")]:
        frame=Image.new("RGBA",(28,36))
        d=ImageDraw.Draw(frame)
        if "GRUSHA" in key:
            d.rounded_rectangle((5,15,23,30),3,fill="#3c6496",outline="#3c334f")
            d.ellipse((4,1,24,21),fill=col,outline="#446994")
            d.ellipse((9,9,21,21),fill="#d9ada0")
            d.point((14,12),fill="#25343c");d.point((19,12),fill="#25343c")
            d.rectangle((7,29,12,35),fill="#392e42");d.rectangle((16,29,21,35),fill="#392e42")
            d.rectangle((8,17,23,21),fill="#d4a04f")
        else:
            d.rectangle((12,4,14,31),fill="#43596a")
            d.polygon([(14,4),(27,8),(14,12)],fill=col,outline="#dddbee")
        sheet=Image.new("RGBA",(112,144))
        for i in range(4):
            for j in range(4):sheet.paste(frame,(i*28,j*36))
        dest=out/"Graphics/Characters"/(key+".png")
        require(not dest.exists(),"Glaseado sprite already exists")
        sheet.save(dest)
        if key.startswith("trainer_"):
            dest=out/"Graphics/Trainers"/(key.removeprefix("trainer_")+".png")
            require(not dest.exists(),"Glaseado trainer already exists")
            frame.resize((112,144),Image.Resampling.NEAREST).save(dest)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("base","archive","out"):p.add_argument("--"+k,type=Path,required=True)
    stage(**vars(p.parse_args()))
