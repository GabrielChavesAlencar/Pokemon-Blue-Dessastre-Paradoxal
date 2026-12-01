"""Goldenrod Gym physical QA and existing Whitney prerequisite contract (no battle)."""
from copy import deepcopy
import json
import re
import struct
import subprocess
import sys

from qa.unified_campaign import johto_goldenrod_radio as radio
from server.ruby_marshal import RubyData, RubyObject, loads, text

gold=radio.gold
a=gold.a
REQUIRE=a.REQUIRE
HARNESS="Data/blue-johto-goldenrod-gym.rb"
RUBY="qa/unified_campaign/JohtoGoldenrodGymCheck.rb"
MODULE="JohtoGoldenrodGymCheck"
STATUS="WINDOWS_REGIONAL_JOHTO_GOLDENROD_GYM_NATIVE_PREREQUISITES_PASSED_NOT_RELEASE_APPROVED"
SCHEMA=16
ENTRY,STREET=(38,9),(38,10)
WHITNEY,STANCE=(13,4),(13,5)
EXIT,LAND=(6,25),(6,24)
LEGS=[27,26,27,26]
STEPS=sum(LEGS)
ROOM="Goldenrod Gym Regional QA"
SPRITE="NPC_HGSS_Whitney"
EVENT_SCRIPT=('if BlueJohtoGoldenrod.progress&.fetch("goldenrod_whitney_won", false); '
              'BlueJohtoGoldenrod.whitney_badge; else; BlueJohtoGoldenrod.whitney; end')
STOCK_ART={f"Graphics/Characters/{SPRITE}.png":"36bb0b69f32e12995a8c57ae62cbeae9d9c8847a",
           "Graphics/Tilesets/Inside.png":"a100dfb30a821539cb4d9b7c78aa7ff96044c327"}
ORIGINS={
   "src/data/map_headers.h":"052e216165f67f5dd0dc5b38f09603853d8c48d4",
   "files/fielddata/eventdata/zone_event/073_T25.json":"569361344abe8294e149456a5c98e53249ef642f",
   "files/fielddata/eventdata/zone_event/133_T25GYM0101.json":"f159290a0165485042971b3420ad08701033b8af",
   "files/fielddata/script/scr_seq/scr_seq_0886_T25GYM0101.s":"29927206974f21cd647f6953e60ebbbede8c063d",
   "include/constants/trainers.h":"f39b49953d36c7c2d85b92071c89a7b3802d2481",
   "files/poketool/trainer/trainers.json":"f17aa25bfb0c04c7581cfaf3340858f7f465a369",
}
PRIOR={"hive":{"run":46644055490,"commit":"4c8ea33844f189ff262d99ec2ad32f56b9996f24"},
       "goldenrod_radio_quiz":{"run":46682967539,"commit":"5b0cec7ac908b39d09b134841aa904d11707aaae"},
       **radio.day.PRIOR}
PHASES=("GOLDENROD_GYM_WALK_TO_FACADE","GOLDENROD_GYM_WHITNEY_PREREQUISITES",
        "GOLDENROD_GYM_WHITNEY_NO_TRAINER_BUILD","GOLDENROD_GYM_EARLY_PLAIN_REFUSAL",
        "GOLDENROD_GYM_RETURN_RADIO_STREET")
SCOPE={"source_topology_references":{radio.center.ORIGIN+p:b for p,b in ORIGINS.items()},
       "native_reused_art_blobs":STOCK_ART,"route34_started_on_previously_verified_apron":False,
       "goldenrod_started_at_previously_verified_radio_sidewalk":True,
       "gym_room_clean_room_qa_not_canonical_geometry":True,"gym_puzzle_or_lesser_trainers_tested":False,
       "hgss_whitney_xy":list(WHITNEY),"hgss_south_exit_xy":list(EXIT),
       "used_story_runtime":radio.day.SCOPE["used_story_runtime"],
       "synthetic_hive_ilex_and_quiz_from_prior_receipts_no_old_replay":True,
       "whitney_source_roster_key":30,"whitney_roster_compiled_or_battled":False,
       "plain_badge_granted_or_claimed":False,"scope_is_native_gate_not_full_gym":True}


