"""Native Goldenrod Radio Tower 1F quiz QA; donor facade and source offsets."""
from copy import deepcopy
import json
import re
import struct
import subprocess
import sys

from qa.unified_campaign import johto_goldenrod_center as center
from qa.unified_campaign import johto_r34_daycare as day
from server.ruby_marshal import RubyData, RubyObject, loads, text

gold=center.gold
a=gold.a
REQUIRE=a.REQUIRE
HARNESS="Data/blue-johto-goldenrod-radio.rb"
RUBY="qa/unified_campaign/JohtoGoldenrodRadioCheck.rb"
MODULE="JohtoGoldenrodRadioCheck"
STATUS="WINDOWS_REGIONAL_JOHTO_GOLDENROD_RADIO_NATIVE_QUIZ_PASSED_NOT_RELEASE_APPROVED"
SCHEMA=15
ENTRY,STREET=(21,16),(21,17)
CLERK,STANCE=(13,12),(13,13)
EXIT,LAND=(2,14),(2,13)
LEGS=[28,11,12,1,11,12,27]
STEPS=sum(LEGS)
ROOM="Goldenrod Radio Tower 1F Regional QA"
SPRITE="NPC_DPP_PokeMart_Woman"
STOCK_ART={f"Graphics/Characters/{SPRITE}.png":"f52d58f7d81bf7382f4855c4e6b81a9497dbcfd9",
           "Graphics/Tilesets/Inside.png":"a100dfb30a821539cb4d9b7c78aa7ff96044c327"}
ORIGINS={
   "src/data/map_headers.h":"052e216165f67f5dd0dc5b38f09603853d8c48d4",
   "files/fielddata/eventdata/zone_event/073_T25.json":"569361344abe8294e149456a5c98e53249ef642f",
   "files/fielddata/eventdata/zone_event/109_D23R0101.json":"c17961c05994456c62c0023953721b471426db8d",
   "files/fielddata/script/scr_seq/scr_seq_0029_D23R0101.s":"425f0e140d69f737d1dd2ca4ba07ab8d97c4cc0b",
}
PRIOR={"goldenrod_center_sidewalk":{"run":46669824068,"commit":"57228e1083bfad03df9db91ad1e2a1d058c75ab6"},
       **day.PRIOR}
PHASES=("GOLDENROD_RADIO_WALK_TO_TOWER","GOLDENROD_RADIO_LOCK_NO_ILEX","GOLDENROD_RADIO_WRONG_ANSWER",
        "GOLDENROD_RADIO_CORRECT_QUESTIONS","GOLDENROD_RADIO_REVISIT","GOLDENROD_RADIO_RETURN_STREET")
SCOPE={"source_topology_references":{center.ORIGIN+p:b for p,b in ORIGINS.items()},
       "native_reused_art_blobs":STOCK_ART,"radio_clerk_uses_generic_stock_sprite":True,
       "route34_started_on_previously_verified_apron":False,
       "goldenrod_started_at_previously_verified_center_sidewalk":True,
       "radio_tower_room_clean_room_qa_not_canonical_geometry":True,
       "hgss_quiz_clerk_xy":list(CLERK),"hgss_south_exit_xy":list(EXIT),
       "used_story_runtime":day.SCOPE["used_story_runtime"],
       "synthetic_ilex_passed_after_negative_previously_proven":True,
       "radio_card_or_pokegear_reward_tested_or_claimed":False,
       "whitney_conversation_battle_or_badge_tested":False,"rocket_takeover_tested":False,
       "radio_tower_upper_floors_tested":False,"train_station_tested":False}


def room_data(tile,flags):
    w,h=25,17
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
    for x,y,row,col in ((2,3,257,0),(12,4,267,0),(20,8,280,0),(19,12,257,0)):
        put(x,y,2,tile(row,col))
    return struct.pack("<5I",3,w,h,3,len(cells))+struct.pack(f"<{len(cells)}H",*cells)


