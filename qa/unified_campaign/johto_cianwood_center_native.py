"""Original Cianwood Center facade and bounded source-coordinate clean-room recovery."""
from copy import deepcopy
import json
import re
import subprocess
import sys

from qa.unified_campaign import johto_cianwood_r41_dock as prev
from qa.unified_campaign import johto_goldenrod_center as center
from server.ruby_marshal import RubyData,RubyObject,loads,text

a,gold,REQUIRE=prev.a,prev.gold,prev.REQUIRE
CITY=prev.CITY
SPEC=(prev.SPEC[0],)
SOURCE_ROW=None
CONNECTION_COUNT=0
HOME,DOOR,STREET=prev.HOME,(31,46),(31,47)
NURSE,STANCE,EXIT,ARRIVAL=center.NURSE,center.STANCE,center.EXIT,center.ARRIVAL
LEGS=[17,6,7,16]
STEPS=46
STOCK_SCRIPT_BLOB="0b86c9e18e2cfbda692d6d1ce3c3e5bf178f6c35"
ROOM="Cianwood Pokemon Center Clean-Room QA"
SPRITE,SCRIPT,STOCK_ART=center.SPRITE,center.EVENT_SCRIPT,center.STOCK_ART
HARNESS="Data/blue-johto-cianwood-center-native.rb"
RUBY="qa/unified_campaign/JohtoCianwoodCenterNativeCheck.rb"
MODULE="JohtoCianwoodCenterNativeCheck"
SCHEMA=49
STATUS="WINDOWS_REGIONAL_JOHTO_CIANWOOD_CENTER_NATIVE_HEAL_AND_CHECKPOINT_PASSED_NOT_RELEASE_APPROVED"
PHASES=("CIANWOOD_CENTER_NATIVE_FACADE","CIANWOOD_CENTER_NATIVE_DAMAGED_PARTY",
        "CIANWOOD_CENTER_NATIVE_NURSE_HEAL_AND_CHECKPOINT","CIANWOOD_CENTER_NATIVE_OUTDOOR_RETURN")
ORIGINS={
    "src/data/map_headers.h":"052e216165f67f5dd0dc5b38f09603853d8c48d4",
    "files/fielddata/eventdata/zone_event/072_T24.json":"b063e77d4555a6e4f1570f1d9ce2c5a51c83164e",
    "files/fielddata/eventdata/zone_event/222_T24PC0101.json":"d118332202b90cb45b5a79754a7114b59dfd9ce9",
    "files/fielddata/script/scr_seq/scr_seq_0878_T24PC0101.s":"72553fdb22bf5c6a53e78a6fcaf8e1446b8e81ef",
}
PRIOR={"native_cianwood_dock_arrival_not_replayed":{"run":46799152601,"job":143180820864,
       "commit":"f5e7a576a9d7bfa9d43ccbc6eb0e027b65d4dc48","harness_git_blob":"3bd66890e784f773b7711d6141fda9277832444a",
       "marker":prev.STATUS}}
SCOPE={"route34_started_on_previously_verified_apron":False,"starts_on_native_cianwood_dock":True,
       "source_references":{center.ORIGIN+p:v for p,v in ORIGINS.items()},
       "original_donor_exterior_exact_terrain_and_facade":DOOR,
       "original_donor_has_no_events_no_interior":True,
       "player_touch_door_is_qa_overlay_not_original_actor":True,
       "clean_room_healing_room_only_not_hgss_or_author_interior":True,
       "hgss_nurse_and_exit_coordinates":[NURSE,EXIT],
       "native_case_visual_standin":"Decades NPC_DPP_PokeCenter_Nurse",
       "no_persistent_save_or_teleport_checkpoint_test_only_registration":True,
       "no_tentacool_gift_basement_pc_pharmacy_chuck_or_story":True}

def audit(grids,rows):
    g,d=a.g,grids[CITY]
    edges=[p for p in rows if CITY in (p["from_id"],p["to_id"])]
    REQUIRE(edges==[prev.SOURCE_ROW],"Conexões autorais de Cianwood mudaram.")
    REQUIRE([g.tile_stack(d,q) for q in (HOME,(30,46),DOOR,(32,46),(31,45),STREET)]==
            [(1023,396),(2028,513),(513,),(2030,513),(2021,513),(1126,513)] and
            all(not g.allows(d,q,0) for q in ((30,46),(32,46),(31,45))) and
            [g.walk(d,HOME).get(DOOR),g.walk(d,STREET).get(DOOR),g.walk(d,STREET,(DOOR,)).get(HOME)]==
            [17,1,16],"Fachada restaurada ou passeio não corresponde ao Centro de Cianwood.")
    return []

