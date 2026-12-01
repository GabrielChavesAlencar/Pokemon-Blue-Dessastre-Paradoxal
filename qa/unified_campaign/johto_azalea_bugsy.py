"""Authored dry QA path based on HGSS topology; never an imported gym puzzle."""
from copy import deepcopy
from pathlib import Path
import re
import sys
from qa.unified_campaign import johto_native_overlay as o
from qa.unified_campaign import johto_route32_south_audit as g
from qa.unified_campaign import johto_well_rocket as r
from server.ruby_marshal import RubyData, RubyObject, loads, text

REQUIRE=o.REQUIRE
TYPE="BLUE_JOHTO_BUGSY"
TEAM=(("SCYTHER",17),("KAKUNA",15),("METAPOD",15))
HISTORIC_ID=21
SPRITE="NPC_HGSS_Bugsy"
FIELD=f"Graphics/Characters/{SPRITE}.png"
PORTRAIT="Graphics/Trainers/BUGCATCHER.png"
QA_PORTRAIT=f"Graphics/Trainers/{TYPE}.png"
ART={FIELD:"24558c02d8b1d921c88fee95cf8ffd20fb8d084d",
     PORTRAIT:"4c0184c096d7880702f2f558046ebd2ddc366a81",
     "Graphics/Tilesets/Inside.png":"a100dfb30a821539cb4d9b7c78aa7ff96044c327"}
TRAINER_TYPE="PBS/trainer_types_johto_bugsy_qa.txt"
TRAINER="PBS/trainers_johto_bugsy_qa.txt"
MAGIC_SCOPE="QA_ONLY_GEOMETRY_NOT_IMPORTED_HGSS_GYM"
ORIGINS={
    "files/fielddata/eventdata/zone_event/071_T23.json":"1edeaa19bc31b8565512211b654f846ae6b6eef3",
    "files/fielddata/eventdata/zone_event/132_T23GYM0101.json":"47eda18d571c3f1a4a09c0500f35be7220d0acaa",
    "files/fielddata/eventdata/zone_event/173_T23GYM0102.json":"f049fa949415431ad2d38c9d4288836476161086",
    "files/fielddata/script/scr_seq/scr_seq_0869_T23GYM0102.s":"7f3bb4d279daf31de580be3ee64de1191cbce724",
    "files/poketool/trainer/trainers.json":"f17aa25bfb0c04c7581cfaf3340858f7f465a369",
}
HGSS_URL="https://github.com/pret/pokeheartgold/blob/1bb969ba758933a0bc319bbf4017ea0a2ffda588/"
TOWN_START=(24,20)
FACADE,STREET=(27,28),(27,29)
LOBBY_ARRIVE,LOBBY_EXIT=(7,10),(7,11)
LOBBY_IN,LOBBY_RETURN=(7,3),(7,4)
ARENA_OUT,ARENA_ARRIVE=(9,37),(9,36)
BUGSY,STANCE=(9,5),(9,6)
LEGS=[15,7,30,31,7]


def path_plan(ids):
    _,a,l,gym=ids
    return [(a,1,FACADE,l,LOBBY_ARRIVE,8),
            (l,1,LOBBY_IN,gym,ARENA_ARRIVE,8),
            (gym,1,ARENA_OUT,l,LOBBY_RETURN,2),
            (l,2,LOBBY_EXIT,a,STREET,2)]


def mount(payload,infos,ids,tools):
    classes,page,_,ruby,marshal,_=tools
    sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"scripts/regions"))
    try:
        from build_johto_violet_stage11 import room_grid,table_values
    finally:
        sys.path.pop(0)
    _,a,l,gym=ids
    def rel(n): return f"Data/Map{n:03d}.rxdata"
    town=loads(payload[rel(a)])
    prior=dict(town.attrs)
    REQUIRE(town.attrs["@events"]=={} and l not in infos and gym not in infos and len(set(ids))==4,
            "Gym QA tem colisão, ou exterior não é a fonte original.")
    tiles=loads(payload[o.TILES])
    exterior=g.Ground(town,tiles)
    REQUIRE(tuple(g.tile_stack(exterior,xy) for xy in ((26,28),FACADE,(28,28),STREET))==
            ((2067,396),(396,),(2069,396),(396,)) and
            g.walk(exterior,TOWN_START).get(FACADE)==15,
            "A fachada laranja do Ginásio de Azalea ou sua aproximação mudou.")
    inside=26
    REQUIRE(text(tiles[inside].attrs.get("@tileset_name"))=="Inside","Tileset nativo Inside ausente.")
    _,flags=table_values(tiles[inside].attrs["@passages"].data,dimension=1)
    maps={a:town}
    for mid,h,name in ((l,16,b"Azalea Gym Lobby Lab"),(gym,40,b"Azalea Gym Arena Lab")):
        room=deepcopy(town)
        room.attrs.update({"@width":20,"@height":h,"@tileset_id":inside,"@events":{},"@encounter_list":[],
                           "@autoplay_bgm":False,"@autoplay_bgs":False,
                           "@data":RubyData("Table",room_grid("gym",flags,20,h))})
        for sound in ("@bgm","@bgs"):
            if isinstance(room.attrs.get(sound),RubyObject):
                room.attrs[sound].attrs["@name"]=b""
        maps[mid]=room
        row=deepcopy(infos[a]); row.attrs["@parent_id"]=a; row.attrs["@name"]=name
        infos[mid]=row
    directions=[(l,LOBBY_ARRIVE,LOBBY_IN),(gym,ARENA_ARRIVE,STANCE),
                (gym,STANCE,ARENA_OUT),(l,LOBBY_RETURN,LOBBY_EXIT)]
    REQUIRE([g.walk(g.Ground(maps[k],tiles),x,(BUGSY,) if k==gym else ()).get(y)
             for k,x,y in directions]==LEGS[1:],"Salas de proposta não preservam corredor seco.")
    for src,event,xy,dst,point,face in path_plan(ids):
        p=page(warp=(dst,*point),touch=True)
        p.attrs["@list"][0].attrs["@parameters"][4]=face
        maps[src].attrs["@events"][event]=ruby("RPG::Event",id=event,name=f"JH_GYM_QA_{src}_{event}".encode(),
                                               x=xy[0],y=xy[1],pages=[p])
    p=page(script="BlueJohtoAzalea.bugsy",sprite=SPRITE)
    maps[gym].attrs["@events"][2]=ruby("RPG::Event",id=2,name=b"JH_GYM_QA_BUGSY",
                                      x=BUGSY[0],y=BUGSY[1],pages=[p])
    proposed={rel(k):marshal(m,classes) for k,m in maps.items()}
    REQUIRE(all(loads(proposed[rel(k)])==m for k,m in maps.items()) and
            all(town.attrs[k]==v for k,v in prior.items() if k!="@events"),
            "Alteração fora dos eventos na Azalea doadora.")
    return proposed


