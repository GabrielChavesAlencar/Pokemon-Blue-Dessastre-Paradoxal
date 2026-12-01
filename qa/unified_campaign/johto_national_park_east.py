"""Native Park/R36 west roundtrip with a temporary fail-closed two-tile road hold."""
from copy import deepcopy
import json
import re
import struct
import subprocess
import sys

from qa.unified_campaign import johto_national_park_south as south
from server.ruby_marshal import RubyData, RubyObject, loads, text

gold=south.gold
a=gold.a
REQUIRE=a.REQUIRE
R36=116
SPEC=(south.SPEC[1],(R36,"JOHTO_ROUTE_36","Route 36 West Regional QA",(76,27),
      "b660db0a9690970d8fb36c9f9c45ec366673d0123a861e5e47dd2941119874af",
      "c39d1417ecd1ef203511091b1c58abd1b8f7312a8b687bfa090f1c4eb664c987"))
SOURCE_ROW=None
CONNECTION_COUNT=0
ROOM="National Park East Gate Regional QA"
HOME=south.FOUNTAIN
PARK_DOOR,PARK_RETURN=(67,36),(66,36)
WEST_DOOR,WEST_ARRIVE,EAST_DOOR,EAST_ARRIVE=(1,7),(2,7),(10,7),(9,7)
ROUTE_DOOR,ROUTE_APRON=(17,9),(18,9)
HOLD=((36,8),(36,9))
FENCE=1019
CLOSE_FROM=((35,9),(35,8))
FAR=(61,8)
LEGS=[66,8,25,1,27,8,65]
STEPS=sum(LEGS)
HARNESS="Data/blue-johto-national-park-east.rb"
RUBY="qa/unified_campaign/JohtoNationalParkEastCheck.rb"
MODULE="JohtoNationalParkEastCheck"
STATUS="WINDOWS_REGIONAL_JOHTO_NATIONAL_PARK_EAST_R36_WEST_NATIVE_PASSED_NOT_RELEASE_APPROVED"
SCHEMA=21
PRIOR={"park_south_to_fountain":{"run":46703363736,"commit":"6deeb9fbdae239847e69c6cccaff95e6731ab13b"}}
PHASES=("PARK_EAST_WALK_FROM_FOUNTAIN","PARK_EAST_NATIVE_PORTARIA","ROUTE36_WEST_NATIVE_ENTRY",
        "ROUTE36_CLOSED_BOTH_ROAD_LANES","ROUTE36_EXACT_WEST_RETURN","PARK_EAST_BACK_TO_FOUNTAIN")
SOURCE_EXCLUDED=(south.r35.EXCLUDED_R36_ROW,
                 dict(from_id=117,from_edge="South",from_offset=0,to_id=R36,to_edge="North",to_offset=0))
ORIGIN=south.ORIGIN
SCOPE={"source_topology_references":{
        ORIGIN+"src/data/map_headers.h":south.r35.ORIGINS["src/data/map_headers.h"],
        ORIGIN+"files/fielddata/eventdata/zone_event/093_D22R0101.json":"d069bd80a7746dd06fdb2da7dee0fdf9ba1559cd",
        ORIGIN+"files/fielddata/eventdata/zone_event/101_R36R0201.json":"35110e6334a62e197b1e3b9f695f9cc7763c7a37",
        ORIGIN+"files/fielddata/eventdata/zone_event/037_R36.json":"3671dfed9cbf8dba4e1bc28b6dc60665d7b109c3"},
       "route34_started_on_previously_verified_apron":False,
       "starts_at_previously_verified_park_fountain_path":True,
       "gate_clean_room_qa_not_canonical_geometry":True,
       "excluded_donor_source_connections_untouched":SOURCE_EXCLUDED,
       "route36_tested_only_on_west_side_with_temporary_qa_hold":True,
       "temporary_hold_is_not_sudowoodo_or_production_event":True,
       "no_published_gate_behavior_or_sudowoodo_battle_validated":True,
       "squirtbottle_seeded_or_used":False}