def mount(game,stage,rows,serialize):
    payload,before,old,widths=gold.mount(game,stage,rows,serialize,specs=SPEC,check_geometry=audit,entry=HOME)
    orig=loads(a.o.read(game,a.o.INFOS))
    manifest=json.loads(a.o.read(stage,"johto-stage.json",limit=500_000))
    REQUIRE([s["symbol"] for s in manifest["maps"] if "CIANWOOD" in s["symbol"]]==[SPEC[0][1]],
            "Possível interior original de Cianwood apareceu; reauditar.")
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
    event(outside,1,"JH_CIANWOOD_PC_QA_ENTRY",DOOR,entry)
    event(room,1,"JH_CIANWOOD_PC_QA_EXIT",EXIT,page(warp=(city,*STREET),touch=True))
    event(room,2,"JH_CIANWOOD_PC_QA_NURSE",NURSE,page(script=SCRIPT,sprite=SPRITE))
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
    c=PRIOR["native_cianwood_dock_arrival_not_replayed"]
    REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{prev.RUBY}")==c["harness_git_blob"],
            "Recibo do cais Cianwood fora da revisão.")
    rel="Data/Scripts.rxdata"
    REQUIRE(a.ci.run_git(game,"rev-parse",f"{a.preview.BASE_REV}:{rel}")==STOCK_SCRIPT_BLOB and
            a.ci.run_git(game,"hash-object","--no-filters",rel)==STOCK_SCRIPT_BLOB,
            "Recepção stock fora da revisão.")
    return center.additional_files(game)

def regional_pbs(ids):
    c,r=ids
    return {a.LOCAL_PBS_METADATA:f"[{c:03d}]\nName = {SPEC[0][2]}\nOutdoor = true\n[{r:03d}]\nName = {ROOM}\nOutdoor = false\n".encode()}

def preserve_tables(old,new,om,nm,ids):
    REQUIRE(isinstance(old,list) and new==old and not any({l[0],l[3]}&set(ids) for l in old),
            "Cianwood não pode abrir conexões extras.")
    REQUIRE(set(nm)==set(om)|set(ids) and all(nm.get(p)==row for p,row in om.items()) and
            [(text(nm[i].attrs["@real_name"]),nm[i].attrs["@outdoor_map"]) for i in ids]==
            [(SPEC[0][2],True),(ROOM,False)],"Metadados originais ou da sala alterados.")

def config(token,ids):
    REQUIRE(re.fullmatch(r"[0-9a-f]{24}",token),"Token inválido.")
    return f"JOHTO_CIANWOOD_CENTER_CONFIG_V1\n{token}\n{ids[0]},{ids[1]}\n".encode()

def proof(raw,token,ids):
    REQUIRE(len(raw)<1200 and raw.endswith(b"\n"),"Recibo inválido.")
    lines=raw.decode("ascii").splitlines()
    REQUIRE(len(lines)==11 and lines[:2]==["JOHTO_CIANWOOD_CENTER_RESULT_V1",token] and
        all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",s) for s in lines[2:]),"Wire inválido.")
    c,r=ids
    expected=[[c,*HOME],LEGS,[c,*DOOR,r,*ARRIVAL],[r,*STANCE],[2,1,1,2,2,0,0,0],[r,*STANCE,8],
              [r,*EXIT,c,*STREET],[c,*HOME],[STEPS,STEPS,0,0]]
    REQUIRE([list(map(int,l.split(","))) for l in lines[2:]]==expected,
            "Motor não comprovou caminho, cura nativa e retorno com checkpoint preservado.")
    return {"physical_walk_legs":LEGS,"native_walk_callbacks":STEPS,"center_player_touch_transfers":2,
            "center_native_nurse_action_button":1,"native_healed_party_members":2,
            "native_recovered_fainted_members":1,"native_cleared_status_members":1,
            "native_restored_depleted_pp_members":2,"native_checkpoint_registered":True,"original_exterior":True,
            "door_events_and_recovery_room_clean_room_qa":True,"persistent_save_written":False,
            "checkpoint_same_after_outdoor_return":True,"synthetic_autosaves":0}

if __name__=="__main__":
    try: gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto Centro de Cianwood não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
