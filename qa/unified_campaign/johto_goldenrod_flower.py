"""Stage the Flower Shop's real regional Squirt Bottle reward, without Route 36."""
from copy import deepcopy
import json
import re
import struct
import subprocess
import sys

from qa.unified_campaign import johto_goldenrod_gym as gym
from server.ruby_marshal import RubyData, RubyObject, loads, text

gold=gym.gold
a=gold.a
REQUIRE=a.REQUIRE
HARNESS="Data/blue-johto-goldenrod-flower.rb"
RUBY="qa/unified_campaign/JohtoGoldenrodFlowerCheck.rb"
MODULE="JohtoGoldenrodFlowerCheck"
STATUS="WINDOWS_REGIONAL_JOHTO_GOLDENROD_FLOWER_NATIVE_SQUIRTBOTTLE_PASSED_NOT_RELEASE_APPROVED"
SCHEMA=18
ENTRY,STREET=(43,7),(43,8)
FLORIST,STANCE=(3,5),(3,6)
EXIT,LAND=(5,9),(5,8)
LEGS=[8,4,5,1,4,5,7]
STEPS=sum(LEGS)
ROOM="Goldenrod Flower Shop Regional QA"
SPRITE="NPC_DPP_PokeMart_Woman"
NATIVE_ITEM="Data/items.dat"
ITEM_BLOB="a95f40c9ae7e7b6616d2b2de181946a4f46fa42c"
STOCK_ART=gym.radio.STOCK_ART
ORIGINS={
    "src/data/map_headers.h":"052e216165f67f5dd0dc5b38f09603853d8c48d4",
    "files/fielddata/eventdata/zone_event/073_T25.json":"569361344abe8294e149456a5c98e53249ef642f",
    "files/fielddata/eventdata/zone_event/177_T25R0601.json":"911a92d777946e1b7d7f4931a282f585e5913c75",
    "files/fielddata/script/scr_seq/scr_seq_0896_T25R0601.s":"f34e33b84a130ae9e563fcd375191d4bef87183e",
}
PRIOR={"goldenrod_gym_return_and_plain":{"run":46694568613,"commit":"c23d422aa980786de507ca39366eef11175747ac"}}
PHASES=("GOLDENROD_FLOWER_WALK_TO_FACADE","GOLDENROD_FLOWER_DENY_WITHOUT_PLAIN",
        "GOLDENROD_FLOWER_DENY_UNREADY_ITEM","GOLDENROD_FLOWER_REAL_ITEM_RECEIPT",
        "GOLDENROD_FLOWER_REVISIT","GOLDENROD_FLOWER_BACK_TO_GYM_STREET")
SCOPE={"source_topology_references":{gym.radio.center.ORIGIN+p:b for p,b in ORIGINS.items()},
       "native_reused_art_blobs":STOCK_ART,"native_squirtbottle_items_dat_blob":ITEM_BLOB,
       "flower_room_clean_room_qa_not_canonical_geometry":True,"florist_uses_generic_stock_sprite":True,
       "route34_started_on_previously_verified_apron":False,
       "goldenrod_started_at_previously_verified_gym_sidewalk":True,
       "hgss_flower_giver_xy":list(FLORIST),"hgss_flower_exit_xy":list(EXIT),
       "used_story_runtime":gym.radio.day.SCOPE["used_story_runtime"],
       "synthetic_prior_plain_from_native_receipt_no_whitney_replay":True,
       "sudowoodo_watering_battle_or_capture_tested":False,"route35_or_route36_tested":False}


def room_data(tile,flags):
    w,h=10,11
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
    for x,y,row,col in ((2,3,257,0),(7,3,257,0),(7,6,267,0)):
        put(x,y,2,tile(row,col))
    return struct.pack("<5I",3,w,h,3,len(cells))+struct.pack(f"<{len(cells)}H",*cells)


