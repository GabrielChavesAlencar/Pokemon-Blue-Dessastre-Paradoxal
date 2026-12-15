"""Program Medali using four approved sectors, signed walking surfaces and owned event pages."""
import argparse,json,shutil,struct,subprocess
from collections import deque
from pathlib import Path

from compose_approved_opening_transfers import read_cells
from build_johto_events import EVENT_CLASSES,event_page
from mount_approved_cabo_poco_path import ROOT
from mount_approved_gym_towns import crop,RECEPTION
from mount_approved_player_home import connected
from paldea_cabo_poco import RubyData,serialize
from stage_approved_artazon_road import samples
from stage_approved_cove_descent import actor
from stage_approved_farewell_gate import command
from stage_approved_opening_art import child,require
from PIL import Image,ImageDraw

MID=8009
CITY="exteriores/09-medali/mapa.png"
HALL="interiores/13-paldea-13-recepcao-medali/mapa.png"
RESTAURANT="interiores/17-paldea-17-treasure-eatery/restaurante.png"
ARENA="interiores/17-paldea-17-treasure-eatery/arena.png"
SRC=(29,46)
CITY_PALETTE={(201,173,129),(226,214,178),(213,191,147),(139,187,120),(129,193,120),
              (148,185,130),(129,195,110),(129,126,101)}
HALL_PALETTE=RECEPTION[1]|{(164,166,151),(124,138,130),(201,207,189),(200,210,197)}
FLOOR={(107,90,73),(103,94,83),(142,125,104)}
COURT={(88,124,82),(189,141,87),(85,118,79),(96,133,87),(91,128,83)}
OUTSIDE={
    "santiago":((34,33),(35,33),"Santiago the student","trainer_PALDEA_QA_MEDALI_STUDENT"),
    "gisela":((31,34),(31,35),"Gisela the student","trainer_PALDEA_QA_MEDALI_STUDENT"),
    "adara":((40,33),(40,34),"Adara the student","trainer_PALDEA_QA_MEDALI_STUDENT"),
    "bird":((37,30),(38,30),"Squawkabilly clue","PaldeaQAMedaliBird"),
    "stairs":((37,31),(36,31),"Stairs clue",None),
    "stand":((42,35),(42,34),"Ice cream stand clue",None),
}
FRONTS={
    "street_gym":((29,40),(29,41),"Medali gym door"),
    "street_eatery":((43,32),(43,33),"Treasure Eatery entrance"),
}

def neighbours(p):
    x,y=p
    return ((x,y+1),(x+1,y),(x,y-1),(x-1,y))


def path(start,target,area):
    if start not in area or target not in area:
        raise ValueError(f"Endpoint outside signed geometry: {start},{target}")
    back={start:None}
    pending=deque([start])
    while pending:
        pos=pending.popleft()
        if pos==target:
            track=set()
            while pos is not None:
                track.add(pos)
                pos=back[pos]
            return track
        for nxt in neighbours(pos):
            if nxt in area and nxt not in back:
                back[nxt]=pos
                pending.append(nxt)
    raise ValueError(f"No route within the approved paint from {start} to {target}")


def actors(out):
    for ident,badge,shirt in [
      ("trainer_PALDEA_QA_MEDALI_STUDENT","#75513b","#637aad"),
      ("trainer_PALDEA_QA_LARRY","#19171f","#3c494a"),
      ("PaldeaQAMedaliHost","#5c4736","#e8e1cd"),
      ("PaldeaQAMedaliBird","#617fa9","#3c648c"),
    ]:
        p=Image.new("RGBA",(28,36))
        d=ImageDraw.Draw(p)
        d.rounded_rectangle((6,15,22,29),3,fill=shirt,outline="#333440")
        d.ellipse((7,2,21,21),fill=badge,outline="#493e40")
        d.rectangle((9,9,19,19),fill="#c99169" if not ident.endswith("Bird") else "#afced8")
        d.point((11,12),fill="#252634")
        d.point((17,12),fill="#252634")
        d.rectangle((8,28,12,35),fill="#333f4f")
        d.rectangle((16,28,20,35),fill="#333f4f")
        if ident.endswith("LARRY"):
            d.polygon([(13,21),(17,21),(15,28)],fill="#87977a")
        sheet=Image.new("RGBA",(112,144))
        for i in range(4):
            for j in range(4):sheet.paste(p,(i*28,j*36))
        target=out/"Graphics/Characters"/(ident+".png")
        require(not target.exists(),"Shared actor graphic unexpectedly exists")
        sheet.save(target)
        if ident.startswith("trainer_"):
            target=out/"Graphics/Trainers"/(ident.removeprefix("trainer_")+".png")
            require(not target.exists(),"Shared trainer portrait unexpectedly exists")
            p.resize((112,144),Image.Resampling.NEAREST).save(target)