def mount(game,stage,rows,serialize):
    payload,before,old_slots,widths=gold.mount(game,stage,rows,serialize)
    route,city=old_slots
    original=loads(a.o.read(game,a.o.INFOS))
    manifest=json.loads(a.o.read(stage,"johto-stage.json",limit=500_000))
    ids=a.select_pair(a.o.native_claims(game,original),{row["destination_id"] for row in manifest["maps"]},count=3)
    REQUIRE(ids[:2]==old_slots,"IDs regionais mudaram.")
    _,_,tower=ids
    classes,page,_,ruby,marshal,_=a.opening.gate.tools(a.ci.ROOT)
    sys.path.insert(0,str(a.ci.ROOT/"scripts/regions"))
    try:
        from build_johto_violet_stage11 import table_values,tile
    finally:
        sys.path.pop(0)
    city_rel=f"Data/Map{city:03d}.rxdata"; tower_rel=f"Data/Map{tower:03d}.rxdata"
    city_map=loads(payload[city_rel]); attrs=dict(city_map.attrs)
    tiles=loads(payload[a.o.TILES]); gr=a.g.Ground(city_map,tiles)
    REQUIRE(tuple(a.g.tile_stack(gr,x) for x in ((20,16),ENTRY,(22,16),STREET,(25,16)))==
            ((2697,944),(1124,945),(2699,946),(1124,953),(1124,946)) and
            not a.g.allows(gr,(20,16),0) and not a.g.allows(gr,(22,16),0) and
            a.g.walk(gr,center.STREET).get(ENTRY)==LEGS[0] and a.g.walk(gr,STREET).get(ENTRY)==1 and
            a.g.walk(gr,STREET,(ENTRY,)).get(center.STREET)==LEGS[-1],
            "Fachada da Torre, estação separada ou acesso da calçada mudou.")
    tid=26
    REQUIRE(text(tiles[tid].attrs["@tileset_name"])=="Inside","Tileset Inside esperado.")
    _,flags=table_values(tiles[tid].attrs["@passages"].data,dimension=1)
    room=deepcopy(city_map)
    room.attrs.update({"@width":25,"@height":17,"@tileset_id":tid,"@events":{},"@encounter_list":[],
        "@autoplay_bgm":False,"@autoplay_bgs":False,"@data":RubyData("Table",room_data(tile,flags))})
    for sound in ("@bgm","@bgs"):
        if isinstance(room.attrs.get(sound),RubyObject):
            room.attrs[sound].attrs["@name"]=b""
    indoor=a.g.Ground(room,tiles)
    REQUIRE(indoor.shape==(25,17) and all(a.g.allows(indoor,x,0) for x in (CLERK,STANCE,EXIT,LAND)) and
            a.g.walk(indoor,LAND,(CLERK,EXIT)).get(STANCE)==LEGS[1] and
            a.g.walk(indoor,STANCE,(CLERK,)).get(EXIT)==LEGS[2],
            "A proposta não preserva balcão/saída documentados.")
    def event(id,name,xy,evpage):
        return ruby("RPG::Event",id=id,name=name,x=xy[0],y=xy[1],pages=[evpage])
    enter=page(warp=(tower,*LAND),touch=True)
    enter.attrs["@list"][0].attrs["@parameters"][4]=8
    city_map.attrs["@events"][1]=event(1,b"JH_RADIO_QA_ENTRY",ENTRY,enter)
    room.attrs["@events"].update({
        1:event(1,b"JH_RADIO_QA_EXIT",EXIT,page(warp=(city,*STREET),touch=True)),
        2:event(2,b"JH_RADIO_QA_CLERK",CLERK,page(script="BlueJohtoGoldenrod.radio_quiz",sprite=SPRITE)),
    })
    for rel,m in ((city_rel,city_map),(tower_rel,room)):
        payload[rel]=marshal(m,classes)
        REQUIRE(loads(payload[rel])==m,"Mapa do rádio não preservou o contrato.")
    REQUIRE(all(city_map.attrs[k]==v for k,v in attrs.items() if k!="@events") and
            a.o.read(game,tower_rel,optional=True) is None,"Proposta alterou terreno ou slot nativo.")
    before[tower_rel]=None
    info=loads(payload[a.o.INFOS])
    REQUIRE(tower not in info and set(info)-set(original)=={route,city},"Índice efêmero incompatível.")
    row=deepcopy(info[city]); row.attrs.update({"@name":ROOM.encode("ascii"),"@parent_id":city})
    info[tower]=row; payload[a.o.INFOS]=serialize(info)
    system=loads(payload[a.o.SYSTEM])
    system.attrs.update(dict(zip(("@start_map_id","@start_x","@start_y"),(city,*center.STREET),strict=True)))
    payload[a.o.SYSTEM]=serialize(system,a.o.NATIVE_SYSTEM_CLASSES)
    REQUIRE(loads(payload[a.o.SYSTEM])==system and loads(payload[a.o.INFOS])==info,"System/índice incompatível.")
    return payload,before,ids,widths


