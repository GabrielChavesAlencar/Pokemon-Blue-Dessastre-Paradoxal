"""Regional Day Care introduction: authored real outdoor door, clean-room interior QA."""

from copy import deepcopy
import json
from pathlib import Path
import re
import struct
import subprocess
import sys

from qa.unified_campaign import johto_r34_goldenrod as gold
from server.ruby_marshal import RubyData, RubyObject, loads, text

a=gold.a
REQUIRE=a.REQUIRE
HARNESS="Data/blue-johto-r34-daycare.rb"
RUBY="qa/unified_campaign/JohtoR34DayCareCheck.rb"
MODULE="JohtoR34DayCareCheck"
SCHEMA=12
STATUS="WINDOWS_REGIONAL_JOHTO_DAYCARE_NATIVE_INTRO_PASSED_NOT_RELEASE_APPROVED"
ENTRY,STREET=(35,9),(35,10)
LADY,STANCE=(3,5),(3,6)
EXIT,LAND=(3,12),(3,11)
LEGS=[26,5,6,1,5,6,25]
STEPS=sum(LEGS)
SPRITE="NPC_COLO_Fun_Old_Lady"
STOCK_ART={f"Graphics/Characters/{SPRITE}.png":"9871336f48b0aef59b146a664826bda883b7d8a8",
           "Graphics/Tilesets/Inside.png":"a100dfb30a821539cb4d9b7c78aa7ff96044c327"}
ORIGINS={
    "files/fielddata/eventdata/zone_event/035_R34.json":"03f65d2098d0fcd7a6806cc762d6f4b49fa8edc0",
    "files/fielddata/eventdata/zone_event/302_R34R0101.json":"da228d85ea1b2610d201a47b276486e8402d0d13",
    "src/data/map_headers.h":"052e216165f67f5dd0dc5b38f09603853d8c48d4",
}
ORIGIN="https://github.com/pret/pokeheartgold/blob/1bb969ba758933a0bc319bbf4017ea0a2ffda588/"
ROOM="Route 34 Day Care Regional QA"
PRIOR={"ilex_passed":{"run":46653668757,"commit":"8c1bf10f74d457acd8010a2a93ea744c2260bba8"}}
PHASES=("DAYCARE_ROUTE_FACADE","DAYCARE_DENIED_WITHOUT_ILEX","DAYCARE_FIRST_INTRO",
        "DAYCARE_EXIT_AND_REENTER","DAYCARE_REPEAT_INTRO","DAYCARE_RETURN_APRON")
SCOPE={"source_topology_references":{ORIGIN+p:h for p,h in ORIGINS.items()},
       "daycare_room_is_new_clean_room_qa_not_canonical_geometry":True,
       "hgss_canonical_daycare_npc_xy":list(LADY),"hgss_canonical_daycare_exit_xy":list(EXIT),
       "native_reused_art_blobs":STOCK_ART,"old_lady_sprite_is_generic_placeholder":True,
       "daycare_services_or_breeding_tested":False,"goldenrod_seam_preserved_not_replayed":True,
       "synthetic_prior_ilex_passed_previously_proven":True,
       "used_story_runtime":{a.ilex.GOLDENROD:a.ilex.GOLDENROD_BLOB,
          **{rel:blob for rel,(blob,target) in a.story.SOURCES.items() if not target.endswith("-azalea.rb")}}}


def room_data(tile,flags):
    """Original floor and walls, with source-anchored actor and real southern exit."""
    w,h=9,14
    data=[0]*(3*w*h)
    def put(x,y,z,t):
        REQUIRE(0<=x<w and 0<=y<h and 0<=t<len(flags),"Tile de Creche fora do Inside.")
        data[x+w*(y+h*z)]=t
    for y in range(h):
        for x in range(w):
            border=x in (0,w-1) or y in (0,h-1)
            put(x,y,0,tile(190,0) if border else tile(88,(x+y)%2))
            if y==1 and 0<x<w-1:
                put(x,y,1,tile(191,3))
    for x,y,row,t in ((1,4,257,0),(7,4,267,0),(6,8,280,0)):
        put(x,y,2,tile(row,t))
    return struct.pack("<5I",3,w,h,3,len(data))+struct.pack(f"<{len(data)}H",*data)


