"""Mount the approved 2D Victory Road sequence on approved Mesagoza and League sectors."""
import argparse,hashlib,json,shutil,struct,subprocess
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
from stage_approved_medali_larry import path
from stage_approved_opening_art import child,require
from stage_approved_mesagoza_staircase import PAVING

LEAGUE=8033
CITY=8002
ROAD="exteriores/03-mesagoza/mapa.png"
OUT="exteriores/33-liga-exterior-e-terraco/mapa.png"
INTER="interiores/18-entrevista-de-rika/mapa.png"
ARENA="interiores/19-arena-interna-elite-quatro/mapa.png"
CITY_SOURCE=(49,60)
CITY_EDGE=(12,0)
CITY_STEP=(12,1)
NEMONA=(50,51)
NEMONA_STEP=(50,52)
LEAGUE_ROAD=(27,38)
LEAGUE_EDGE=(27,39)
OPENING=(29,15)
OPENING_STEP=(29,16)
TERRACE=(46,11)
TERRACE_DOOR=(47,11)
TERRACE_STAND=(47,10)
CHAMP=(50,7)
CHAMP_STEP=(50,8)
CITY_PALETTE=PAVING|{(201,173,129),(226,214,178),(213,191,147),(193,171,133),(185,166,134)}
OUT_PALETTE={(186,161,126),(173,170,164),(191,186,177),(175,169,163),(119,126,119)}
INTER_PALETTE={(158,159,156),(137,150,145),(170,169,167),(192,191,189),(168,179,169)}
ARENA_PALETTE={(143,158,148),(207,218,208),(216,225,214),(187,207,194),(161,206,206),(145,167,165),
              (144,166,164),(141,203,207),(139,161,159),(121,140,137),(141,163,161),(114,133,130),(143,162,159)}
ROOF_PALETTE={(163,171,173),(186,188,185),(174,178,176),(211,218,214),(214,224,220),(143,157,158)}

def art_floor(art,box,palette,count):
    a,b,c,d=box
    return {(x,y) for x in range(a,b+1) for y in range(c,d+1)
            if sum(px in palette for px in samples(art,(x,y)))>=count}

def profile_sprite(out,role,hat,cloth):
    identity=f"PALDEA_QA_LEAGUE_{role.upper()}"
    frame=Image.new("RGBA",(28,36))
    d=ImageDraw.Draw(frame)
    d.rounded_rectangle((5,15,23,30),3,fill=cloth,outline="#31354e")
    d.ellipse((4,1,24,21),fill=hat,outline="#665584")
    d.ellipse((9,9,21,21),fill="#b8896b")
    d.rectangle((7,29,12,35),fill="#34364d");d.rectangle((16,29,21,35),fill="#34364d")
    d.point((14,12),fill="#302c36");d.point((19,12),fill="#302c36")
    d.polygon([(14,20),(17,20),(16,27)],fill="#b3a979")
    sheet=Image.new("RGBA",(112,144))
    for i in range(4):
        for j in range(4):sheet.paste(frame,(i*28,j*36))
    for f,image in [
        (out/"Graphics/Characters"/("trainer_"+identity+".png"),sheet),
        (out/"Graphics/Trainers"/(identity+".png"),frame.resize((112,144),Image.Resampling.NEAREST))]:
        require(not f.exists(),"Unrelated sprite or portrait already exists")
        image.save(f)

def gate(events,key,xy,stance,dst,where,d,label):
    w=event_page(warp=(dst,*where))
    x,y=stance
    expr=f"PaldeaVictoryRoad.gate?(@event_id,get_character(0),:{key},{x},{y})"
    w.attrs["@list"]=[command(*row) for row in [
        (111,0,[12,expr.encode()]),(201,1,[0,dst,*where,d,0]),(412,0,[]),(0,0,[])]]
    return actor(events,xy,f"Paldea: {label} [QA]".encode(),[w])

def play(events,key,xy,stance,label,look=None):
    x,y=stance
    args={"script":f"PaldeaVictoryRoad.action(@event_id,get_character(0),:{key},{x},{y})"}
    if look:args["sprite"]=look
    return actor(events,xy,f"Paldea: {label} [QA]".encode(),[event_page(**args)])