def additional_files(game):
    for rel,blob in STOCK_ART.items():
        REQUIRE(a.ci.run_git(game,"rev-parse",f"{a.preview.BASE_REV}:{rel}")==blob and
                a.ci.run_git(game,"hash-object","--no-filters",rel)==blob and
                a.o.read(game,rel,limit=900_000).startswith(b"\x89PNG\r\n\x1a\n"),
                "Sprite ou tileset do rádio fora da revisão.")
    rel,sha=a.ilex.GOLDENROD,a.ilex.GOLDENROD_BLOB
    REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{rel}")==sha,"História de Rádio fora da revisão.")
    script=subprocess.run(["git","cat-file","blob",sha],cwd=a.ci.ROOT,capture_output=True,check=True,timeout=10).stdout
    REQUIRE(0<len(script)<24000 and b"def self.radio_quiz" in script,"Quiz original ausente.")
    pinned=a.story.checked_story(a.ci.ROOT,a.ci.run_git)
    del pinned["Data/blue-johto-well-azalea.rb"]
    return {**pinned,a.ilex.GOLDENROD_TARGET:script}


def regional_pbs(ids):
    data=gold.regional_pbs(ids[:2])
    data[a.LOCAL_PBS_METADATA]+=f"[{ids[2]:03d}]\nName = {ROOM}\nOutdoor = false\n".encode("ascii")
    return data


def preserve_tables(old,new,om,nm,ids):
    tower=ids[2]
    REQUIRE(isinstance(om,dict) and isinstance(nm,dict) and tower not in om and tower in nm and
            text(nm[tower].attrs["@real_name"])==ROOM and nm[tower].attrs["@outdoor_map"] is False,
            "Compilador não preservou a sala fechada do rádio.")
    gold.preserve_tables(old,new,om,{k:v for k,v in nm.items() if k!=tower},ids[:2])


def config(token,ids):
    REQUIRE(re.fullmatch(r"[0-9a-f]{24}",token),"Token regional inválido.")
    return ("JOHTO_GOLDENROD_RADIO_CONFIG_V1\n"+token+"\n"+",".join(map(str,ids))+"\n").encode("ascii")


def proof(raw,token,ids):
    REQUIRE(len(raw)<1400 and raw.endswith(b"\n"),"Recibo do rádio inválido.")
    lines=raw.decode("ascii").splitlines()
    REQUIRE(len(lines)==12 and lines[:2]==["JOHTO_GOLDENROD_RADIO_RESULT_V1",token] and
            all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",s) for s in lines[2:]),
            "Wire de rádio inválido.")
    _,c,r=ids
    exp=[[c,*center.STREET],LEGS,[c,*ENTRY,r,*LAND],[r,*STANCE],
          [0,0,0,0,1,0,0,1,1,1,1,3,1,0,1,0],[0,1,1,0],[r,*EXIT,c,*STREET],[r,*STANCE],
          [c,*center.STREET],[STEPS,STEPS,0,0]]
    REQUIRE([list(map(int,row.split(","))) for row in lines[2:]]==exp,
            "O motor não comprovou lock, resposta errada, três acertos, reentrada e volta.")
    return {"native_walk_legs":LEGS,"native_step_callbacks":STEPS,"native_radio_player_touch_transfers":4,
            "native_radio_clerk_actions":4,"native_radio_denied_without_ilex":True,
            "native_radio_wrong_choice_no_progress":True,"native_radio_correct_choices":[1,1,0],
            "native_radio_revisit_did_not_reaward":True,"native_quiz_flag_set_once":True,
            "bag_state_byte_identical":True,"synthetic_autosaves":0,"authored_outdoor_door_xy":list(ENTRY)}


if __name__=="__main__":
    try:
        gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto regional Rádio não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