def audit(grids,rows):
    p,r=(grids[x[0]] for x in SPEC)
    g=a.g
    relevant=[x for x in rows if R36 in (x["from_id"],x["to_id"])]
    REQUIRE(not any(south.PARK in (x["from_id"],x["to_id"]) for x in rows)
            and len(relevant)==2 and all(x in relevant for x in SOURCE_EXCLUDED),
            "Aresta original da R36 diverge; não seria seguro isolar.")
    REQUIRE((p.shape,r.shape)==(SPEC[0][3],SPEC[1][3]) and
            tuple(g.tile_stack(gr,x) for gr,x in ((p,HOME),(p,PARK_RETURN),(p,PARK_DOOR),(p,(68,36)),
                 (r,ROUTE_DOOR),(r,ROUTE_APRON),(r,HOLD[0]),(r,HOLD[1]),(r,(46,12))))==
            ((977,),(977,),(1977,978),(1978,396),(671,1982,124),(670,124),(670,116),(678,124),(1019,96)),
            "Terreno das fachadas, pátios ou grade pinada mudou.")
    dry=[g.walk(p,HOME).get(PARK_DOOR),g.walk(p,PARK_RETURN,(PARK_DOOR,)).get(HOME),
         g.walk(r,ROUTE_APRON,(*HOLD,ROUTE_DOOR)).get(CLOSE_FROM[0]),
         g.walk(r,CLOSE_FROM[0],(*HOLD,ROUTE_DOOR)).get(CLOSE_FROM[1]),
         g.walk(r,CLOSE_FROM[1],HOLD).get(ROUTE_DOOR)]
    REQUIRE(dry==[66,65,25,1,27] and FAR in g.walk(r,ROUTE_APRON)
            and all(FAR in g.walk(r,ROUTE_APRON,(pos,)) for pos in HOLD)
            and FAR not in g.walk(r,ROUTE_APRON,HOLD),
            "A cerca provisória não fecha os dois ladrilhos necessários do caminho.")
    return []


def room_data(tile,flags):
    w,h=12,9
    wall=tile(190,0)
    floor=(tile(88,0),tile(88,1))
    REQUIRE(max((wall,*floor))<len(flags),"Tile da portaria fora de Inside.")
    cells=[wall if x in (0,w-1) or y in (0,h-1) else floor[(x+y)%2] for y in range(h) for x in range(w)]
    cells+=[0]*(2*w*h)
    return struct.pack("<5I",3,w,h,3,len(cells))+struct.pack(f"<{len(cells)}H",*cells)


def doors(ids):
    p,r,g=ids
    return ((p,1,PARK_DOOR,g,WEST_ARRIVE,6),(g,2,EAST_DOOR,r,ROUTE_APRON,6),
            (r,1,ROUTE_DOOR,g,EAST_ARRIVE,4),(g,1,WEST_DOOR,p,PARK_RETURN,4))


def mount(game,stage,rows,serialize):
    payload,before,prior,widths=gold.mount(game,stage,rows,serialize,specs=SPEC,check_geometry=audit,entry=HOME)
    orig=loads(a.o.read(game,a.o.INFOS))
    manifest=json.loads(a.o.read(stage,"johto-stage.json",limit=500_000))
    ids=a.select_pair(a.o.native_claims(game,orig),{row["destination_id"] for row in manifest["maps"]},count=3)
    REQUIRE(ids[:2]==prior,"IDs regionais mudaram.")
    park,route,gate=ids
    classes,page,_,ruby,marshal,_=a.opening.gate.tools(a.ci.ROOT)
    sys.path.insert(0,str(a.ci.ROOT/"scripts/regions"))
    try:
        from build_johto_violet_stage11 import table_values,tile
    finally:
        sys.path.pop(0)
    relatives={n:f"Data/Map{n:03d}.rxdata" for n in ids}
    maps={n:loads(payload[relatives[n]]) for n in (park,route)}
    pre={n:deepcopy(maps[n].attrs) for n in maps}
    indoor=maps[gate]=deepcopy(maps[park])
    tiles=loads(payload[a.o.TILES]); tid=26
    REQUIRE(text(tiles[tid].attrs["@tileset_name"])=="Inside","Tileset Inside esperado.")
    _,flags=table_values(tiles[tid].attrs["@passages"].data,dimension=1)
    indoor.attrs.update({"@width":12,"@height":9,"@tileset_id":tid,"@events":{},"@encounter_list":[],
                         "@data":RubyData("Table",room_data(tile,flags))})
    for sound in ("@bgm","@bgs"):
        if isinstance(indoor.attrs.get(sound),RubyObject):
            indoor.attrs[sound].attrs["@name"]=b""
    gr=a.g.Ground(indoor,tiles)
    REQUIRE(gr.shape==(12,9) and a.g.walk(gr,WEST_ARRIVE,(WEST_DOOR,)).get(EAST_DOOR)==8 and
            a.g.walk(gr,EAST_ARRIVE,(EAST_DOOR,)).get(WEST_DOOR)==8,"Soleiras HGSS inacessíveis.")
    def event(src,id,xy,actor,label):
        REQUIRE(id not in maps[src].attrs["@events"],"Soleira/grade sobrescreveria evento.")
        maps[src].attrs["@events"][id]=ruby("RPG::Event",id=id,name=label.encode(),
                                         x=xy[0],y=xy[1],pages=[actor])
    for src,id,xy,dst,pos,face in doors(ids):
        actor=page(warp=(dst,*pos),touch=True)
        actor.attrs["@list"][0].attrs["@parameters"][4]=face
        event(src,id,xy,actor,f"JH_PARK_EAST_QA_DOOR_{id}")
    attrs=tiles[maps[route].attrs["@tileset_id"]].attrs
    properties=tuple(table_values(attrs[k].data,dimension=1)[1][FENCE]
                     for k in ("@passages","@priorities","@terrain_tags"))
    REQUIRE(properties==(15,0,0),"Grade original deixou de colidir.")
    for id,xy in enumerate(HOLD,2):
        wall=page(script="nil")
        wall.attrs["@graphic"].attrs["@tile_id"]=FENCE
        wall.attrs["@list"]=wall.attrs["@list"][-1:]  # Bare terminating command. No state, script, or warp.
        event(route,id,xy,wall,f"JH_R36_QA_TEMP_HOLD_{id}")
    REQUIRE(a.o.read(game,relatives[gate],optional=True) is None,"Portaria ocuparia mapa nativo.")
    before[relatives[gate]]=None
    for n,m in maps.items():
        if n in pre:
            REQUIRE(all(v==m.attrs[k] for k,v in pre[n].items() if k!="@events"),"Porta mudou terreno autoral.")
        rel=relatives[n]
        payload[rel]=marshal(m,classes)
        REQUIRE(loads(payload[rel])==m,"Mapa/grade regional não serializou.")
    info=loads(payload[a.o.INFOS])
    REQUIRE(gate not in info and set(info)-set(orig)=={park,route},"Índice de mapas inesperado.")
    row=deepcopy(info[park]); row.attrs.update({"@name":ROOM.encode(),"@parent_id":park})
    info[gate]=row; payload[a.o.INFOS]=serialize(info)
    REQUIRE(loads(payload[a.o.INFOS])==info,"Índice da portaria não serializou.")
    return payload,before,ids,widths


