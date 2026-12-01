"""Standalone Windows QA assembly for the repository's Stage11 Sprout Tower 1F."""
from __future__ import annotations

import copy
import json
from pathlib import Path
import sys

from qa.unified_campaign import johto_violet_corridor as violet
from server.ruby_marshal import RubyData, RubyObject, loads, text

SYMBOL = "JOHTO_SPROUT_TOWER"
INSIDE_GRAPHIC = "Graphics/Tilesets/Inside.png"
OUTSIDE, THRESHOLD = (37,17), (37,16)
ENTRY, WAYPOINT, EXIT = (9,12), (9,6), (9,13)


def room_slot(occupied):
    for i in range(800,1000):
        if i not in occupied:
            return i
    raise ValueError("Sem MapID descartável para a Torre Sprout.")


def room_blueprint(project):
    spec=json.loads((project/"data/regions/johto-stage11-violet.json").read_text("utf8"))
    sys.path.insert(0,str(project/"scripts"/"regions"))
    try:
        from build_johto_violet_stage11 import (passage_grid, room_grid,
                                               table_values, validate_contract)
    finally:
        sys.path.pop(0)
    validate_contract(spec)
    row=[r for r in spec["interiors"] if r["symbol"]==SYMBOL]
    violet.require(len(row)==1 and row[0]["kind"]=="tower" and
                   (row[0]["width"],row[0]["height"])==(20,16),
                   "A planta própria Stage11 da Torre Sprout 1F mudou.")
    authored=[w for w in spec["warps"] if w["key"] in
              ("JH_VIOLET_TOWN_TO_TOWER","JH_TOWER_TO_VIOLET")]
    violet.require(len(authored)==2 and
                   (tuple(authored[0]["arrival"]),(authored[1]["x"],authored[1]["y"]))==(ENTRY,EXIT),
                   "A porta interna da planta Stage11 mudou.")
    return room_grid,passage_grid,table_values


def stage(payload, infos, home, city, room_id, connection, event_tools, project):
    require=violet.require
    classes, page, _, ruby, serialize, _ = event_tools
    def rel(mid):
        return f"Data/Map{mid:03d}.rxdata"
    require(type(room_id) is int and 800<=room_id<=999 and room_id not in infos and
            rel(room_id) not in payload and connection["tower"]==[city,*THRESHOLD],
            "Slot descartável ou soleira exterior inválida.")
    tiles=loads(payload["Data/Tilesets.rxdata"])
    template=loads(payload[rel(home)])
    tid=template.attrs.get("@tileset_id")
    require(template.name=="RPG::Map" and type(tid) is int and
            0<tid<len(tiles) and text(tiles[tid].attrs.get("@tileset_name",b""))=="Inside",
            "A Torre precisa do tileset Inside nativo já usado na Casa de New Bark.")
    build,passage,unpack=room_blueprint(project)
    table=tiles[tid].attrs.get("@passages")
    require(isinstance(table,RubyData) and table.name=="Table","Tabela Inside inválida.")
    _,flags=unpack(table.data,dimension=1)
    room=copy.deepcopy(template)
    room.attrs.update({"@width":20,"@height":16,"@events":{},"@encounter_list":[],
                       "@autoplay_bgm":False,"@autoplay_bgs":False,
                       "@data":RubyData("Table",build("tower",flags,20,16))})
    for f in ("@bgm","@bgs"):
        if isinstance(song:=room.attrs.get(f),RubyObject):
            song.attrs["@name"]=b""
    _,connected=passage(room,tiles)
    reachable=connected((ENTRY,WAYPOINT,EXIT))
    require(type(reachable) is int and reachable>=100,"A porta/centro interno não são acessíveis.")
    original=loads(payload[rel(city)])
    outer=copy.deepcopy(original)
    require(len(outer.attrs["@events"])==2 and
            all((e.attrs["@x"],e.attrs["@y"]) not in (THRESHOLD,OUTSIDE)
                for e in outer.attrs["@events"].values()),"A porta exterior já contém evento.")
    doors=[]
    for world,src,start,dst,arrive,face,key in (
        (outer,city,THRESHOLD,room_id,ENTRY,8,"JH_VIOLET_ENTER_SPROUT_1F_QA"),
        (room,room_id,EXIT,city,OUTSIDE,2,"JH_SPROUT_1F_RETURN_VIOLET_QA"),
    ):
        events=world.attrs["@events"]
        eid=max(events.keys(),default=0)+1
        p=page(warp=(dst,*arrive),touch=True)
        p.attrs["@list"][0].attrs["@parameters"][4]=face
        events[eid]=ruby("RPG::Event",id=eid,name=key.encode("ascii"),x=start[0],y=start[1],pages=[p])
        doors.append({"source":src,"event":eid,"threshold":list(start),"destination":dst,"arrival":list(arrive)})
    for world,mid in ((outer,city),(room,room_id)):
        encoded=serialize(world,classes)
        require(loads(encoded)==world,"Marshal não preservou as portas/eventos.")
        payload[rel(mid)]=encoded
    require({**outer.attrs,"@events":{}}=={**original.attrs,"@events":{}} and
            all(outer.attrs["@events"][i]==e for i,e in original.attrs["@events"].items()),
            "A porta da Torre alterou o exterior ou as portas de Violet já testadas.")
    row=copy.deepcopy(infos[home])
    require(row.name=="RPG::MapInfo","Não é uma entrada de índice RMXP.")
    row.attrs.update({"@name":b"Sprout Tower 1F - QA", "@parent_id":city,
                      "@order":1+max(int(x.attrs.get("@order",0)) for x in infos.values())})
    infos[room_id]=row
    payload["Data/MapInfos.rxdata"]=serialize(infos)
    return {"outside":[city,*OUTSIDE], "inside":[room_id,*WAYPOINT], "doors":doors,
            "author_layout":"Stage11 tower","static_reachable_tiles":reachable}