def mount(game, stage, rows, serialize):
    payload,before,prior_slots,widths=gold.mount(game,stage,rows,serialize)
    route,city=prior_slots
    orig_info=loads(a.o.read(game,a.o.INFOS))
    manifest=json.loads(a.o.read(stage,"johto-stage.json",limit=500_000))
    ids=a.select_pair(a.o.native_claims(game,orig_info),
                      {row["destination_id"] for row in manifest["maps"]},count=3)
    REQUIRE(ids[:2]==prior_slots,"IDs anteriores mudaram antes de preparar a Creche.")
    _,_,care=ids
    classes,page,_,ruby,marshal,_=a.opening.gate.tools(a.ci.ROOT)
    sys.path.insert(0,str(a.ci.ROOT/"scripts/regions"))
    try:
        from build_johto_violet_stage11 import table_values,tile
    finally:
        sys.path.pop(0)
    route_rel=f"Data/Map{route:03d}.rxdata"
    reldata=f"Data/Map{care:03d}.rxdata"
    route_map=loads(payload[route_rel])
    route_attrs=dict(route_map.attrs)
    tiles=loads(payload[a.o.TILES])
    dry=a.g.Ground(route_map,tiles)
    REQUIRE(tuple(a.g.tile_stack(dry,xy) for xy in ((34,9),ENTRY,(36,9),STREET))==
            ((1788,396),(396,),(1790,396),(116,)) and
            not a.g.allows(dry,(34,9),0) and not a.g.allows(dry,(36,9),0) and
            a.g.walk(dry,gold.APRON).get(ENTRY)==26 and
            a.g.walk(dry,STREET).get(ENTRY)==1 and
            a.g.walk(dry,STREET,(ENTRY,)).get(gold.APRON)==25,
            "Porta/vereda de Creche não corresponde à fachada original.")
    inside=26
    REQUIRE(text(tiles[inside].attrs.get("@tileset_name"))=="Inside","Tileset Inside esperado.")
    _,flags=table_values(tiles[inside].attrs["@passages"].data,dimension=1)
    room=deepcopy(route_map)
    room.attrs.update({"@width":9,"@height":14,"@tileset_id":inside,"@events":{},"@encounter_list":[],
                       "@autoplay_bgm":False,"@autoplay_bgs":False,
                       "@data":RubyData("Table",room_data(tile,flags))})
    for sound in ("@bgm","@bgs"):
        if isinstance(room.attrs.get(sound),RubyObject):
            room.attrs[sound].attrs["@name"]=b""
    grid=a.g.Ground(room,tiles)
    REQUIRE(grid.shape==(9,14) and all(a.g.allows(grid,p,0) for p in (LADY,STANCE,EXIT,LAND)) and
            a.g.walk(grid,LAND,(LADY,EXIT)).get(STANCE)==5 and
            a.g.walk(grid,STANCE,(LADY,)).get(EXIT)==6,
            "Interior limpo não respeita os pontos de referência do HGSS.")
    def event(id,name,xy,p):
        return ruby("RPG::Event",id=id,name=name,x=xy[0],y=xy[1],pages=[p])
    enter=page(warp=(care,*LAND),touch=True)
    enter.attrs["@list"][0].attrs["@parameters"][4]=8
    leave=page(warp=(route,*STREET),touch=True)
    npc=page(script="BlueJohtoGoldenrod.day_care",sprite=SPRITE)
    route_map.attrs["@events"][1]=event(1,b"JH_DAYCARE_QA_ENTRY",ENTRY,enter)
    room.attrs["@events"].update({
        1:event(1,b"JH_DAYCARE_QA_EXIT",EXIT,leave),
        2:event(2,b"JH_DAYCARE_QA_LADY",LADY,npc),
    })
    maps={route_rel:route_map,reldata:room}
    for rel,m in maps.items():
        payload[rel]=marshal(m,classes)
        REQUIRE(loads(payload[rel])==m,"Mapas de Creche não preservam contrato.")
    REQUIRE(all(route_map.attrs[k]==v for k,v in route_attrs.items() if k!="@events"),
            "O exterior original foi alterado fora da porta.")
    REQUIRE(a.o.read(game,reldata,optional=True) is None,"Sala privada colide com mapas da origem.")
    before[reldata]=None
    info=loads(payload[a.o.INFOS])
    REQUIRE(care not in info and set(info)-set(orig_info)=={route,city},"Índice efêmero não isolado.")
    index=deepcopy(info[route]); index.attrs["@name"]=ROOM.encode("ascii"); index.attrs["@parent_id"]=route
    info[care]=index
    payload[a.o.INFOS]=serialize(info)
    REQUIRE(loads(payload[a.o.INFOS])==info,"Índice efêmero de Creche perdeu dados.")
    return payload,before,ids,widths


