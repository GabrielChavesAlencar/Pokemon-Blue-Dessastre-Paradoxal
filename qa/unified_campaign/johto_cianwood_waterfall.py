"""Scoped Cianwood gym clean-room winch and original pre-battle checkpoints."""
from copy import deepcopy
import json,re,struct,subprocess,sys
from qa.unified_campaign import johto_cianwood_gym_cold as prev
from server.ruby_marshal import RubyData,RubyObject,loads,text

a,gold,REQUIRE=prev.a,prev.gold,prev.REQUIRE
CITY,SPEC,SOURCE_ROW,CONNECTION_COUNT=prev.CITY,prev.SPEC,None,0
RUBY="qa/unified_campaign/JohtoCianwoodWaterfallCheck.rb"
HARNESS="Data/blue-johto-cianwood-waterfall.rb"
MODULE="JohtoCianwoodWaterfallCheck"
SCHEMA=67
STATUS="WINDOWS_REGIONAL_JOHTO_CIANWOOD_NATIVE_WINCH_AND_CHUCK_PRE_BATTLE_GUARDS_PASSED_NOT_RELEASE_APPROVED"
PHASES=("CIANWOOD_WINCH_ORIGINAL_FACADE","CIANWOOD_CHUCK_NATIVE_WATERFALL_STILL_ON",
        "CIANWOOD_WINCH_DECLINE_CONFIRM_REPEAT","CIANWOOD_CHUCK_NATIVE_NO_TRAINER_BACKEND_RETURN")
HOME,DOOR,STREET=(38,37),prev.THRESHOLD,prev.PORCH
CHUCK,STANCE,EXIT,ARRIVAL=(13,10),(13,11),(13,19),(13,18)
WINCH,WINCH_STAND=(10,2),(10,3)
WATER=((13,8),(13,9))
WATER_TILE,CONTROL_TILE=96,1993
DIMS=(25,21)
LEGS=[25,7,11,11,8,24]
STEPS=sum(LEGS)
ROOM="Cianwood Gym Waterfall Clean-Room QA"
SPRITE="NPC_HGSS_Chuck"
CALL="JohtoCianwoodWaterfallCheck.native_chuck"
TURN="JohtoCianwoodWaterfallCheck.native_winch"
HELPER="qa/unified_campaign/JohtoOlivineLighthouse2FCleanCheck.rb"
HELPER_BLOB="77973da0883d24e510468b57d3f34b0cbefe4181"
PINS={"Data/Scripts.rxdata":"0b86c9e18e2cfbda692d6d1ce3c3e5bf178f6c35",
      "Graphics/Tilesets/Inside.png":"a100dfb30a821539cb4d9b7c78aa7ff96044c327",
      "Graphics/Autotiles/Waterfall2.png":"892bde44f2c1ac59d1fb9699d3c68b7a0bb0fe4d",
      "Graphics/Characters/NPC_HGSS_Chuck.png":"086d0e56e504a001a394c2e1038a489c13a52c1e"}
PRIOR={"native_v50_faithful_exterior_and_cold_chuck":{
          "run":46803998379,"job":143197292149,"commit":"b304e48e6c0c250293735446704936a9e31d9381",
          "harness":prev.RUBY,"harness_git_blob":"e19deb93c399a7666bfaa803e516b9aa075638ba","marker":prev.STATUS},
       "native_v54_cianwood_arrival_only":{
          "run":46812645862,"job":143226463163,"commit":"d148896342dafedd8f4502a0ac4e4dc1f561da93",
          "harness":"qa/unified_campaign/JohtoCianwoodStoryArrivalCheck.rb",
          "harness_git_blob":"0d3cb726b7b9d3dba3d2918b08848e32602bfaa5",
          "marker":"WINDOWS_REGIONAL_JOHTO_CIANWOOD_NATIVE_DOCK_AND_AUTHORED_ARRIVAL_PASSED_NOT_RELEASE_APPROVED"},
       "native_v36_fog_only":{"run":46767090158,"job":143070581895,
          "commit":"ec40636570cb16a533b18dfaa2ed4b5d625debbc",
          "harness":"qa/unified_campaign/JohtoEcruteakMortyCheck.rb",
          "harness_git_blob":"7bb85c12624bafdd82e6ceaf5944b3b5c70963e1"}}
SCOPE={"route34_started_on_previously_verified_apron":False,
       "native_cianwood_dock_and_original_geometry_now_candidate_door":DOOR,
       "hgss_references_coordinates_logic_only_not_original_interior":{
         "135_T24GYM0101.json":"0bc18aee22c403dcc15448630167a202f3611b0c",
         "scr_seq_0877_T24GYM0101.s":"9c41fce98ecc8ded6fbd3f5bf31420698759bee3",
         "msg_0574_T24GYM0101.json":"baf9a178162f987e9164f1819fc216f1f347614a",
         "src/field/gymmick/cianwood.c":"9e4d23f97cec4a63292d3daf9d5845c80a818a35"},
       "exact_hgss_positions_winching_chuck_exit":[WINCH,CHUCK,EXIT],
       "stock_static_autotile_becomes_hidden_after_accepted_callback_not_cutscene_or_collision_change":WATER,
       "stock_control_marker_not_original_winch_model":CONTROL_TILE,
       "only_exact_cianwood_arrival_and_fog_reconstituted":True,
       "no_trainers_battle_storm_fly_mineral_or_new_persistent_flags_other_than_winch":True}

