"""Proof of the southern National Park approach; no east/R36 connection."""
from copy import deepcopy
import json
import re
import struct
import subprocess
import sys

from qa.unified_campaign import johto_goldenrod_r35 as r35
from server.ruby_marshal import RubyData, RubyObject, loads, text

gold=r35.gold
a=gold.a
REQUIRE=a.REQUIRE
PARK=115
SPEC=(r35.SPEC[1],(PARK,"JOHTO_NATIONAL_PARK","National Park Regional QA",(86,92),
      "e5135d556df34c2216b5ffb6247e5a13f5ef05612c053f9e1d30b1cae5709f4a",
      "eef96ccd74e979e764510d99a52b0f375e3ede2aa1beb261ac4b93754fef51e0"))
SOURCE_ROW=None  # No source PBS connection between these maps or compiled new seam.
CONNECTION_COUNT=0
ROOM="National Park South Gate Regional QA"
APRON,ROUTE_DOOR=r35.PARK_APRON,(16,18)
SOUTH_DOOR,SOUTH_STREET,NORTH_DOOR,NORTH_STREET=(25,11),(25,10),(25,2),(25,3)
PARK_STREET,PARK_DOOR,FOUNTAIN=(32,80),(32,81),(43,78)
LEGS=[1,8,13,14,8]
STEPS=sum(LEGS)
HARNESS="Data/blue-johto-national-park-south.rb"
RUBY="qa/unified_campaign/JohtoNationalParkSouthCheck.rb"
MODULE="JohtoNationalParkSouthCheck"
STATUS="WINDOWS_REGIONAL_JOHTO_NATIONAL_PARK_SOUTH_NATIVE_ROUNDTRIP_PASSED_NOT_RELEASE_APPROVED"
SCHEMA=20
PRIOR={"r35_park_gate_exterior":{"run":46701275160,"commit":"453922addac9bc58e7cc709b393105ef1ae9aea3"}}
PHASES=("R35_NATIVE_PARK_SOUTH_GATE", "PARK_NATIVE_NORTH_DOOR", "PARK_NATIVE_FOUNTAIN_PATH",
        "PARK_SAME_SOUTH_GATE_RETURN", "PARK_RETURN_R35_EXACT_APRON")
ORIGIN=r35.flower.gym.radio.center.ORIGIN
SCOPE={"source_topology_references":{ORIGIN+p:h for p,h in {
       "src/data/map_headers.h":r35.ORIGINS["src/data/map_headers.h"],
       "files/fielddata/eventdata/zone_event/036_R35.json":r35.ORIGINS["files/fielddata/eventdata/zone_event/036_R35.json"],
       "files/fielddata/eventdata/zone_event/093_D22R0101.json":r35.ORIGINS["files/fielddata/eventdata/zone_event/093_D22R0101.json"],
       "files/fielddata/eventdata/zone_event/099_R35R0201.json":"46891f9ef44293c7a26ee23a2dcb361e52f4c684"}.items()},
       "route34_started_on_previously_verified_apron":False,
       "starts_at_previously_verified_route35_park_apron":True,
       "gate_clean_room_qa_not_canonical_geometry":True,
       "pairs_two_authentic_gatehouse_thresholds_only":True,
       "route36_or_pokeathlon_door_installed":False,"route36_or_sudowoodo_tested":False,
       "park_trainers_contest_or_encounters_tested":False,"squirtbottle_seeded_or_used":False}


def audit(grids,rows):
    route,park=(grids[x] for x in (r35.R35,PARK))
    g=a.g
    REQUIRE(not any(PARK in (r["from_id"],r["to_id"]) for r in rows)
            and [r for r in rows if {r["from_id"],r["to_id"]}=={r35.R35,r35.R36}]==[r35.EXCLUDED_R36_ROW],
            "Portas do parque ganharam conexão original ou o atalho excluído divergiu.")
    REQUIRE((route.shape,park.shape)==(SPEC[0][3],SPEC[1][3]) and
            tuple(g.tile_stack(gr,p) for gr,p in ((route,APRON),(route,ROUTE_DOOR),(route,(16,16)),
                 (park,PARK_STREET),(park,PARK_DOOR),(park,(32,82)),(park,FOUNTAIN),
                 (park,(43,77)),(park,(67,36))))==
            ((116,),(1894,396),(1983,394),(977,),(977,),(1902,977),(977,),(921,977),(1977,978)) and
            not g.allows(park,(32,82),0) and not g.allows(park,(43,77),0),
            "Fachada, teto sólido, fonte ou saída leste não corresponde à origem.")
    REQUIRE([g.walk(route,APRON).get(ROUTE_DOOR),g.walk(park,PARK_STREET,(PARK_DOOR,)).get(FOUNTAIN),
             g.walk(park,FOUNTAIN).get(PARK_DOOR)]==[1,13,14],
            "Percurso seco da R35 ou do pátio da fonte diverge.")
    return []