def room_data(tile,flags):
    w,h=27,28
    cells=[0]*(3*w*h)
    def put(x,y,z,t):
        REQUIRE(0<=x<w and 0<=y<h and 0<=t<len(flags),"Tile fora de Inside.")
        cells[x+w*(y+h*z)]=t
    for y in range(h):
        for x in range(w):
            border=x in (0,w-1) or y in (0,h-1)
            put(x,y,0,tile(190,0) if border else tile(88,(x+y)%2))
            if y==1 and 0<x<w-1:
                put(x,y,1,tile(191,3))
    for x,y,row,col in ((3,10,280,0),(23,10,280,4),(3,16,275,4),(23,16,275,4)):
        put(x,y,2,tile(row,col))
    return struct.pack("<5I",3,w,h,3,len(cells))+struct.pack(f"<{len(cells)}H",*cells)


def mount(game,stage,rows,serialize):
    payload,before,old_slots,widths=gold.mount(game,stage,rows,serialize)
    route,city=old_slots
    original=loads(a.o.read(game,a.o.INFOS))
    manifest=json.loads(a.o.read(stage,"johto-stage.json",limit=500_000))
    ids=a.select_pair(a.o.native_claims(game,original),{row["destination_id"] for row in manifest["maps"]},count=3)
    REQUIRE(ids[:2]==old_slots,"IDs regionais mudaram.")
    _,_,gym=ids
    classes,page,_,ruby,marshal,_=a.opening.gate.tools(a.ci.ROOT)
    sys.path.insert(0,str(a.ci.ROOT/"scripts/regions"))
    try:
        from build_johto_violet_stage11 import table_values,tile
    finally:
        sys.path.pop(0)
    city_rel=f"Data/Map{city:03d}.rxdata"; room_rel=f"Data/Map{gym:03d}.rxdata"
    city_map=loads(payload[city_rel]); attrs=dict(city_map.attrs)
    tiles=loads(payload[a.o.TILES]); gr=a.g.Ground(city_map,tiles)
    REQUIRE(tuple(a.g.tile_stack(gr,x) for x in ((37,9),ENTRY,(39,9),STREET))==
            ((2067,962),(960,),(2069,961),(969,)) and
            not a.g.allows(gr,(37,9),0) and not a.g.allows(gr,(39,9),0) and
            a.g.walk(gr,radio.STREET).get(ENTRY)==LEGS[0] and
            a.g.walk(gr,STREET,(ENTRY,)).get(radio.STREET)==LEGS[-1],
            "Fachada do Ginásio ou acesso pela Rua da Torre mudou.")
    tid=26
    REQUIRE(text(tiles[tid].attrs["@tileset_name"])=="Inside","Tileset Inside esperado.")
    _,flags=table_values(tiles[tid].attrs["@passages"].data,dimension=1)
    room=deepcopy(city_map)
    room.attrs.update({"@width":27,"@height":28,"@tileset_id":tid,"@events":{},"@encounter_list":[],
        "@autoplay_bgm":False,"@autoplay_bgs":False,"@data":RubyData("Table",room_data(tile,flags))})
    for sound in ("@bgm","@bgs"):
        if isinstance(room.attrs.get(sound),RubyObject):
            room.attrs[sound].attrs["@name"]=b""
    indoor=a.g.Ground(room,tiles)
    REQUIRE(indoor.shape==(27,28) and all(a.g.allows(indoor,x,0) for x in (WHITNEY,STANCE,EXIT,LAND)) and
            a.g.walk(indoor,LAND,(WHITNEY,EXIT)).get(STANCE)==LEGS[1] and
            a.g.walk(indoor,STANCE,(WHITNEY,)).get(EXIT)==LEGS[2],
            "A proposta não preserva Whitney/saída documentadas.")
    def event(id,name,xy,evpage):
        return ruby("RPG::Event",id=id,name=name,x=xy[0],y=xy[1],pages=[evpage])
    enter=page(warp=(gym,*LAND),touch=True)
    enter.attrs["@list"][0].attrs["@parameters"][4]=8
    city_map.attrs["@events"][1]=event(1,b"JH_GOLDENROD_GYM_QA_ENTRY",ENTRY,enter)
    room.attrs["@events"].update({
        1:event(1,b"JH_GOLDENROD_GYM_QA_EXIT",EXIT,page(warp=(city,*STREET),touch=True)),
        2:event(2,b"JH_GOLDENROD_GYM_QA_WHITNEY",WHITNEY,page(script=EVENT_SCRIPT,sprite=SPRITE)),
    })
    for rel,m in ((city_rel,city_map),(room_rel,room)):
        payload[rel]=marshal(m,classes)
        REQUIRE(loads(payload[rel])==m,"Mapa de Ginásio não preservou o contrato.")
    REQUIRE(all(city_map.attrs[k]==v for k,v in attrs.items() if k!="@events") and
            a.o.read(game,room_rel,optional=True) is None,"Proposta alterou terreno ou slot nativo.")
    before[room_rel]=None
    info=loads(payload[a.o.INFOS])
    REQUIRE(gym not in info and set(info)-set(original)=={route,city},"Índice efêmero incompatível.")
    row=deepcopy(info[city]); row.attrs.update({"@name":ROOM.encode("ascii"),"@parent_id":city})
    info[gym]=row; payload[a.o.INFOS]=serialize(info)
    system=loads(payload[a.o.SYSTEM])
    system.attrs.update(dict(zip(("@start_map_id","@start_x","@start_y"),(city,*radio.STREET),strict=True)))
    payload[a.o.SYSTEM]=serialize(system,a.o.NATIVE_SYSTEM_CLASSES)
    REQUIRE(loads(payload[a.o.SYSTEM])==system and loads(payload[a.o.INFOS])==info,"System/índice incompatível.")
    return payload,before,ids,widths


