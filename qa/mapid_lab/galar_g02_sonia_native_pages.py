"""Author the genuine Wedgehurst/Lab event pages into ephemeral RGSS maps.

These two maps are never installed here. The real stock Game.exe hook must
seal and mount the exact combined maps, roles, events, gate and Dex separately.
"""
import json
from pathlib import Path
import sys
from PIL import Image,ImageDraw
import galar_g02_wedgehurst_lab_stage as lab

KEYS=(("to_lab",7001,7241,(45,35),(45,36),8,(0,7024,14,16,8,0)),
      ("from_lab",7024,7242,(14,17),(14,16),2,(0,7001,45,36,2,0)))
SPRITE="trainer_BLUE_GALAR_SONIA_QA"
ACTOR_ID=7281
RULES=("RPG::Event","RPG::Event::Page","RPG::Event::Page::Condition",
       "RPG::Event::Page::Graphic","RPG::EventCommand","RPG::MoveCommand","RPG::MoveRoute")
def cmd(code,indent,*params):
    return lab.gon.obj("RPG::EventCommand",code=code,indent=indent,parameters=list(params))

def action(eid,x,y,name,commands,sprite=""):
    g=lab.gon
    graphic=g.obj("RPG::Event::Page::Graphic",tile_id=0,character_name=sprite.encode(),character_hue=0,
                  direction=2,pattern=0,opacity=255,blend_type=0)
    condition=g.obj("RPG::Event::Page::Condition",switch1_valid=False,switch2_valid=False,
       variable_valid=False,self_switch_valid=False,switch1_id=1,switch2_id=1,variable_id=1,variable_value=0,self_switch_ch=b"A")
    move=g.obj("RPG::MoveRoute",repeat=True,skippable=False,list=[g.obj("RPG::MoveCommand",code=0,parameters=[])])
    page=g.obj("RPG::Event::Page",trigger=0,condition=condition,graphic=graphic,move_type=0,
              move_speed=3,move_frequency=3,move_route=move,walk_anime=False,step_anime=False,
              direction_fix=bool(sprite),through=False,always_on_top=False,list=commands)
    return g.obj("RPG::Event",id=eid,name=name.encode(),x=x,y=y,pages=[page])

def authored_events():
    rows={7001:{},7024:{}}
    for key,mid,eid,cap,stand,face,dest in KEYS:
        script=("defined?(BlueGalarWedgehurstChapter) && BlueGalarWedgehurstChapter.active && "+
                "BlueGalarWedgehurstChapter.active.authorize_native_door!(:%s, self)"%key).encode()
        rows[mid][eid]=action(eid,*cap,"GALAR_G01I_"+key.upper(),
           [cmd(111,0,12,script),cmd(201,1,*dest),cmd(0,1),cmd(412,0),cmd(0,0)])
    witness=("c=defined?(BlueGalarWedgehurstChapter) && BlueGalarWedgehurstChapter.active; "+
             "r=c && c.sonia!(self); if r==:registered; "+
             "pbMessage('Pronto! Esta Pokédex registra os Pokémon que vivem em Galar.'.dup); "+
             "elsif r==:already_registered; pbMessage('Sua Pokédex de Galar já está pronta.'.dup); end").encode()
    rows[7024][ACTOR_ID]=action(ACTOR_ID,15,8,"GALAR_G01I_SONIA",[cmd(355,0,witness),cmd(0,0)],SPRITE)
    return rows

def standin_sprite():
    # Original tiny QA silhouette; no external game sprite, no final art selection.
    image=Image.new("RGBA",(128,128))
    outline="#302f3c"
    for axis in range(4):
      for pattern in range(4):
        p=Image.new("RGBA",(16,16));d=ImageDraw.Draw(p);drift=(-1,0,1,0)[pattern]
        d.rectangle((4,1,11,9),fill=outline)
        d.rectangle((5,1,10,8),fill="#cc673b")
        d.rectangle((4,3,11,6),fill="#df8a4e")
        if axis!=3:
          d.rectangle((5,4,10,7),fill="#ffcfaa")
          if axis in (0,1): d.point((5,5),fill=outline)
          if axis in (0,2): d.point((10,5),fill=outline)
          d.line((7,2,6,4),fill="#c9653d")
        else:
          d.rectangle((8,7,11,10),fill="#cd6739")
        d.rectangle((5,8,10,12),fill=outline)
        d.rectangle((6,9,9,12),fill="#735b70")
        d.rectangle((6,8,9,9),fill="#dfcadc")
        d.rectangle((5,13+max(0,drift),7,14+max(0,drift)),fill=outline)
        d.rectangle((8,13+max(0,-drift),10,14+max(0,-drift)),fill=outline)
        image.alpha_composite(p.resize((32,32),Image.Resampling.NEAREST),(pattern*32,axis*32))
    return image