def room_data(tile,flags):
    w,h=29,13
    cells=[0]*(3*w*h)
    def put(x,y,z,t):
        REQUIRE(0<=x<w and 0<=y<h and 0<=t<len(flags),"Tile fora de Inside.")
        cells[x+w*(y+h*z)]=t
    for y in range(h):
        for x in range(w):
            # Build a closed, compact gate solely for the authentic north/south pair.
            bound=x in (0,w-1) or y in (0,h-1)
            put(x,y,0,tile(190,0) if bound else tile(88,(x+y)%2))
            if y==1 and 0<x<w-1:
                put(x,y,1,tile(191,3))
    for x,y,t in ((7,6,tile(267,0)),(19,5,tile(257,0)),(27,8,tile(257,0))):
        put(x,y,2,t)
    return struct.pack("<5I",3,w,h,3,len(cells))+struct.pack(f"<{len(cells)}H",*cells)


def doors(ids):
    r,p,g=ids
    return ((r,1,ROUTE_DOOR,g,SOUTH_STREET,8),
            (g,2,NORTH_DOOR,p,PARK_STREET,8),
            (p,1,PARK_DOOR,g,NORTH_STREET,2),
            (g,1,SOUTH_DOOR,r,APRON,2))


def mount(game,stage,rows,serialize):
    payload,before,prior,widths=gold.mount(game,stage,rows,serialize,specs=SPEC,check_geometry=audit,entry=APRON)
    orig=loads(a.o.read(game,a.o.INFOS))
    manifest=json.loads(a.o.read(stage,"johto-stage.json",limit=500_000))
    ids=a.select_pair(a.o.native_claims(game,orig),{row["destination_id"] for row in manifest["maps"]},count=3)
    REQUIRE(ids[:2]==prior,"IDs regionais mudaram.")
    route,park,gate=ids
    classes,page,_,ruby,marshal,_=a.opening.gate.tools(a.ci.ROOT)
    sys.path.insert(0,str(a.ci.ROOT/"scripts/regions"))
    try:
        from build_johto_violet_stage11 import table_values,tile
    finally:
        sys.path.pop(0)
    relatives={n:f"Data/Map{n:03d}.rxdata" for n in ids}
    maps={n:loads(payload[relatives[n]]) for n in (route,park)}
    pre={n:deepcopy(maps[n].attrs) for n in maps}
    indoor=maps[gate]=deepcopy(maps[route])
    tiles=loads(payload[a.o.TILES]); tid=26
    REQUIRE(text(tiles[tid].attrs["@tileset_name"])=="Inside","Tileset Inside esperado.")
    _,flags=table_values(tiles[tid].attrs["@passages"].data,dimension=1)
    indoor.attrs.update({"@width":29,"@height":13,"@tileset_id":tid,"@events":{},"@encounter_list":[],
                         "@data":RubyData("Table",room_data(tile,flags))})
    for sound in ("@bgm","@bgs"):
        if isinstance(indoor.attrs.get(sound),RubyObject):
            indoor.attrs[sound].attrs["@name"]=b""
    gr=a.g.Ground(indoor,tiles)
    REQUIRE(gr.shape==(29,13) and a.g.walk(gr,SOUTH_STREET,(SOUTH_DOOR,)).get(NORTH_DOOR)==8 and
            a.g.walk(gr,NORTH_STREET,(NORTH_DOOR,)).get(SOUTH_DOOR)==8,
            "Soleiras documentadas inacessíveis.")
    for src,id,xy,dst,pos,face in doors(ids):
        actor=page(warp=(dst,*pos),touch=True)
        actor.attrs["@list"][0].attrs["@parameters"][4]=face
        REQUIRE(id not in maps[src].attrs["@events"],"Soleira sobrescreveria evento existente.")
        maps[src].attrs["@events"][id]=ruby("RPG::Event",id=id,name=f"JH_PARK_QA_DOOR_{id}".encode(),
                                         x=xy[0],y=xy[1],pages=[actor])
    REQUIRE(a.o.read(game,relatives[gate],optional=True) is None,"Portaria ocuparia mapa nativo.")
    before[relatives[gate]]=None
    for n,m in maps.items():
        if n in pre:
            REQUIRE(all(v==m.attrs[k] for k,v in pre[n].items() if k!="@events"),"Porta mudou terreno autoral.")
        rel=relatives[n]
        payload[rel]=marshal(m,classes)
        REQUIRE(loads(payload[rel])==m,"Soleira regional não serializou.")
    info=loads(payload[a.o.INFOS])
    REQUIRE(gate not in info and set(info)-set(orig)=={route,park},"Índice de mapas inesperado.")
    row=deepcopy(info[park]); row.attrs.update({"@name":ROOM.encode(),"@parent_id":park})
    info[gate]=row; payload[a.o.INFOS]=serialize(info)
    REQUIRE(loads(payload[a.o.INFOS])==info,"Índice da portaria não serializou.")
    return payload,before,ids,widths


