"""Independent Goldenrod Center recovery proof on its original exterior facade."""

from copy import deepcopy
import json
import re
import struct
import subprocess
import sys

from qa.unified_campaign import johto_r34_goldenrod as gold
from server.ruby_marshal import RubyData, RubyObject, loads, text

a=gold.a
REQUIRE=a.REQUIRE
HARNESS="Data/blue-johto-goldenrod-center.rb"
RUBY="qa/unified_campaign/JohtoGoldenrodCenterCheck.rb"
MODULE="JohtoGoldenrodCenterCheck"
SCHEMA=13
STATUS="WINDOWS_REGIONAL_JOHTO_GOLDENROD_CENTER_NATIVE_RECOVERY_PASSED_NOT_RELEASE_APPROVED"
ENTRY,STREET=(26,30),(26,31)
NURSE,STANCE=(8,11),(8,12)
EXIT,ARRIVAL=(8,19),(8,18)
LEGS=[14,6,7,13]
STEPS=sum(LEGS)
ROOM="Goldenrod Pokemon Center Regional QA"
SPRITE="NPC_DPP_PokeCenter_Nurse"
EVENT_SCRIPT="pbSetPokemonCenter; $player.heal_party"
STOCK_ART={f"Graphics/Characters/{SPRITE}.png":"b2431baa601ab85d11aaa504bcb2c16e9c057efd",
           "Graphics/Tilesets/Inside.png":"a100dfb30a821539cb4d9b7c78aa7ff96044c327"}
ORIGIN="https://github.com/pret/pokeheartgold/blob/1bb969ba758933a0bc319bbf4017ea0a2ffda588/"
ORIGINS={
   "src/data/map_headers.h":"052e216165f67f5dd0dc5b38f09603853d8c48d4",
   "files/fielddata/eventdata/zone_event/073_T25.json":"569361344abe8294e149456a5c98e53249ef642f",
   "files/fielddata/eventdata/zone_event/178_T25PC0101.json":"2443f2847341594cdc19ec3d651b3226765b09c2",
   "files/fielddata/script/scr_seq/scr_seq_0887_T25PC0101.s":"0e56c576b41b812f6ee01d48b5b501549c418ac1",
}
PRIOR={"goldenrod_south_road":{"run":46660640011,"commit":"31a498e68c84105b2fe2784149e6e419d0c29248"}}
PHASES=("GOLDENROD_CENTER_WALK","GOLDENROD_CENTER_NURSE","GOLDENROD_CENTER_NATIVE_HEAL",
        "GOLDENROD_CENTER_RETURN")
SCOPE={"source_topology_references":{ORIGIN+p:h for p,h in ORIGINS.items()},
       "route34_started_on_previously_verified_apron":False,
       "goldenrod_started_at_previously_verified_south_road":True,
       "goldenrod_seam_preserved_not_replayed":True,
       "center_room_is_new_clean_room_qa_not_canonical_geometry":True,
       "hgss_canonical_nurse_xy":list(NURSE),"hgss_canonical_center_south_exit_xy":list(EXIT),
       "native_reused_art_blobs":STOCK_ART,"nurse_uses_native_dpp_stock_sprite":True,
       "canonical_dialogue_or_healing_fanfare_reproduced":False,"daily_or_network_services_tested":False,
       "basement_or_other_city_interiors_tested":False,"blackout_or_save_reload_tested":False}


def room_data(tile,flags):
    """Clean-room stock tiles, preserving known actor and exit coordinates."""
    w,h=17,21
    data=[0]*(3*w*h)
    def put(x,y,z,t):
        REQUIRE(0<=x<w and 0<=y<h and 0<=t<len(flags),"Tile fora do Inside.")
        data[x+w*(y+h*z)]=t
    for y in range(h):
        for x in range(w):
            border=x in (0,w-1) or y in (0,h-1)
            put(x,y,0,tile(190,0) if border else tile(88,(x+y)%2))
            if y==1 and 0<x<w-1:
                put(x,y,1,tile(191,3))
    for x,y,row,t in ((3,4,257,0),(13,4,257,0),(3,10,267,0),(13,10,267,0)):
        put(x,y,2,tile(row,t))
    return struct.pack("<5I",3,w,h,3,len(data))+struct.pack(f"<{len(data)}H",*data)