def mount_only_pages(raw,events):
    data=lab.gon.loads(raw)
    before=dict(data.attrs)
    lab.need(data.name=="RPG::Map" and not (data.attrs["@events"].keys() & events.keys()),
       "map type or event ID collision")
    data.attrs["@events"]={**before["@events"],**events}
    out=lab.gon.serialize(data,extra_classes=RULES)
    after=lab.gon.loads(out)
    lab.need(after.attrs["@events"]==data.attrs["@events"] and
       {k:v for k,v in after.attrs.items() if k!="@events"}=={k:v for k,v in before.items() if k!="@events"},
       "page mounting modified an unrelated map field")
    return out

def stage(art,inside,archive,out):
    lab.need(not out.exists() and out.parent.is_dir() and not out.resolve().is_relative_to(lab.gon.ROOT),"need fresh Actions scratch")
    out.mkdir();town_stage=out/"opening";lab_stage=out/"laboratory"
    lab.town.stage(art,archive,town_stage)
    lab.stage(art,inside,archive,lab_stage)
    pins={7001:town_stage/"Data/Map7001.rxdata",7024:lab_stage/"Data/Map7024.rxdata"}
    rows=authored_events()
    lb=json.loads((lab_stage/"fixture-input.json").read_text())
    tv=json.loads((town_stage/"fixture-input.json").read_text())
    masks={7001:tv["masks"][2],7024:lb["lab_masks"]}
    dry={tuple(c) for c in lb["lab_dry"]}
    lab.need((15,8) in dry and (15,9) in dry,"Sonia actor or approach buried by decoration")
    for _,mid,eid,cap,stand,face,destination in KEYS:
        mx,my=cap
        sx,sy=stand
        lab.need(masks[mid][my][mx]==15 and masks[mid][sy][sx]!=(15),"door placement is not valid")
        ev=rows[mid][eid].attrs["@pages"][0]
        commands=ev.attrs["@list"]
        lab.need(ev.attrs["@trigger"]==0 and commands[1].attrs["@parameters"]==list(destination) and
                 commands[1].attrs["@indent"]==1 and commands[0].attrs["@code"]==111,
                 "stock local warp is not strictly behind the chapter condition")
    maps={mid:mount_only_pages(path.read_bytes(),rows[mid]) for mid,path in pins.items()}
    check=lab.gon.serialize(rows,extra_classes=RULES)
    lab.need(lab.gon.loads(check)==rows,"event packet marshal round trip differs")
    for mid,raw in maps.items():(out/f"Map{mid}.candidate.rxdata").write_bytes(raw)
    sprite=lab.visual.png(standin_sprite());(out/f"{SPRITE}.png").write_bytes(sprite)
    rep={"schema":"mapid-galar-g02-sonia-native-pages-v1","maps":[7001,7024],
         "map_preimage_sha256":{mid:lab.sha(pins[mid].read_bytes()) for mid in pins},
         "map_candidate_sha256":{mid:lab.sha(raw) for mid,raw in maps.items()},
         "event_packet_sha256":lab.sha(check),"surrogate_sprite_sha256":lab.sha(sprite),
         "event_ids":{"town":[7241],"lab":[7242,7281]},"native_game":False,
         "authenticated_runtime":False,"sprite_final":False,"installer":False}
    (out/"receipt.json").write_text(json.dumps(rep,indent=2)+"\n",encoding="utf-8")
    print("MAPID_GALAR_G02_SONIA_PAGES_AUTHORED_OK maps=2 real_page_format=3 sprite_final=false mounted=false")

if __name__=="__main__":
    if len(sys.argv)!=5:raise SystemExit("usage: sonia-pages EXTERIOR INTERIOR DONOR NEW_QA_SCRATCH")
    stage(*map(Path,sys.argv[1:]))
