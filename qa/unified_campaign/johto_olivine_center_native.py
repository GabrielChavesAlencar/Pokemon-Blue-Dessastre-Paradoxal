"""Original Olivine Center facade and bounded, source-coordinate clean-room nurse."""
from copy import deepcopy
import json
import re
import subprocess
import sys

from qa.unified_campaign import johto_r39_olivine_native as prev
from qa.unified_campaign import johto_goldenrod_center as center
from server.ruby_marshal import RubyData,RubyObject,loads,text

a,gold,REQUIRE=prev.a,prev.gold,prev.REQUIRE
CITY=prev.OLIVINE
SPEC=(prev.SPEC[1],)
SOURCE_ROW=None
CONNECTION_COUNT=0
HOME,DOOR,STREET=prev.WAY,(15,21),(15,22)
NURSE,STANCE,EXIT,ARRIVAL=center.NURSE,center.STANCE,center.EXIT,center.ARRIVAL
LIGHT_DOOR,LIGHT_STREET=(38,35),(38,36)
LIGHT_STAIR=((31,33),(32,32),(33,31))
LEGS=[22,6,7,21]
STEPS=56
ROOM="Olivine Pokemon Center Clean-Room QA"
SPRITE,SCRIPT,STOCK_ART=center.SPRITE,center.EVENT_SCRIPT,center.STOCK_ART
HARNESS="Data/blue-johto-olivine-center-native.rb"
RUBY="qa/unified_campaign/JohtoOlivineCenterNativeCheck.rb"
MODULE="JohtoOlivineCenterNativeCheck"
SCHEMA=41
STATUS="WINDOWS_REGIONAL_JOHTO_OLIVINE_CENTER_NATIVE_HEAL_AND_CHECKPOINT_PASSED_NOT_RELEASE_APPROVED"
PHASES=("OLIVINE_CENTER_NATIVE_FACADE","OLIVINE_CENTER_NATIVE_DAMAGED_PARTY",
        "OLIVINE_CENTER_NATIVE_NURSE_HEAL_AND_CHECKPOINT","OLIVINE_CENTER_NATIVE_OUTDOOR_RETURN")
ORIGINS={
    "src/data/map_headers.h":"052e216165f67f5dd0dc5b38f09603853d8c48d4",
    "files/fielddata/eventdata/zone_event/074_T26.json":"cd01a12eaa7fb6824db129e47dfb313bb15e8d5b",
    "files/fielddata/eventdata/zone_event/212_T26PC0101.json":"69623161e72b96fddb1c220dc35cb82c7e610665",
    "files/fielddata/script/scr_seq/scr_seq_0914_T26PC0101.s":"9f3d02748af5c3b740ea4b3cd64722d719eb9297",
    "files/fielddata/eventdata/zone_event/112_D27R0101.json":"380f6c22b55f61b350fc13d754e13bad3de6318b",
}
PRIOR={"native_olivine_north_waypoint_not_replayed":{"run":46784663795,"job":143131433534,
       "commit":"fac9325ec24b6988b78a375caefe1cda4188b227","harness_git_blob":"493312ab617f5930ff2add4d1b03836d0bb15044",
       "marker":prev.STATUS}}
SCOPE={"route34_started_on_previously_verified_apron":False,"starts_on_native_olivine_north_waypoint":True,
       "source_references":{center.ORIGIN+p:v for p,v in ORIGINS.items()},
       "clean_room_healing_room_only_not_hgss_or_author_interior":True,
       "actual_donor_center_facade":DOOR,"hgss_nurse_and_exit_coordinates":[NURSE,EXIT],
       "native_case_visual_standin":"Decades NPC_DPP_PokeCenter_Nurse",
       "not_nurse_dialogue_fanfare_pc_or_battling_and_no_blackout":True,
       "lighthouse_not_mounted":{"actual_exterior_door":LIGHT_DOOR,"street":LIGHT_STREET,
          "diagonal_only_stair_treads":LIGHT_STAIR,"north_component_cells":584,"terrace_component_cells":117,
          "unreachable_both_ways_even_overestimating_ledge_jumps":True,
          "no_original_lighthouse_interior_in_qa_preview":True,"no_fake_access_or_terrain_edits":True},
       "no_olivine_story_flags_no_r40_no_lighthouse_quest":True}