def mount(game,stage,rows,serialize):
    payload,before,old_slots,widths=gold.mount(game,stage,rows,serialize)
    route,city=old_slots
    original=loads(a.o.read(game,a.o.INFOS))
    manifest=json.loads(a.o.read(stage,"johto-stage.json",limit=500_000))
    ids=a.select_pair(a.o.native_claims(game,original),{row["destination_id"] for row in manifest["maps"]},count=3)
    REQUIRE(ids[:2]==old_slots,"IDs regionais mudaram.")
    _,_,shop=ids
    classes,page,_,ruby,marshal,_=a.opening.gate.tools(a.ci.ROOT)
    sys.path.insert(0,str(a.ci.ROOT/"scripts/regions"))
    try:
        from build_johto_violet_stage11 import table_values,tile
    finally:
        sys.path.pop(0)
    city_rel=f"Data/Map{city:03d}.rxdata"; room_rel=f"Data/Map{shop:03d}.rxdata"
    city_map=loads(payload[city_rel]); attrs=dict(city_map.attrs)
    tiles=loads(payload[a.o.TILES]); gr=a.g.Ground(city_map,tiles)
    REQUIRE(tuple(a.g.tile_stack(gr,p) for p in ((42,7),ENTRY,(44,7),STREET))==
            ((740,1124,945),(946,),(742,944),(1126,969)) and
            not a.g.allows(gr,(42,7),0) and not a.g.allows(gr,(44,7),0) and
            a.g.walk(gr,gym.STREET).get(ENTRY)==LEGS[0] and a.g.walk(gr,STREET).get(ENTRY)==1 and
            a.g.walk(gr,STREET,(ENTRY,)).get(gym.STREET)==LEGS[-1],"Fachada da floricultura não corresponde.")
    tid=26
    REQUIRE(text(tiles[tid].attrs["@tileset_name"])=="Inside","Tileset Inside esperado.")
    _,flags=table_values(tiles[tid].attrs["@passages"].data,dimension=1)
    room=deepcopy(city_map)
    room.attrs.update({"@width":10,"@height":11,"@tileset_id":tid,"@events":{},"@encounter_list":[],
        "@autoplay_bgm":False,"@autoplay_bgs":False,"@data":RubyData("Table",room_data(tile,flags))})
    for sound in ("@bgm","@bgs"):
        if isinstance(room.attrs.get(sound),RubyObject):
            room.attrs[sound].attrs["@name"]=b""
    indoor=a.g.Ground(room,tiles)
    REQUIRE(indoor.shape==(10,11) and all(a.g.allows(indoor,p,0) for p in (FLORIST,STANCE,EXIT,LAND)) and
            a.g.walk(indoor,LAND,(FLORIST,EXIT)).get(STANCE)==LEGS[1] and
            a.g.walk(indoor,STANCE,(FLORIST,)).get(EXIT)==LEGS[2],"Posições originais do balcão e saída mudaram.")
    def event(id,name,xy,p):
        return ruby("RPG::Event",id=id,name=name,x=xy[0],y=xy[1],pages=[p])
    enter=page(warp=(shop,*LAND),touch=True)
    enter.attrs["@list"][0].attrs["@parameters"][4]=8
    city_map.attrs["@events"][1]=event(1,b"JH_FLOWER_QA_ENTRY",ENTRY,enter)
    room.attrs["@events"].update({1:event(1,b"JH_FLOWER_QA_EXIT",EXIT,page(warp=(city,*STREET),touch=True)),
         2:event(2,b"JH_FLOWER_QA_FLORIST",FLORIST,page(script="BlueJohtoGoldenrod.flower_shop",sprite=SPRITE))})
    for rel,m in ((city_rel,city_map),(room_rel,room)):
        payload[rel]=marshal(m,classes)
        REQUIRE(loads(payload[rel])==m,"Mapa de floricultura não preservou o contrato.")
    REQUIRE(all(city_map.attrs[k]==v for k,v in attrs.items() if k!="@events") and
            a.o.read(game,room_rel,optional=True) is None,"Proposta alterou terreno ou slot nativo.")
    before[room_rel]=None
    info=loads(payload[a.o.INFOS])
    REQUIRE(shop not in info and set(info)-set(original)=={route,city},"Índice efêmero incompatível.")
    row=deepcopy(info[city]); row.attrs.update({"@name":ROOM.encode("ascii"),"@parent_id":city})
    info[shop]=row; payload[a.o.INFOS]=serialize(info)
    system=loads(payload[a.o.SYSTEM])
    system.attrs.update(dict(zip(("@start_map_id","@start_x","@start_y"),(city,*gym.STREET),strict=True)))
    payload[a.o.SYSTEM]=serialize(system,a.o.NATIVE_SYSTEM_CLASSES)
    REQUIRE(loads(payload[a.o.SYSTEM])==system and loads(payload[a.o.INFOS])==info,"System/índice incompatível.")
    return payload,before,ids,widths