def stage(base,archive,out):
    base,archive=(p.resolve(strict=True) for p in (base,archive))
    require(not out.exists() and not out.resolve().is_relative_to(base),"Need fresh League output")
    manifest=json.loads(child(base,"league-caves-terrain-receipt.json").read_bytes())
    proof=next(r for r in manifest["maps"] if r["mapid"]==LEAGUE)
    sectors={r["file"]:r for r in proof["sectors"]}
    require(set(sectors)=={OUT,INTER,ARENA} and all(not r["portal_open"] for r in sectors.values())
            and not manifest["campaign_installed"],"Expected reviewed League source, not a release")
    idx=json.loads(child(archive,"index.json").read_bytes())["maps"]
    arts={}
    for key in [OUT,INTER,ARENA,ROAD]:
        im,meta=crop(archive,idx,key)
        require(key==ROAD or sectors[key]["sha256"]==meta["sha256"],"League art and collision mismatch")
        arts[key]=im.convert("RGB")
    off=lambda key,p:(p[0]+sectors[key]["offset"][0],p[1]+sectors[key]["offset"][1])
    interview=lambda x,y:off(INTER,(x,y))
    arena=lambda x,y:off(ARENA,(x,y))
    hall_in=interview(13,17)
    hall_out=interview(13,18)
    desk=interview(13,12)
    visitor=interview(13,13)
    inner_door=interview(13,3)
    inner_stand=interview(13,4)
    ring_in=arena(20,24)
    ring_out=arena(20,25)
    champ_door=arena(20,3)
    champ_stand=arena(20,4)
    elites={
       "rika":(arena(12,10),arena(12,11),"Elite Four Rika"),
       "poppy":(arena(15,10),arena(15,11),"Elite Four Poppy"),
       "larry":(arena(18,10),arena(18,11),"Elite Four Larry"),
       "hassel":(arena(21,10),arena(21,11),"Elite Four Hassel"),
    }
    require(sum(px in CITY_PALETTE for px in samples(arts[ROAD],CITY_EDGE))>=52 and
            sum(px in OUT_PALETTE for px in samples(arts[OUT],LEAGUE_EDGE))>=52 and
            sum(px==(64,95,120) for px in samples(arts[OUT],OPENING))>=45 and
            sum(px==(152,151,149) for px in samples(arts[INTER],(13,18)))>=50 and
            sum(px==(103,122,119) for px in samples(arts[ARENA],(20,25)))>=50,
            "A major League boundary is not the signed path/door artwork")
    outputs={}
    totals={}
    ids={}
    identity={}
    for mid in [CITY,LEAGUE]:
        rel=f"Data/Map{mid}.rxdata"
        raw=child(base,rel).read_bytes()
        identity[mid]={"before":hashlib.sha256(raw).hexdigest()}
        m,(w,h),cells=read_cells(raw)
        original,_,prior=read_cells(raw)
        events=m.attrs["@events"]
        occupied={(o.attrs["@x"],o.attrs["@y"]) for o in events.values()}
        floor={(i%w,i//w) for i,x in enumerate(cells[:w*h]) if x==385}
        require(not m.attrs["@encounter_list"],"The League cannot rewrite existing encounter lists")
        grown=floor.copy()
        if mid==CITY:
            require((w,h)==(100,89) and CITY_SOURCE in floor,"Mesagoza's opened native hub is absent")
            protected={(47,26),(48,26),(57,25),(57,26),(47,40),(48,40)}
            landmarks={CITY_EDGE,NEMONA}
            require(not occupied&landmarks and not protected&landmarks,"A different Mesagoza story actor owns that tile")
            # The separate provincial western gate at (0,50) is left alone.
            lane=art_floor(arts[ROAD],(10,48,1,60),CITY_PALETTE,42)
            circle=art_floor(arts[ROAD],(44,56,47,59),CITY_PALETTE,42)
            walk=(floor|lane|circle)-occupied-landmarks-protected
            grown.update(path(CITY_SOURCE,CITY_STEP,walk))
            grown.update(path(CITY_SOURCE,NEMONA_STEP,walk))
            require(not (grown-floor)&protected,"Starfall continuity would be affected")
            ids["city_road"]=gate(events,"city_road",CITY_EDGE,CITY_STEP,LEAGUE,LEAGUE_ROAD,8,LABEL_ROAD)
            ids["nemona"]=play(events,"nemona",NEMONA,NEMONA_STEP,"Nemona in Mesagoza final match","trainer_PALDEA_QA_LEAGUE_NEMONA")
        else:
            require((w,h)==tuple(proof["grid"]) and not events,"Prior League owners unexpectedly exist")
            stairs=[
                ("welcome",LEAGUE_EDGE,LEAGUE_ROAD,CITY,CITY_STEP,2,"Return to Mesagoza from the League"),
                ("desk_entry",OPENING,OPENING_STEP,LEAGUE,hall_in,8,"Pokemon League front door"),
                ("desk_exit",hall_out,hall_in,LEAGUE,OPENING_STEP,2,"Exit Rika interview room"),
                ("elite_entry",inner_door,inner_stand,LEAGUE,ring_in,8,"Door to the Elite Test"),
                ("elite_exit",ring_out,ring_in,LEAGUE,inner_stand,2,"Return to the interview hall"),
                ("terrace_entry",champ_door,champ_stand,LEAGUE,TERRACE,8,"Door to the Champion terrace"),
                ("terrace_exit",TERRACE_DOOR,TERRACE_STAND,LEAGUE,champ_stand,2,"Return from the Champion terrace"),
            ]
            persons={**elites,"interview":(desk,visitor,"Rika asks the Champion Assessment"),
                     "geeta":(CHAMP,CHAMP_STEP,"Top Champion Geeta")}
            props={row[1] for row in stairs}|{row[0] for row in persons.values()}
            hallway={off(INTER,p) for p in art_floor(arts[INTER],(5,18,4,17),INTER_PALETTE,40)}
            # Rika's physical interview sits in front of the drawn desk. Route
            # around the desk's sides to reach the separate upper floor door.
            floor_arena={off(ARENA,p) for p in art_floor(arts[ARENA],(6,34,4,24),ARENA_PALETTE,42)}
            tiles_at_terrace_gate={(114,157,157),(144,213,216),(134,156,154),(77,138,146),(88,109,112)}
            certified_gate=art_floor(arts[ARENA],(19,21,4,7),ARENA_PALETTE|tiles_at_terrace_gate,42)
            floor_arena.update(off(ARENA,p) for p in certified_gate)
            # The court outline is paint on the slab, not a wall. Its dark
            # pixels occupy enough of the southern centerline to fail the
            # general floor palette. Admit only the signed center crossing
            # aligned with both drawn doors, not the rest of that outline.
            court_crossing=(20,21)
            stripe=samples(arts[ARENA],court_crossing)
            require(all(stripe.count(colour)==count for colour,count in [
                       ((143,158,148),24),((88,109,112),16),
                       ((135,157,155),16),((117,137,134),8)]),
                    "The Elite Four court entry stripe does not match signed paint")
            floor_arena.add(off(ARENA,court_crossing))
            terrace=art_floor(arts[OUT],(45,55,4,12),ROOF_PALETTE,42)
            grounds=art_floor(arts[OUT],(17,40,16,38),OUT_PALETTE,42)
            tasks=[(LEAGUE_ROAD,grounds,[OPENING_STEP]),(hall_in,hallway,[visitor,inner_stand]),
                   (ring_in,floor_arena,[champ_stand,*[pose[1] for pose in elites.values()]]),
                   (TERRACE,terrace,[TERRACE_STAND,CHAMP_STEP])]
            for start,options,goals in tasks:
                for stop in goals:
                    grown.update(path(start,stop,(floor|options)-props))
            anchors={entry[0] for entry in tasks}
            require(all(len(connected(grown-props,origin)&anchors)==1 for origin in anchors),
                    "A League sector is reachable without its story-linked door")
            for key,xy,stand,dst,where,d,label in stairs:
                ids[key]=gate(events,key,xy,stand,dst,where,d,label)
            for key,(pos,stand,label) in persons.items():
                look="rika" if key=="interview" else key
                ids[key]=play(events,key,pos,stand,label,f"trainer_PALDEA_QA_LEAGUE_{look.upper()}")
        new=grown-floor
        totals[mid]=len(new)
        for x,y in new:
            i=x+y*w
            require(cells[i]==384 and cells[i+w*h]==cells[i+2*w*h]==0,"League path overlaps nonempty content")
            cells[i]=385
        m.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(cells))+
                             struct.pack(f"<{len(cells)}H",*cells))
        result=serialize(m,EVENT_CLASSES)
        check,_,after=read_cells(result)
        require(check==m and all(events[i]==e for i,e in original.attrs["@events"].items()) and
                {i for i,(x,y) in enumerate(zip(prior,after)) if x!=y}=={x+y*w for x,y in new},
                "Existing Mesagoza or League events were altered")
        outputs[rel]=result
        identity[mid]["after"]=hashlib.sha256(result).hexdigest()
    shutil.copytree(base,out)
    for p,raw in outputs.items():(out/p).write_bytes(raw)
    for role,hat,cloth in [("rika","#60917e","#4b5267"),("poppy","#c2a05a","#5b82a2"),
         ("larry","#1b1928","#585d6c"),("hassel","#a0a47b","#73955e"),
         ("geeta","#51466f","#273554"),("nemona","#284c4b","#a479be")]:
        profile_sprite(out,role,hat,cloth)
    root=ROOT/"qa/paldea_campaign"
    boot=child(out,"paldea-opening-starter.rb")
    scripts="\n".join((root/p).read_text(encoding="utf-8") for p in ("paldea_league_rosters.rb","paldea_league_victory.rb"))
    boot.write_text(boot.read_text(encoding="utf-8")+"\n"+scripts,encoding="utf-8")
    subprocess.run(["ruby","-c",str(boot)],check=True)
    require(all(p.read_bytes()==(out/"Data"/p.name).read_bytes() for p in (base/"Data").iterdir()
                if f"Data/{p.name}" not in outputs),"League altered unrelated native maps or tables")
    (out/"paldea-league-victory-receipt.json").write_text(json.dumps({
        "mapids":[CITY,LEAGUE],"events":ids,"new_tiles":totals,"sha256":identity,
        "nemona":{"tile":NEMONA,"stance":NEMONA_STEP,"label":"Paldea: Nemona in Mesagoza final match [QA]"},
        "required_gyms":8,"interview_questions":10,"owned_battles":6,
        "completion":"paldea.story.victory.nemona_final.v1","other_arc_keys_written":0,
        "native_gameplay_tested":False,"campaign_installed":False,
    },indent=2)+"\n",encoding="utf-8")
    print("PALDEA_APPROVED_LEAGUE_VICTORY_STATIC_OK",len(ids),sum(totals.values()))

LABEL_ROAD="Mesagoza trail to the Pokemon League"

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("base","archive","out"):p.add_argument("--"+k,type=Path,required=True)
    stage(**vars(p.parse_args()))