def audit(grids,rows):
    g,d=a.g,grids[CITY]
    edges=[p for p in rows if CITY in (p["from_id"],p["to_id"])]
    REQUIRE(edges==[prev.SOURCE_ROW,prev.EXCLUDED[1]],"Conexões autorais de Olivine mudaram.")
    REQUIRE([g.tile_stack(d,q) for q in (HOME,(14,21),DOOR,(16,21),(15,20),STREET)]==
            [(2687,),(2028,764),(764,),(2030,764),(2021,764),(1126,772)] and
            all(not g.allows(d,q,0) for q in ((14,21),(16,21),(15,20))) and
            [g.walk(d,HOME).get(DOOR),g.walk(d,STREET).get(DOOR),g.walk(d,STREET,(DOOR,)).get(HOME)]==
            [22,1,21],"Fachada ou passeio originais do Centro mudaram.")
    c,t=(g.walk(d,p,overestimate_ledge_jumps=True) for p in (HOME,LIGHT_STREET))
    REQUIRE((len(c),len(t))==(584,117) and set(c).isdisjoint(t) and t.get(LIGHT_DOOR)==1 and
            [g.tile_stack(d,q) for q in (*LIGHT_STAIR,LIGHT_DOOR,LIGHT_STREET)]==
            [(775,440,441)]*3+[(396,),(1126,396)],"A situação da escada e do farol mudou; reauditar.")
    return []

def mount(game,stage,rows,serialize):
    payload,before,old,widths=gold.mount(game,stage,rows,serialize,specs=SPEC,check_geometry=audit,entry=HOME)
    orig=loads(a.o.read(game,a.o.INFOS))
    manifest=json.loads(a.o.read(stage,"johto-stage.json",limit=500_000))
    REQUIRE(not any("LIGHTHOUSE" in r["symbol"].upper() for r in manifest["maps"]),
            "Possível interior fonte do Farol apareceu; reauditar.")
    ids=a.select_pair(a.o.native_claims(game,orig),{r["destination_id"] for r in manifest["maps"]})
    REQUIRE(ids[:1]==old,"Cidade mudou de ID temporário.")
    city,roomid=ids
    rel,nrel=(f"Data/Map{id:03d}.rxdata" for id in ids)
    old_map=loads(payload[rel]); outside=deepcopy(old_map); room=deepcopy(old_map)
    classes,page,_,ruby,marshal,_=a.opening.gate.tools(a.ci.ROOT)
    sys.path.insert(0,str(a.ci.ROOT/"scripts/regions"))
    try:
        from build_johto_violet_stage11 import table_values,tile
    finally:
        sys.path.pop(0)
    tiles=loads(payload[a.o.TILES]); tid=26
    REQUIRE(text(tiles[tid].attrs["@tileset_name"])=="Inside","Tileset stock Inside mudou.")
    _,flags=table_values(tiles[tid].attrs["@passages"].data,dimension=1)
    room.attrs.update({"@width":17,"@height":21,"@tileset_id":tid,"@events":{},"@encounter_list":[],
        "@autoplay_bgm":False,"@autoplay_bgs":False,"@data":RubyData("Table",center.room_data(tile,flags))})
    for key in ("@bgm","@bgs"):
        if isinstance(room.attrs.get(key),RubyObject):
            room.attrs[key].attrs["@name"]=b""
    floor=a.g.Ground(room,tiles)
    REQUIRE([a.g.walk(floor,ARRIVAL,(NURSE,EXIT)).get(STANCE),a.g.walk(floor,STANCE,(NURSE,)).get(EXIT)]==
            LEGS[1:3] and all(a.g.allows(floor,p,0) for p in (NURSE,STANCE,EXIT,ARRIVAL)),
            "Interior proposto não manteve posições fonte.")
    def event(m,i,label,xy,p):
        m.attrs["@events"][i]=ruby("RPG::Event",id=i,name=label.encode(),x=xy[0],y=xy[1],pages=[p])
    entry=page(warp=(roomid,*ARRIVAL),touch=True)
    entry.attrs["@list"][0].attrs["@parameters"][4]=8
    event(outside,1,"JH_OLIVINE_PC_QA_ENTRY",DOOR,entry)
    event(room,1,"JH_OLIVINE_PC_QA_EXIT",EXIT,page(warp=(city,*STREET),touch=True))
    event(room,2,"JH_OLIVINE_PC_QA_NURSE",NURSE,page(script=SCRIPT,sprite=SPRITE))
    REQUIRE({k:v for k,v in outside.attrs.items() if k!="@events"}==
            {k:v for k,v in old_map.attrs.items() if k!="@events"} and a.o.read(game,nrel,optional=True) is None,
            "Exterior alterado fora da porta ou colisão de ID.")
    before[nrel]=None
    for file,item in ((rel,outside),(nrel,room)):
        payload[file]=marshal(item,classes)
        REQUIRE(loads(payload[file])==item,"Sala ou fachada não serializou.")
    info=loads(payload[a.o.INFOS]); idx=deepcopy(info[city])
    REQUIRE(set(info)-set(orig)=={city},"Índice efêmero inesperado.")
    idx.attrs.update({"@name":ROOM.encode(),"@parent_id":city})
    info[roomid]=idx; payload[a.o.INFOS]=serialize(info)
    REQUIRE(loads(payload[a.o.INFOS])==info,"Índice da sala não serializou.")
    return payload,before,ids,widths