def stage(base,archive,out):
    base,archive=(v.resolve(strict=True) for v in (base,archive))
    require(not out.exists() and not out.resolve().is_relative_to(base),"Need fresh Medali build")
    rep=json.loads(child(base,"provincial-caves-and-eatery-receipt.json").read_bytes())
    sectors={s["file"]:s for r in rep["maps"] if r["mapid"]==MID for s in r["sectors"]}
    require(not rep["campaign_installed"] and set(sectors)=={RESTAURANT,ARENA} and
            all(not s["portal_open"] for s in sectors.values()),"No verified sealed Eatery sectors")
    idx=json.loads(child(archive,"index.json").read_bytes())["maps"]
    rasters={}
    for key,dim in [(CITY,(57,58)),(HALL,(34,20)),(RESTAURANT,(43,27)),(ARENA,(43,27))]:
        img,md=crop(archive,idx,key)
        require(tuple(md["tiles"])==dim and (key not in sectors or md["sha256"]==sectors[key]["sha256"]),
                "Medali sheet identity or original grid changed")
        rasters[key]=img.convert("RGB")
    city,hall,rest,arena=[rasters[k] for k in (CITY,HALL,RESTAURANT,ARENA)]
    def off(k,pos):
        a,b=sectors[k]["offset"]
        return (a+pos[0],b+pos[1])
    def room(x,y):return (x+63,y+2)
    local_room=room(16,18)
    local_rest=off(RESTAURANT,(13,25))
    local_arena=off(ARENA,(35,18))
    warp_rows={
       "street_gym":(*FRONTS["street_gym"],local_room,8),
       "street_eatery":(*FRONTS["street_eatery"],local_rest,8),
       "gym_exit":(room(16,19),local_room,"Exit Medali reception",FRONTS["street_gym"][1],2),
       "eatery_exit":(off(RESTAURANT,(13,26)),local_rest,"Exit Treasure Eatery",FRONTS["street_eatery"][1],2),
       "court_enter":(off(RESTAURANT,(17,15)),off(RESTAURANT,(16,15)),"Waiter escorts to Larry",local_arena,8),
       "court_exit":(off(ARENA,(35,19)),local_arena,"Return to Treasure Eatery",off(RESTAURANT,(16,15)),2),
    }
    actions={
        **OUTSIDE,
        "register":(room(16,7),room(16,8),"Medali gym reception","PaldeaQAMedaliHost"),
        "menu":(off(RESTAURANT,(14,12)),off(RESTAURANT,(15,12)),"Waiter at Treasure Eatery","PaldeaQAMedaliHost"),
        "guest":(off(RESTAURANT,(12,16)),off(RESTAURANT,(13,16)),"Office worker at Treasure Eatery","trainer_PALDEA_QA_LARRY"),
        "larry":(off(ARENA,(33,14)),off(ARENA,(33,15)),"Larry in the Treasure Eatery court","trainer_PALDEA_QA_LARRY"),
    }
    require(all(pos in neighbours(stand) for pos,stand,*_ in (*warp_rows.values(),*actions.values())),
            "A new witness is not beside the legal interaction tile")
    rel=f"Data/Map{MID}.rxdata"
    raw=child(base,rel).read_bytes()
    m,(w,h),cells=read_cells(raw)
    old,_,prior=read_cells(raw)
    events=m.attrs["@events"]
    blocked={(e.attrs["@x"],e.attrs["@y"]) for e in events.values()}
    floor={(i%w,i//w) for i,c in enumerate(cells[:w*h]) if c==385}
    new_actors={row[0] for row in (*warp_rows.values(),*actions.values())}
    require(len(new_actors)==16 and not blocked&new_actors and not m.attrs["@encounter_list"],
            "Medali overlaps existing map events or encounter data")
    floor_free=floor-new_actors-blocked
    candidates={(x,y) for x in range(22,46) for y in range(25,47)
        if sum(c in CITY_PALETTE for c in samples(city,(x,y)))>=45}
    require(sum(c in {(118,138,112),(120,120,128),(248,232,192),(176,216,248),(120,176,216)}
                   for c in samples(city,(29,40)))>=31 and
            sum(c in {(144,192,208),(120,120,128),(216,200,168),(112,160,184),(88,136,160),(72,120,144)}
                   for c in samples(city,(43,32)))>=50 and
            sum(c in CITY_PALETTE|{(118,138,112)} for c in samples(city,(43,33)))>=45,
            "Door graphics no longer support the claimed transfers")
    candidates.add((43,33))
    city_paths=set()
    for stand in [r[1] for r in (*OUTSIDE.values(),*FRONTS.values())]:
        city_paths.update(path(SRC,stand,(floor_free|candidates)-new_actors-blocked))
    reception={room(x,y) for y in range(8,19) for x in range(15,18)
               if sum(c in HALL_PALETTE for c in samples(hall,(x,y)))>=32}
    require(sum(c==(164,166,151) for c in samples(hall,(16,19)))>=42 and
            sum(c==(142,125,104) for c in samples(rest,(13,25)))>=50 and
            sum(c in COURT for c in samples(arena,(35,19)))>=45,"Interior portal is not visually signed")
    rest_area={off(RESTAURANT,(x,y)) for x in range(13,18) for y in range(12,26)
               if sum(c in FLOOR for c in samples(rest,(x,y)))>=48}
    court_area={off(ARENA,(x,y)) for x in range(30,36) for y in range(14,19)
                if sum(c in COURT for c in samples(arena,(x,y)))>=42}
    stages=[(local_room,reception,[actions["register"][1]]),
            (local_rest,rest_area,[actions["menu"][1],actions["guest"][1],warp_rows["court_enter"][1]]),
            (local_arena,court_area,[actions["larry"][1]])]
    plan=floor|city_paths
    for start,area,targets in stages:
        for p in targets:
            plan.update(path(start,p,(floor_free|area)-new_actors-blocked))
    graph=plan-new_actors-blocked
    group_anchors=[SRC,local_room,local_rest,local_arena]
    require(all(len(connected(graph,origin)&set(group_anchors))==1 for origin in group_anchors),
            "A sealed room lacks isolation from the other native sectors")
    extras=plan-floor
    for x,y in extras:
        n=x+y*w
        require(cells[n]==384 and cells[n+w*h]==cells[n+2*w*h]==0,"A collision addition overlaps a non-donor tile")
        cells[n]=385
    ids={}
    for key,(pos,stand,name,to,face) in warp_rows.items():
        op=event_page(warp=(MID,*to))
        op.attrs["@list"]=[command(*row) for row in [
            (111,0,[12,f"PaldeaMedali.warp?(@event_id,get_character(0),:{key},{stand[0]},{stand[1]})".encode()]),
            (201,1,[0,MID,*to,face,0]),(412,0,[]),(0,0,[])]]
        ids[key]=actor(events,pos,f"Paldea: {name} [QA]".encode(),[op])
    for key,(pos,stand,name,sprite) in actions.items():
        args={"script":f"PaldeaMedali.act(@event_id,get_character(0),:{key},{stand[0]},{stand[1]})"}
        if sprite:args["sprite"]=sprite
        ids[key]=actor(events,pos,f"Paldea: {name} [QA]".encode(),[event_page(**args)])
    m.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(cells))+
                             struct.pack(f"<{len(cells)}H",*cells))
    blob=serialize(m,EVENT_CLASSES)
    check,_,now=read_cells(blob)
    require(check==m and all(events[i]==v for i,v in old.attrs["@events"].items()) and
            {i for i,(a,b) in enumerate(zip(prior,now)) if a!=b}=={x+y*w for x,y in extras},
            "Medali modified unrelated map or event data")
    shutil.copytree(base,out)
    (out/rel).write_bytes(blob)
    actors(out)
    script=child(out,"paldea-opening-starter.rb")
    loc=ROOT/"qa/paldea_campaign"
    combined="\n".join((loc/n).read_text(encoding="utf-8") for n in ["paldea_gym_battle_kit.rb","paldea_medali_larry.rb"])
    script.write_text(script.read_text(encoding="utf-8")+"\n"+combined,encoding="utf-8")
    subprocess.run(["ruby","-c",str(script)],check=True)
    require(all(f.read_bytes()==(out/"Data"/f.name).read_bytes() for f in (base/"Data").iterdir()
                if f"Data/{f.name}"!=rel),"Unrelated region data changed")
    (out/"medali-larry-receipt.json").write_text(json.dumps({
        "mapid":MID,"owned_events":ids,"new_certified_tiles":len(extras),
        "optional_clue_battles":3,"answer_required":True,"badge":"region only",
        "machine":"MT025/Facade","source":"https://www.youtube.com/watch?v=VOYSW13wk4g&t=798s",
        "intercity_warps":0,"native_gameplay_tested":False,"campaign_installed":False,
    },indent=2)+"\n",encoding="utf-8")
    print("PALDEA_APPROVED_MEDALI_LARRY_STATIC_OK",MID,len(ids),len(extras))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("base","archive","out"):p.add_argument("--"+k,type=Path,required=True)
    stage(**vars(p.parse_args()))