def additional_files(game):
    for rel,blob in STOCK_ART.items():
        REQUIRE(a.ci.run_git(game,"rev-parse",f"{a.preview.BASE_REV}:{rel}")==blob and
                a.ci.run_git(game,"hash-object","--no-filters",rel)==blob and
                a.o.read(game,rel,limit=900_000).startswith(b"\x89PNG\r\n\x1a\n"),
                "Sprite ou tileset de Creche fora da revisão.")
    rel,sha=a.ilex.GOLDENROD,a.ilex.GOLDENROD_BLOB
    REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{rel}")==sha,"História de Creche fora da revisão.")
    script=subprocess.run(["git","cat-file","blob",sha],cwd=a.ci.ROOT,capture_output=True,check=True,timeout=10).stdout
    REQUIRE(0<len(script)<24000 and b"def self.day_care" in script,"Script original de Creche ausente.")
    pinned=a.story.checked_story(a.ci.ROOT,a.ci.run_git)
    del pinned["Data/blue-johto-well-azalea.rb"]
    return {**pinned,a.ilex.GOLDENROD_TARGET:script}


def regional_pbs(ids):
    all_data=gold.regional_pbs(ids[:2])
    all_data[a.LOCAL_PBS_METADATA]+=f"[{ids[2]:03d}]\nName = {ROOM}\nOutdoor = false\n".encode("ascii")
    return all_data


def preserve_tables(old,new,om,nm,ids):
    care=ids[2]
    REQUIRE(isinstance(om,dict) and isinstance(nm,dict) and care not in om and care in nm and
            text(nm[care].attrs["@real_name"])==ROOM and not nm[care].attrs["@outdoor_map"],
            "Compilador alterou ou não gerou sala de Creche fechada.")
    gold.preserve_tables(old,new,om,{k:v for k,v in nm.items() if k!=care},ids[:2])


def config(token,ids):
    REQUIRE(re.fullmatch(r"[0-9a-f]{24}",token),"Token regional inválido.")
    return ("JOHTO_R34_DAYCARE_CONFIG_V1\n"+token+"\n"+",".join(map(str,ids))+"\n").encode("ascii")


def proof(raw,token,ids):
    REQUIRE(len(raw)<1200 and raw.endswith(b"\n"),"Recibo de Creche inválido.")
    lines=raw.decode("ascii").splitlines()
    REQUIRE(len(lines)==12 and lines[:2]==["JOHTO_R34_DAYCARE_RESULT_V2",token] and
            all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",s) for s in lines[2:]),
            "Wire de prova Creche inválido.")
    r,_,d=ids
    expect=[[r,*gold.APRON],LEGS,[r,*ENTRY,d,*LAND],[d,*STANCE],[0,0,0,1,1,1,1,0,1],
            [d,*EXIT,r,*STREET],[d,*STANCE],[r,*gold.APRON],[STEPS,STEPS,0,0],[0,STEPS,0,0,0,0]]
    REQUIRE([list(map(int,row.split(","))) for row in lines[2:]]==expect,
            "Motor não comprovou as duas visitas, recusa, introdução e repetição.")
    return {"physical_walk_legs":LEGS,"native_walk_callbacks":STEPS,"native_walk_stat_delta":STEPS,
            "daycare_native_player_touch_transfers":4,"daycare_native_lady_action_button_interactions":3,
            "native_daycare_intro_denied_without_ilex":True,"native_daycare_intro_granted_once":True,
            "native_daycare_repeat_intro_after_reentry":True,"daycare_services_state_unchanged_except_stock_walking_clock":True,
            "native_empty_daycare_step_counter_before_after":[0,STEPS],
            "authored_outdoor_door_xy":list(ENTRY),"synthetic_autosaves":0}


if __name__ == "__main__":
    try:
        gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto regional R34/Creche não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