def additional_files(game):
    c=PRIOR["native_olivine_north_waypoint_not_replayed"]
    REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{prev.RUBY}")==c["harness_git_blob"],
            "Recibo Olivine norte fora da revisão.")
    rel="Data/Scripts.rxdata"
    REQUIRE(a.ci.run_git(game,"rev-parse",f"{a.preview.BASE_REV}:{rel}")==prev.SCRIPT_BLOB and
            a.ci.run_git(game,"hash-object","--no-filters",rel)==prev.SCRIPT_BLOB,
            "Recepção stock fora da revisão.")
    return center.additional_files(game)

def regional_pbs(ids):
    c,r=ids
    return {a.LOCAL_PBS_METADATA:f"[{c:03d}]\nName = {SPEC[0][2]}\nOutdoor = true\n[{r:03d}]\nName = {ROOM}\nOutdoor = false\n".encode()}

def preserve_tables(old,new,om,nm,ids):
    REQUIRE(isinstance(old,list) and new==old and not any({l[0],l[3]}&set(ids) for l in old),
            "Olivine não pode abrir conexões extras.")
    REQUIRE(set(nm)==set(om)|set(ids) and all(nm.get(p)==row for p,row in om.items()) and
            [(text(nm[i].attrs["@real_name"]),nm[i].attrs["@outdoor_map"]) for i in ids]==
            [(SPEC[0][2],True),(ROOM,False)],"Metadados originais ou da sala alterados.")

def config(token,ids):
    REQUIRE(re.fullmatch(r"[0-9a-f]{24}",token),"Token inválido.")
    return f"JOHTO_OLIVINE_CENTER_CONFIG_V1\n{token}\n{ids[0]},{ids[1]}\n".encode()

def proof(raw,token,ids):
    REQUIRE(len(raw)<1200 and raw.endswith(b"\n"),"Recibo inválido.")
    lines=raw.decode("ascii").splitlines()
    REQUIRE(len(lines)==11 and lines[:2]==["JOHTO_OLIVINE_CENTER_RESULT_V1",token] and
        all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",s) for s in lines[2:]),"Wire inválido.")
    c,r=ids
    expected=[[c,*HOME],LEGS,[c,*DOOR,r,*ARRIVAL],[r,*STANCE],[2,1,1,2,2,0,0,0],[r,*STANCE,8],
              [r,*EXIT,c,*STREET],[c,*HOME],[STEPS,STEPS,0,0]]
    REQUIRE([list(map(int,l.split(","))) for l in lines[2:]]==expected,
            "Motor não comprovou caminho, cura nativa e retorno com checkpoint preservado.")
    return {"physical_walk_legs":LEGS,"native_walk_callbacks":STEPS,"center_player_touch_transfers":2,
            "center_native_nurse_action_button":1,"native_healed_party_members":2,
            "native_recovered_fainted_members":1,"native_cleared_status_members":1,
            "native_restored_depleted_pp_members":2,"native_checkpoint_registered":True,
            "checkpoint_same_after_outdoor_return":True,"synthetic_autosaves":0}

if __name__=="__main__":
    try: gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto Centro de Olivine não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