def room_data(tile,flags):
    w,h=DIMS; data=[0]*(w*h*3)
    def put(x,y,z,value):
        REQUIRE(0<=value<len(flags),"Tile stock inválido.")
        data[x+w*(y+h*z)]=value
    for y in range(h):
        for x in range(w):
            wall=x in (0,w-1) or y in (0,h-1)
            put(x,y,0,tile(190,0) if wall else tile(88,(x+y)%2))
            if y==1 and 0<x<w-1:
                put(x,y,1,tile(191,3))
    for x,y in WATER:
        put(x,y,2,WATER_TILE)
    put(*WINCH,0,tile(239,1))
    put(*EXIT,0,1092)
    return struct.pack("<5I",3,w,h,3,len(data))+struct.pack(f"<{len(data)}H",*data)

def audit(grids,rows):
    prev.audit(grids,rows)
    g,d=a.g,grids[CITY]
    REQUIRE([g.walk(d,HOME).get(DOOR),g.walk(d,STREET,(DOOR,)).get(HOME)]==[25,24],
            "Cais até fachada/retorno mudou.")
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
    REQUIRE(text(tiles[tid].attrs["@tileset_name"])=="Inside" and
        text(tiles[tid].attrs["@autotile_names"][1])=="Waterfall2","Tileset stock Inside mudou.")
    _,flags=table_values(tiles[tid].attrs["@passages"].data,dimension=1)
    room.attrs.update({"@width":DIMS[0],"@height":DIMS[1],"@tileset_id":tid,"@events":{},"@encounter_list":[],
        "@autoplay_bgm":False,"@autoplay_bgs":False,"@data":RubyData("Table",room_data(tile,flags))})
    for key in ("@bgm","@bgs"):
        if isinstance(room.attrs.get(key),RubyObject):
            room.attrs[key].attrs["@name"]=b""
    floor=a.g.Ground(room,tiles)
    blocked=(CHUCK,WINCH,EXIT)
    REQUIRE([a.g.walk(floor,f,blocked if q!=EXIT else (CHUCK,WINCH)).get(q)
       for f,q in ((ARRIVAL,STANCE),(STANCE,WINCH_STAND),(WINCH_STAND,STANCE),(STANCE,EXIT))]==LEGS[1:5] and
       all(a.g.allows(floor,p,0) for p in (CHUCK,STANCE,EXIT,ARRIVAL,WINCH_STAND)),
       "Interior proposto não manteve posições fonte.")
    def event(m,i,label,xy,p):
        m.attrs["@events"][i]=ruby("RPG::Event",id=i,name=label.encode(),x=xy[0],y=xy[1],pages=[p])
    entry=page(warp=(roomid,*ARRIVAL),touch=True)
    entry.attrs["@list"][0].attrs["@parameters"][4]=8
    event(outside,1,"JH_CIANWOOD_CHUCK_QA_ENTRY",DOOR,entry)
    event(room,1,"JH_CIANWOOD_CHUCK_QA_EXIT",EXIT,page(warp=(city,*STREET),touch=True))
    event(room,2,"JH_CIANWOOD_CHUCK_QA_CHUCK",CHUCK,page(script=CALL,sprite=SPRITE))
    winch=page(script=TURN)
    winch.attrs["@graphic"].attrs["@tile_id"]=CONTROL_TILE
    event(room,3,"JH_CIANWOOD_CHUCK_QA_WINCH",WINCH,winch)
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
    for p in PRIOR.values():
        REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{p['harness']}")==p["harness_git_blob"],
                "Recibo de fachada, desembarque ou Fog mudou.")
    REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{HELPER}")==HELPER_BLOB,
            "Helper nativo de porta mudou.")
    for rel,sha in PINS.items():
        REQUIRE(a.ci.run_git(game,"rev-parse",f"{a.preview.BASE_REV}:{rel}")==sha and
                a.ci.run_git(game,"hash-object","--no-filters",rel)==sha,"Arte/base stock mudou.")
    read=subprocess.run(["git","cat-file","blob",HELPER_BLOB],cwd=a.ci.ROOT,capture_output=True,
                        check=True,timeout=10).stdout
    REQUIRE(0<len(read)<8000,"Helper de porta inválido.")
    return {**prev.additional_files(game),"Data/blue-johto-lighthouse-2f-v57-verified.rb":read}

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
    return f"JOHTO_CIANWOOD_WATERFALL_CONFIG_V1\n{token}\n{ids[0]},{ids[1]}\n".encode()

def proof(raw,token,ids):
    REQUIRE(len(raw)<1400 and raw.endswith(b"\n"),"Recibo inválido.")
    ls=raw.decode("ascii").splitlines(); c,r=ids
    REQUIRE(len(ls)==13 and ls[:2]==["JOHTO_CIANWOOD_WATERFALL_RESULT_V1",token] and
        all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",x) for x in ls[2:]),"Wire inválido.")
    exp=[[c,*HOME],LEGS,[c,*DOOR,r,*ARRIVAL],[r,*STANCE,8,*CHUCK],[r,*WINCH_STAND,8,*WINCH],
         [0,0,0,1,0,0],[0,1],[96,96,0,0],[1,1,0,0,3],[r,*EXIT,c,*STREET],[STEPS,STEPS,0,0,0]]
    REQUIRE([list(map(int,row.split(","))) for row in ls[2:]]==exp,
            "Portas, recusas, guincho ou escopo de combate não comprovados.")
    return {"native_gym_candidate_ingress_egress":2,"native_chuck_actions_no_battle":2,"native_winch_actions":3,
            "original_waterfall_off_once":True,"native_battle_backend_refused":True,"storm_earned":False,
            "native_steps":STEPS,"synthetic_autosaves":0}

if __name__=="__main__":
    try: gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto guincho de Cianwood não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
