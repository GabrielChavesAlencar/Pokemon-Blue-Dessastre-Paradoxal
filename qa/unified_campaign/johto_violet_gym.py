"""Violet gym geometry and compiled Falkner fixture for the disposable native route only."""
from __future__ import annotations

import copy
import json
from pathlib import Path
import sys

from qa.unified_campaign import johto_sprout_entry as sprout
from qa.unified_campaign import johto_violet_corridor as violet
from server.ruby_marshal import RubyData, RubyObject, loads, text

SYMBOL = "JOHTO_VIOLET_GYM"
THRESHOLD, OUTSIDE, ENTRY, EXIT = (32,30), (32,31), (9,12), (9,13)
LEADER, WAYPOINT = (10,5), (10,6)
SPRITE = "NPC_HGSS_Falkner"
SPRITE_PATH = f"Graphics/Characters/{SPRITE}.png"
SPRITE_SHA = "1066fb056af737b897aa3e8e3b73def15554286099175c8bf93d3da838a9133d"
TYPE, NAME, DONOR_TYPE = "BLUE_JOHTO_FALKNER", "Falkner", "BIRDKEEPER"
TEAMS = ((("PIDGEY",9),("PIDGEOTTO",11)),
         (("PIDGEY",11),("PIDGEOTTO",11),("HOOTHOOT",11),("SPEAROW",11)))
PBS_TYPES = "PBS/trainer_types_johto_falknerqa.txt"
PBS_TRAINERS = "PBS/trainers_johto_falknerqa.txt"
PBS_FILES = {PBS_TYPES,PBS_TRAINERS}
REQUIRE = violet.require


def stage11(project):
    spec=json.loads((project/"data/regions/johto-stage11-violet.json").read_text("utf8"))
    sys.path.insert(0,str(project/"scripts"/"regions"))
    try:
        from build_johto_violet_stage11 import (passage_grid, room_grid, table_values, validate_contract)
        from build_johto_routes_stage10 import learn_moves
        from pbs import read_blocks, catalogue
    finally:
        sys.path.pop(0)
    validate_contract(spec)
    row=[r for r in spec["interiors"] if r["symbol"]==SYMBOL]
    trainer=[r for r in spec["trainers"] if r["type"]==TYPE]
    npc=[r for r in spec["npcs"] if r["key"]=="JH_VIOLET_FALKNER"]
    REQUIRE(len(row)==len(trainer)==len(npc)==1 and row[0]["kind"]=="gym"
            and (row[0]["width"],row[0]["height"])==(20,16)
            and (trainer[0]["name"],trainer[0]["base_type"])==(NAME,DONOR_TYPE)
            and tuple(tuple(tuple(m) for m in trainer[0][k]) for k in ("normal","master"))==TEAMS
            and (npc[0]["source"],npc[0]["sprite"],npc[0]["x"],npc[0]["y"])==(SYMBOL,SPRITE,*LEADER),
            "Planta, sprite ou dados originais de Falkner mudaram.")
    return room_grid,passage_grid,table_values,learn_moves,read_blocks,catalogue


def pbs(game, tools):
    _,_,_,learn,blocks,known=tools
    folder=game/"PBS"
    species={n for team in TEAMS for n,_ in team}
    files=[*(folder.glob("trainer_types*.txt")),*(folder.glob("trainers*.txt")),
           folder/"pokemon.txt",folder/"moves.txt"]
    REQUIRE(all(p.is_file() and not p.is_symlink() for p in files),"PBS inconsistente para Falkner.")
    types=blocks(folder/"trainer_types.txt")
    REQUIRE(DONOR_TYPE in types and any(s.partition("=")[0].strip()=="Name" for s in types[DONOR_TYPE]),
            "Tipo nativo BIRDKEEPER incompleto.")
    REQUIRE(not any(TYPE in blocks(p) for p in folder.glob("trainer_types*.txt"))
            and not any(any(k.split(",")[0]==TYPE for k in blocks(p)) for p in folder.glob("trainers*.txt")),
            "Fixture de Falkner já existe, não sobrescrever.")
    bases=blocks(folder/"pokemon.txt",species)
    moves=known(game,"moves")
    REQUIRE(bases.keys()==species and bool(moves),"Espécies/moves nativos de Falkner não encontrados.")
    source={}
    for n,lines in bases.items():
        arr=[row.partition("=")[2].strip() for row in lines if row.partition("=")[0].strip()=="Moves"]
        REQUIRE(len(arr)==1,"Learnset indefinido: "+n)
        source[n]=arr[0]
    type_lines=[f"[{TYPE}]"]+["Name = Leader" if s.partition("=")[0].strip()=="Name" else s
                             for s in types[DONOR_TYPE]]
    trainers=[]
    for version, team in enumerate(TEAMS):
        trainers.append(f"[{TYPE},{NAME},{version}]")
        for name, level in team:
            learned=learn(source[name],moves,level)
            REQUIRE(bool(learned),"Sem golpes nativos no nível de Falkner.")
            trainers.extend((f"Pokemon = {name},{level}","    Moves = "+",".join(learned)))
        trainers.append("")
    return {PBS_TYPES:("\n".join(type_lines)+"\n").encode("utf8"),
            PBS_TRAINERS:("\n".join(trainers)+"\n").encode("utf8")}