def additional_files(_game):
    return {}


def regional_pbs(ids):
    return {a.LOCAL_PBS_METADATA:"".join(f"[{n:03d}]\nName = {label}\nOutdoor = {out}\n"
             for n,label,out in zip(ids,(SPEC[0][2],SPEC[1][2],ROOM),("true","true","false"),strict=True)).encode()}


def preserve_tables(old,new,om,nm,ids):
    REQUIRE(isinstance(old,list) and new==old and
            all(isinstance(r,list) and len(r)==6 and not ({r[0],r[3]} & set(ids)) for r in old),
            "Vazou conexão da R35 ou R37.")
    REQUIRE(isinstance(om,dict) and isinstance(nm,dict) and set(nm)-set(om)==set(ids) and
            all(nm.get(k)==v for k,v in om.items()) and
            all(text(nm[n].attrs["@real_name"])==label and nm[n].attrs["@outdoor_map"] is out
                for n,label,out in zip(ids,(SPEC[0][2],SPEC[1][2],ROOM),(True,True,False),strict=True)),
            "Metadados antigos ou salas regionais divergentes.")


def config(token,ids):
    REQUIRE(re.fullmatch(r"[0-9a-f]{24}",token),"Token regional inválido.")
    return ("JOHTO_PARK_EAST_CONFIG_V1\n"+token+"\n"+",".join(map(str,ids))+"\n").encode("ascii")


def proof(raw,token,ids):
    REQUIRE(len(raw)<1600 and raw.endswith(b"\n"),"Recibo do portão leste inválido.")
    lines=raw.decode("ascii").splitlines()
    REQUIRE(len(lines)==11 and lines[:2]==["JOHTO_PARK_EAST_RESULT_V1",token] and
            all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",s) for s in lines[2:]),
            "Wire do portão leste inválido.")
    p,r,_=ids
    ds=[[src,id,*xy,dst,*xy2,face] for src,id,xy,dst,xy2,face in doors(ids)]
    denials=[[r,*CLOSE_FROM[i],6,*HOLD[1-i],0] for i in (0,1)]
    exp=[[p,*HOME],LEGS,*ds[:2],*denials,*ds[2:],[p,*HOME,STEPS+2,STEPS,2,0]]
    REQUIRE([list(map(int,w.split(","))) for w in lines[2:]]==exp,
            "O motor não comprovou quatro portas reais, duas recusas e retorno.")
    return {"native_walk_legs":LEGS,"native_step_callbacks":STEPS+2,"native_walk_steps":STEPS,
            "native_player_touch_transfers":4,"route36_west_entered":True,
            "native_route36_east_hold_bumps":2,"route36_far_side_reachable_under_test":False,
            "route35_or_route37_seam_compiled":False,"national_park_exact_fountain_path_returned":True,
            "synthetic_story_flags":0,"synthetic_autosaves":0}


if __name__=="__main__":
    try:
        gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto regional portão leste não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