def verify_item(data):
    item=loads(data).get("SQUIRTBOTTLE")
    REQUIRE(isinstance(item,RubyObject) and item.name=="GameData::Item" and
            item.attrs["@id"]=="SQUIRTBOTTLE" and item.attrs["@pocket"]==8 and
            item.attrs["@price"]==0 and item.attrs["@field_use"]==item.attrs["@battle_use"]==0 and
            item.attrs["@flags"]==[b"KeyItem"] and item.attrs["@consumable"] is False,
            "Squirt Bottle não é o item-chave nativo não consumível do bolso 8.")
    return item


def additional_files(game):
    for rel,blob in {**STOCK_ART,NATIVE_ITEM:ITEM_BLOB}.items():
        REQUIRE(a.ci.run_git(game,"rev-parse",f"{a.preview.BASE_REV}:{rel}")==blob and
                a.ci.run_git(game,"hash-object","--no-filters",rel)==blob,"Fonte nativa de floricultura divergente.")
    for rel in STOCK_ART:
        REQUIRE(a.o.read(game,rel,limit=900_000).startswith(b"\x89PNG\r\n\x1a\n"),"Arte nativa não é PNG.")
    verify_item(a.o.read(game,NATIVE_ITEM,limit=500_000))
    rel,sha=a.ilex.GOLDENROD,a.ilex.GOLDENROD_BLOB
    REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{rel}")==sha,"Callback floricultura diverge.")
    script=subprocess.run(["git","cat-file","blob",sha],cwd=a.ci.ROOT,capture_output=True,check=True,timeout=10).stdout
    REQUIRE(0<len(script)<24000 and b"def self.flower_shop" in script,"Callback original ausente.")
    pinned=a.story.checked_story(a.ci.ROOT,a.ci.run_git)
    del pinned["Data/blue-johto-well-azalea.rb"]
    return {**pinned,a.ilex.GOLDENROD_TARGET:script}


def regional_pbs(ids):
    data=gold.regional_pbs(ids[:2])
    data[a.LOCAL_PBS_METADATA]+=f"[{ids[2]:03d}]\nName = {ROOM}\nOutdoor = false\n".encode("ascii")
    return data


def preserve_tables(old,new,om,nm,ids):
    shop=ids[2]
    REQUIRE(isinstance(om,dict) and isinstance(nm,dict) and shop not in om and shop in nm and
            text(nm[shop].attrs["@real_name"])==ROOM and nm[shop].attrs["@outdoor_map"] is False,
            "Compilador não preservou sala fechada da floricultura.")
    gold.preserve_tables(old,new,om,{k:v for k,v in nm.items() if k!=shop},ids[:2])


def config(token,ids):
    REQUIRE(re.fullmatch(r"[0-9a-f]{24}",token),"Token regional inválido.")
    return ("JOHTO_GOLDENROD_FLOWER_CONFIG_V1\n"+token+"\n"+",".join(map(str,ids))+"\n").encode("ascii")


def proof(raw,token,ids):
    REQUIRE(len(raw)<1400 and raw.endswith(b"\n"),"Recibo da floricultura inválido.")
    lines=raw.decode("ascii").splitlines()
    REQUIRE(len(lines)==12 and lines[:2]==["JOHTO_GOLDENROD_FLOWER_RESULT_V1",token] and
            all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",s) for s in lines[2:]),
            "Wire da floricultura inválido.")
    _,c,s=ids
    exp=[[c,*gym.STREET],LEGS,[c,*ENTRY,s,*LAND],[s,*STANCE],
         [0,1,0,0,0,1,0,0,0,0,1,1,1,1,1,1,1,0,1,1],[1,0,1,1],
         [s,*EXIT,c,*STREET],[s,*STANCE],[c,*gym.STREET],[STEPS,STEPS,0,0]]
    REQUIRE([list(map(int,row.split(","))) for row in lines[2:]]==exp,
            "Motor não comprovou as duas travas, item-chave nativo, reentrada e volta.")
    return {"native_walk_legs":LEGS,"native_step_callbacks":STEPS,"native_flower_player_touch_transfers":4,
            "native_florist_actions":4,"native_squirtbottle_denied_without_plain_even_if_ready":True,
            "native_squirtbottle_denied_with_plain_but_without_readiness":True,
            "native_squirtbottle_bag_receive_count":1,"squirtbottle_quantity_after":[0,0,1,1],
            "native_squirtbottle_revisit_no_duplicate":True,"authored_outdoor_door_xy":list(ENTRY),
            "native_badges_preserved":True,"synthetic_autosaves":0}


if __name__=="__main__":
    try:
        gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto regional floricultura não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