def additional_files(_game):
    return {}


def regional_pbs(ids):
    return {a.LOCAL_PBS_METADATA:"".join(f"[{n:03d}]\nName = {title}\nOutdoor = {outside}\n"
             for n,title,outside in zip(ids,(SPEC[0][2],SPEC[1][2],ROOM),("true","true","false"),strict=True)).encode()}


def preserve_tables(old,new,om,nm,ids):
    REQUIRE(isinstance(old,list) and new==old and
            all(isinstance(r,list) and len(r)==6 and not ({r[0],r[3]} & set(ids)) for r in old),
            "Vazou conexão da R36 ou outra costura PBS.")
    REQUIRE(isinstance(om,dict) and isinstance(nm,dict) and set(nm)-set(om)==set(ids) and
            all(nm.get(k)==v for k,v in om.items()) and
            all(text(nm[n].attrs["@real_name"])==title and nm[n].attrs["@outdoor_map"] is outside
                for n,title,outside in zip(ids,(SPEC[0][2],SPEC[1][2],ROOM),(True,True,False),strict=True)),
            "Metadados antigos ou salas regionais divergentes.")


def config(token,ids):
    REQUIRE(re.fullmatch(r"[0-9a-f]{24}",token),"Token regional inválido.")
    return ("JOHTO_PARK_SOUTH_CONFIG_V1\n"+token+"\n"+",".join(map(str,ids))+"\n").encode("ascii")


def proof(raw,token,ids):
    REQUIRE(len(raw)<1600 and raw.endswith(b"\n"),"Recibo do parque inválido.")
    lines=raw.decode("ascii").splitlines()
    REQUIRE(len(lines)==10 and lines[:2]==["JOHTO_PARK_SOUTH_RESULT_V1",token] and
            all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",s) for s in lines[2:]),
            "Wire do parque inválido.")
    r,p,_=ids
    ds=[[src,id,*xy,dst,*xy2,face] for src,id,xy,dst,xy2,face in doors(ids)]
    exp=[[r,*APRON],LEGS,*ds[:2],[p,*FOUNTAIN],*ds[2:],[r,*APRON,STEPS,STEPS,0,0]]
    REQUIRE([list(map(int,row.split(","))) for row in lines[2:]]==exp,
            "Motor não comprovou percurso seco, quatro portas nativas, marco e retorno.")
    return {"native_walk_legs":LEGS,"native_step_callbacks":STEPS,"native_player_touch_transfers":4,
            "national_park_entered":True,"national_park_fountain_path_reached":True,
            "national_park_exact_r35_apron_returned":True,"route36_direct_shortcut_compiled":False,
            "native_map_factory_border_crossings":0,"synthetic_story_flags":0,"synthetic_autosaves":0}


if __name__=="__main__":
    try:
        gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto regional National Park não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