def mount(game,stage,rows,serialize):
    payload,before,old_slots,widths=gold.mount(game,stage,rows,serialize)
    route,city=old_slots
    original_info=loads(a.o.read(game,a.o.INFOS))
    manifest=json.loads(a.o.read(stage,"johto-stage.json",limit=500_000))
    ids=a.select_pair(a.o.native_claims(game,original_info),
                      {row["destination_id"] for row in manifest["maps"]},count=3)
    REQUIRE(ids[:2]==old_slots,"Índice anterior mudou.")
    _,_,center=ids
    classes,page,_,ruby,marshal,_=a.opening.gate.tools(a.ci.ROOT)
    sys.path.insert(0,str(a.ci.ROOT/"scripts/regions"))
    try:
        from build_johto_violet_stage11 import table_values,tile
    finally:
        sys.path.pop(0)
    city_rel=f"Data/Map{city:03d}.rxdata"; center_rel=f"Data/Map{center:03d}.rxdata"
    city_map=loads(payload[city_rel]); city_attrs=dict(city_map.attrs)
    tiles=loads(payload[a.o.TILES]); dry=a.g.Ground(city_map,tiles)
    REQUIRE(tuple(a.g.tile_stack(dry,xy) for xy in ((25,30),ENTRY,(27,30),STREET))==
            ((2028,962),(960,),(2030,961),(1126,969)) and
            not a.g.allows(dry,(25,30),0) and not a.g.allows(dry,(27,30),0) and
            a.g.walk(dry,gold.LANDMARK).get(ENTRY)==LEGS[0] and
            a.g.walk(dry,STREET,(ENTRY,)).get(gold.LANDMARK)==LEGS[3],
            "Marco, fachada original ou calçada de Goldenrod divergiu.")
    tid=26
    REQUIRE(text(tiles[tid].attrs["@tileset_name"])=="Inside","Tileset Inside esperado.")
    _,flags=table_values(tiles[tid].attrs["@passages"].data,dimension=1)
    room=deepcopy(city_map)
    room.attrs.update({"@width":17,"@height":21,"@tileset_id":tid,"@events":{},"@encounter_list":[],
                       "@autoplay_bgm":False,"@autoplay_bgs":False,
                       "@data":RubyData("Table",room_data(tile,flags))})
    for sound in ("@bgm","@bgs"):
        if isinstance(room.attrs.get(sound),RubyObject):
            room.attrs[sound].attrs["@name"]=b""
    grid=a.g.Ground(room,tiles)
    REQUIRE(grid.shape==(17,21) and all(a.g.allows(grid,p,0) for p in (NURSE,STANCE,EXIT,ARRIVAL)) and
            a.g.walk(grid,ARRIVAL,(NURSE,EXIT)).get(STANCE)==LEGS[1] and
            a.g.walk(grid,STANCE,(NURSE,)).get(EXIT)==LEGS[2],"Interior não preserva posições HGSS.")
    def event(id,name,xy,p):
        return ruby("RPG::Event",id=id,name=name,x=xy[0],y=xy[1],pages=[p])
    enter=page(warp=(center,*ARRIVAL),touch=True)
    enter.attrs["@list"][0].attrs["@parameters"][4]=8
    city_map.attrs["@events"][1]=event(1,b"JH_CENTER_QA_ENTRY",ENTRY,enter)
    room.attrs["@events"].update({
        1:event(1,b"JH_CENTER_QA_EXIT",EXIT,page(warp=(city,*STREET),touch=True)),
        2:event(2,b"JH_CENTER_QA_NURSE",NURSE,page(script=EVENT_SCRIPT,sprite=SPRITE)),
    })
    for rel,m in ((city_rel,city_map),(center_rel,room)):
        payload[rel]=marshal(m,classes)
        REQUIRE(loads(payload[rel])==m,"Mapas do Centro não preservam contrato.")
    REQUIRE(all(city_map.attrs[k]==v for k,v in city_attrs.items() if k!="@events"),
            "Exterior de Goldenrod alterado fora do novo evento.")
    REQUIRE(a.o.read(game,center_rel,optional=True) is None,"Sala privada colide.")
    before[center_rel]=None
    info=loads(payload[a.o.INFOS])
    REQUIRE(center not in info and set(info)-set(original_info)=={route,city},"Índice efêmero incompatível.")
    index=deepcopy(info[city]); index.attrs["@name"]=ROOM.encode("ascii"); index.attrs["@parent_id"]=city
    info[center]=index
    payload[a.o.INFOS]=serialize(info)
    REQUIRE(loads(payload[a.o.INFOS])==info,"Índice de Centro incompatível.")
    system=loads(payload[a.o.SYSTEM])
    system.attrs.update(dict(zip(("@start_map_id","@start_x","@start_y"),(city,*gold.LANDMARK),strict=True)))
    payload[a.o.SYSTEM]=serialize(system,a.o.NATIVE_SYSTEM_CLASSES)
    REQUIRE(loads(payload[a.o.SYSTEM])==system,"Início efêmero de Goldenrod incompatível.")
    return payload,before,ids,widths