def native_sources(game,git,rev):
    for rel,blob in {**ART,r.PBS_TYPE:r.PBS_TYPE_BLOB}.items():
        REQUIRE(git(game,"rev-parse",f"{rev}:{rel}")==blob,"Fonte nativa fora da revisão: "+rel)
        if rel in ART:
            REQUIRE(git(game,"hash-object","--no-filters",rel)==blob and
                    o.read(game,rel,limit=900_000).startswith(b"\x89PNG\r\n\x1a\n"),
                    "Arte regional não corresponde ao blob: "+rel)
    pbs=o.read(game,r.PBS_TYPE,limit=2_000_000).decode("utf-8-sig").replace("\r\n","\n")
    REQUIRE(re.findall(r"^\[BUGCATCHER\][ \t]*\n((?:[A-Za-z].*\n)+)",pbs,re.M)==
            ["Name = Bug Catcher\nGender = Male\nBaseMoney = 16\n"],"Tipo nativo de referência mudou.")
    return f"[{TYPE}]\nName = Leader\nGender = Male\nBaseMoney = 16\n".encode("ascii")


def trainer_pbs():
    return (f"[{TYPE},Bugsy,0]\nItems = SUPERPOTION\n"
            "Pokemon = SCYTHER,17\n    Item = SITRUSBERRY\n    AbilityIndex = 1\n"
            "    Moves = QUICKATTACK,LEER,UTURN,FOCUSENERGY\n"
            "Pokemon = KAKUNA,15\n    Moves = POISONSTING\n"
            "Pokemon = METAPOD,15\n    Moves = TACKLE\n").encode("ascii")


def compile_code(phase):
    return f'''  dates = ["trainer_types.dat","trainers.dat"]
  previous = dates.map {{ |name| load_data("Data/"+name) }}
  GameData::Species.load
  GameData::Item.load
  GameData::Move.load
  GameData::Ability.load
  File.binwrite("{phase}","BUGSY_TYPE_COMPILE")
  Compiler.send(:compile_trainer_types,"{TRAINER_TYPE}")
  types=load_data("Data/"+dates[0])
  raise "Bugsy type conflicts with stock" unless types.keys==[:{TYPE}] && (types.keys & previous[0].keys).empty?
  save_data(previous[0].merge(types),"Data/"+dates[0])
  GameData::TrainerType.load
  File.binwrite("{phase}","BUGSY_TEAM_COMPILE")
  Compiler.send(:compile_trainers,"{TRAINER}")
  trainers=load_data("Data/"+dates[1])
  row=trainers[[:{TYPE},"Bugsy",0]]
  want=[[:SCYTHER,17,:SITRUSBERRY,1,[:QUICKATTACK,:LEER,:UTURN,:FOCUSENERGY]],
        [:KAKUNA,15,nil,nil,[:POISONSTING]],[:METAPOD,15,nil,nil,[:TACKLE]]]
  raise "Bugsy source trainer not verified" unless row && trainers.length==1 &&
    (trainers.keys & previous[1].keys).empty? && row.items==[:SUPERPOTION] &&
    row.pokemon.map {{ |pk| pk.values_at(:species,:level,:item,:ability_index,:moves) }}==want
  save_data(previous[1].merge(trainers),"Data/"+dates[1])
  dates.zip(previous).each do |file,prior|
    restored=load_data("Data/"+file)
    raise "Unrelated trainer changed" unless restored.length==prior.length+1 &&
      prior.all? {{ |k,v| Marshal.dump(v)==Marshal.dump(restored.fetch(k)) }}
  end
  File.binwrite("{phase}","BUGSY_TEAM_READY")
'''