def check_exterior(outer, tiles):
    clear=copy.deepcopy(outer); clear.attrs["@events"]={}
    ground=violet.Ground(clear,tiles)
    # The HGSS gym motif matches the package's gyms in Azalea, Goldenrod,
    # Ecruteak, Olivine, Cianwood, Mahogany, and Blackthorn. Stage11 pointed
    # the gym fixture at the purple academy instead. Neither tile is rewritten.
    REQUIRE(violet.tile_stack(ground,(31,30))==(2067,394)
            and violet.tile_stack(ground,THRESHOLD)==(396,)
            and violet.tile_stack(ground,(33,30))==(2069,394)
            and violet.tile_stack(ground,(43,30))==(394,)
            and violet.tile_stack(ground,(42,30))[0]==1666,
            "Fachada laranja do ginásio não é a revisão auditada.")
    stops={(e.attrs["@x"],e.attrs["@y"]) for e in outer.attrs["@events"].values()}
    REQUIRE(not {THRESHOLD,OUTSIDE}&stops and
            all(violet.distance(ground,a,b,stops|{THRESHOLD}) is not None
                for a,b in ((sprout.OUTSIDE,OUTSIDE),(OUTSIDE,THRESHOLD),(OUTSIDE,(58,38)),
                            ((57,38),sprout.OUTSIDE))),
            "Aproximação de Violet Ginásio bloqueada ou conflita com outro caminho.")


def stage(payload, infos, home, city, room_id, event_tools, project, game):
    classes,page,_,ruby,serialize,_=event_tools
    def rel(mid):return f"Data/Map{mid:03d}.rxdata"
    REQUIRE(type(room_id) is int and 800<=room_id<=999 and room_id not in infos and
            rel(room_id) not in payload,"Slot do Ginásio não descartável.")
    tiles=loads(payload["Data/Tilesets.rxdata"])
    outer=loads(payload[rel(city)])
    check_exterior(outer,tiles)
    precious=copy.deepcopy(outer)
    room=loads(payload[rel(home)])
    tid=room.attrs.get("@tileset_id")
    REQUIRE(type(tid) is int and 0<tid<len(tiles)
            and text(tiles[tid].attrs.get("@tileset_name",b""))=="Inside","Ginásio sem tileset Inside.")
    functions=stage11(project)
    build,passage,unpack=functions[:3]
    table=tiles[tid].attrs.get("@passages")
    REQUIRE(isinstance(table,RubyData) and table.name=="Table","Tabela Inside inválida.")
    _,flags=unpack(table.data,dimension=1)
    room.attrs.update({"@width":20,"@height":16,"@events":{},"@encounter_list":[],
                       "@autoplay_bgm":False,"@autoplay_bgs":False,
                       "@data":RubyData("Table",build("gym",flags,20,16))})
    for sound in ("@bgm","@bgs"):
        if isinstance(song:=room.attrs.get(sound),RubyObject):
            song.attrs["@name"]=b""
    _,connected=passage(room,tiles)
    reachable=connected((ENTRY,EXIT,LEADER,WAYPOINT))
    REQUIRE(reachable>=100,"Planta/posição do Falkner não acessível.")
    doors=[]
    for world,src,start,dst,arrive,face,key in (
        (outer,city,THRESHOLD,room_id,ENTRY,8,"JH_VIOLET_ENTER_GYM_QA"),
        (room,room_id,EXIT,city,OUTSIDE,2,"JH_GYM_RETURN_VIOLET_QA"),
    ):
        events=world.attrs["@events"]
        n=max(events.keys(),default=0)+1
        p=page(warp=(dst,*arrive),touch=True)
        p.attrs["@list"][0].attrs["@parameters"][4]=face
        events[n]=ruby("RPG::Event",id=n,name=key.encode("ascii"),x=start[0],y=start[1],pages=[p])
        doors.append({"source":src,"event":n,"threshold":list(start),
                      "destination":dst,"arrival":list(arrive)})
    n=2
    # The only game script on this disposable overlay is the existing
    # production Violet handler, byte-pinned in the hosted smoke harness.
    visual=page(script="BlueJohtoViolet.falkner",sprite=SPRITE)
    REQUIRE([(op.attrs["@code"],op.attrs["@parameters"]) for op in visual.attrs["@list"]]==
            [(355,[b"BlueJohtoViolet.falkner"]),(0,[])],"NPC QA não corresponde ao handler de Violet.")
    room.attrs["@events"][n]=ruby("RPG::Event",id=n,name=b"JH_FALKNER_NATIVE_ACTION_QA",
                                  x=LEADER[0],y=LEADER[1],pages=[visual])
    REQUIRE({**outer.attrs,"@events":{}}=={**precious.attrs,"@events":{}} and
            all(outer.attrs["@events"][k]==v for k,v in precious.attrs["@events"].items()),
            "As portas anteriores ou terreno de Violet mudaram.")
    for world,mid in ((outer,city),(room,room_id)):
        raw=serialize(world,classes)
        REQUIRE(loads(raw)==world,"Marshal perdeu a planta/eventos de Violet.")
        payload[rel(mid)]=raw
    row=copy.deepcopy(infos[home])
    row.attrs.update({"@name":b"Violet Gym - QA","@parent_id":city,
                      "@order":1+max(int(x.attrs.get("@order",0)) for x in infos.values())})
    infos[room_id]=row
    payload["Data/MapInfos.rxdata"]=serialize(infos)
    payload.update(pbs(game,functions))
    return {"outside":[city,*OUTSIDE],"inside":[room_id,*WAYPOINT],"doors":doors,
            "static_reachable_tiles":reachable}