def additional_files(game):
    for rel,blob in STOCK_ART.items():
        REQUIRE(a.ci.run_git(game,"rev-parse",f"{a.preview.BASE_REV}:{rel}")==blob and
                a.ci.run_git(game,"hash-object","--no-filters",rel)==blob and
                a.o.read(game,rel,limit=900_000).startswith(b"\x89PNG\r\n\x1a\n"),
                "Sprite ou tileset do Ginásio fora da revisão.")
    rel,sha=a.ilex.GOLDENROD,a.ilex.GOLDENROD_BLOB
    REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{rel}")==sha,"Lógica Whitney diverge.")
    script=subprocess.run(["git","cat-file","blob",sha],cwd=a.ci.ROOT,capture_output=True,check=True,timeout=10).stdout
    REQUIRE(0<len(script)<24000 and b"def self.whitney_badge" in script,"Handler Whitney/Plain ausente.")
    pinned=a.story.checked_story(a.ci.ROOT,a.ci.run_git)
    del pinned["Data/blue-johto-well-azalea.rb"]
    return {**pinned,a.ilex.GOLDENROD_TARGET:script}


def regional_pbs(ids):
    data=gold.regional_pbs(ids[:2])
    data[a.LOCAL_PBS_METADATA]+=f"[{ids[2]:03d}]\nName = {ROOM}\nOutdoor = false\n".encode("ascii")
    return data


def preserve_tables(old,new,om,nm,ids):
    gym=ids[2]
    REQUIRE(isinstance(om,dict) and isinstance(nm,dict) and gym not in om and gym in nm and
            text(nm[gym].attrs["@real_name"])==ROOM and nm[gym].attrs["@outdoor_map"] is False,
            "Compilador não preservou sala fechada do Ginásio.")
    gold.preserve_tables(old,new,om,{k:v for k,v in nm.items() if k!=gym},ids[:2])


def config(token,ids):
    REQUIRE(re.fullmatch(r"[0-9a-f]{24}",token),"Token regional inválido.")
    return ("JOHTO_GOLDENROD_GYM_CONFIG_V1\n"+token+"\n"+",".join(map(str,ids))+"\n").encode("ascii")


def proof(raw,token,ids):
    REQUIRE(len(raw)<1400 and raw.endswith(b"\n"),"Recibo do Ginásio inválido.")
    lines=raw.decode("ascii").splitlines()
    REQUIRE(len(lines)==11 and lines[:2]==["JOHTO_GOLDENROD_GYM_RESULT_V1",token] and
            all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",s) for s in lines[2:]),
            "Wire do Ginásio inválido.")
    _,c,g=ids
    expected=[[c,*radio.STREET],LEGS,[c,*ENTRY,g,*LAND],[g,*STANCE],
              [0,0,0,6,0,0,5,0,0,3,0,0,7,1,0],[0,0,0],
              [g,*EXIT,c,*STREET],[c,*radio.STREET],[STEPS,STEPS,0,0]]
    REQUIRE([list(map(int,row.split(","))) for row in lines[2:]]==expected,
            "Motor não comprovou a porta, as três travas, readiness ou recusa prematura da Plain.")
    return {"native_walk_legs":LEGS,"native_step_callbacks":STEPS,"native_gym_player_touch_transfers":2,
            "native_whitney_actions":5,"hive_ilex_quiz_required_independently":True,
            "all_story_prerequisites_reached_compiled_roster_guard":True,
            "plain_before_actual_battle_rejected":True,"native_battle_invocations":0,
            "synthetic_autosaves":0,"authored_outdoor_door_xy":list(ENTRY)}


if __name__=="__main__":
    try:
        gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto regional Ginásio não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