def additional_files(game):
    for rel,blob in STOCK_ART.items():
        REQUIRE(a.ci.run_git(game,"rev-parse",f"{a.preview.BASE_REV}:{rel}")==blob and
                a.ci.run_git(game,"hash-object","--no-filters",rel)==blob and
                a.o.read(game,rel,limit=900_000).startswith(b"\x89PNG\r\n\x1a\n"),
                "Sprite ou tileset do Centro fora da revisão.")
    return {}


def regional_pbs(ids):
    data=gold.regional_pbs(ids[:2])
    data[a.LOCAL_PBS_METADATA]+=f"[{ids[2]:03d}]\nName = {ROOM}\nOutdoor = false\n".encode("ascii")
    return data


def preserve_tables(old,new,om,nm,ids):
    center=ids[2]
    REQUIRE(isinstance(om,dict) and isinstance(nm,dict) and center not in om and center in nm and
            text(nm[center].attrs["@real_name"])==ROOM and nm[center].attrs["@outdoor_map"] is False,
            "Compilador não preservou sala fechada do Centro.")
    gold.preserve_tables(old,new,om,{k:v for k,v in nm.items() if k!=center},ids[:2])


def config(token,ids):
    REQUIRE(re.fullmatch(r"[0-9a-f]{24}",token),"Token regional inválido.")
    return ("JOHTO_GOLDENROD_CENTER_CONFIG_V1\n"+token+"\n"+",".join(map(str,ids))+"\n").encode("ascii")


def proof(raw,token,ids):
    REQUIRE(len(raw)<1200 and raw.endswith(b"\n"),"Recibo do Centro inválido.")
    lines=raw.decode("ascii").splitlines()
    REQUIRE(len(lines)==11 and lines[:2]==["JOHTO_GOLDENROD_CENTER_RESULT_V1",token] and
            all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",s) for s in lines[2:]),
            "Wire do Centro inválido.")
    _,c,h=ids
    expect=[[c,*gold.LANDMARK],LEGS,[c,*ENTRY,h,*ARRIVAL],[h,*STANCE],
            [2,1,1,2,2,0,0,0],[h,*STANCE,8],[h,*EXIT,c,*STREET],[c,*gold.LANDMARK],[STEPS,STEPS,0,0]]
    REQUIRE([list(map(int,row.split(","))) for row in lines[2:]]==expect,
            "Motor não comprovou percurso, cura de HP/PP/status ou ponto de retorno.")
    return {"physical_walk_legs":LEGS,"native_walk_callbacks":STEPS,"native_walk_stat_delta":STEPS,
            "center_player_touch_transfers":2,"center_native_nurse_action_button":1,
            "native_healed_party_members":2,"native_recovered_fainted_members":1,
            "native_cleared_status_members":1,"native_restored_depleted_pp_members":2,
            "native_checkpoint_registered":True,"checkpoint_same_after_outdoor_return":True,
            "synthetic_autosaves":0,"synthetic_story_flags":0,"authored_outdoor_door_xy":list(ENTRY)}


if __name__ == "__main__":
    try:
        gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto regional Centro de Goldenrod não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
