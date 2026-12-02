"""Candidate Olivine Gym foyer: original two prerequisite checks and native doors."""
from copy import deepcopy
import json,re,struct,subprocess,sys
from qa.unified_campaign import johto_olivine_gym_cold as prev
from server.ruby_marshal import RubyData,RubyObject,loads,text

a,gold,REQUIRE=prev.a,prev.gold,prev.REQUIRE
SPEC,CONNECTION_COUNT,SOURCE_ROW=prev.SPEC,0,None
CITY=prev.CITY
HOME,DOOR,PORCH=prev.HOME,prev.THRESHOLD,prev.PORCH
EXIT,LAND=(6,27),(6,26)
BARRIER,BARRIER_STAND=(6,23),(6,24)
DIM=(13,29)
ROOM="Olivine Gym South Foyer Clean-Room QA"
LEGS=[13,1,1,1,1,1,2,3,1,1,13]
RUBY="qa/unified_campaign/JohtoOlivineGymEntryCheck.rb"
HARNESS="Data/blue-johto-olivine-gym-entry.rb"
MODULE="JohtoOlivineGymEntryCheck"
CALL=MODULE+".native_gate"
SCHEMA=69
STATUS="WINDOWS_REGIONAL_JOHTO_OLIVINE_NATIVE_GYM_CURE_AND_STORM_GATED_FOYER_PASSED_NOT_RELEASE_APPROVED"
PHASES=("OLIVINE_GYM_CANDIDATE_NATIVE_APPROACH","OLIVINE_GYM_REFUSES_CURE_ONLY",
        "OLIVINE_GYM_REFUSES_STORM_ONLY","OLIVINE_GYM_BOTH_FIRST_NATIVE_ENTRY",
        "OLIVINE_GYM_REENTRY_WITHOUT_DUPLICATE_AND_RETURN")
HELPER="qa/unified_campaign/JohtoOlivineLighthouse2FCleanCheck.rb"
HELPER_BLOB="77973da0883d24e510468b57d3f34b0cbefe4181"
PINS={"Graphics/Tilesets/Inside.png":"a100dfb30a821539cb4d9b7c78aa7ff96044c327",
      "Data/Scripts.rxdata":"0b86c9e18e2cfbda692d6d1ce3c3e5bf178f6c35"}
PRIOR={"actual_v43_original_exterior":{
       "run":46789828476,"job":143149117185,"commit":"6db283c195f16b462b17ba010c7daa6380fcad2e",
       "harness":prev.RUBY,"harness_git_blob":"d353822926607411854d3357513d739568712550","marker":prev.STATUS},
       "only_reconstituted_ampharos_cure_from_native_v66":{
       "run":46839089144,"job":143314786871,"commit":"3d27d2bcc8f3b3300c142a4f0e5bce171e299539",
       "harness":"qa/unified_campaign/JohtoOlivineAmpharosCureCheck.rb",
       "harness_git_blob":"594ac5c80dfdc68d394d0e11049428097851cecc",
       "marker":"WINDOWS_REGIONAL_JOHTO_LIGHTHOUSE_NATIVE_MEDICINE_CONSUMED_AND_AMPHAROS_CURE_ONCE_PASSED_NOT_RELEASE_APPROVED"},
       "only_reconstituted_regional_storm_from_native_v68_1":{
       "run":46846228280,"job":143339104794,"commit":"855bd2d299af9fe3206326f8c1fb57ed00481379",
       "harness":"qa/unified_campaign/JohtoCianwoodChuckCheck.rb",
       "harness_git_blob":"80751a843c6aee8d42c622125db8394d7bb3f301",
       "marker":"WINDOWS_REGIONAL_JOHTO_CIANWOOD_NATIVE_CHUCK_TWO_KOS_AND_REGIONAL_STORM_PASSED_NOT_RELEASE_APPROVED"}}
SCOPE={"route34_started_on_previously_verified_apron":False,
       "original_donor_exterior_geometry_candidate_player_touch_threshold":DOOR,
       "same_native_geometry_and_no_original_exterior_lock_claim":True,
       "source_coordinates_only_not_full_hgss_room":{
          "074_T26.json":"cd01a12eaa7fb6824db129e47dfb313bb15e8d5b",
          "134_T26GYM0101.json":"d783ecb187c5c586c51e409954f87c8f548701ac",
          "scr_seq_0913_T26GYM0101.s":"14340c49d68d04ac4f4427317a5844cea2dbe294",
          "original_exterior":[269,238],"inside_exit":EXIT,"upper_scene_not_mounted":BARRIER[1]},
       "separate_synthetic_states_for_cure_only_storm_only_and_both":True,
       "qa_reentry_honors_original_one_time_flag_not_a_new_reward":True,
       "sealed_upper_foyer_empty_no_actors_battle_mineral_fly_or_release":True}

def room_data(tile):
    w,h=DIM
    cells=[0]*(w*h*3)
    for y in range(h):
        for x in range(w):
            cells[x+w*y]=tile(88,(x+y)%2) if y in range(24,28) and 4<=x<=8 else tile(190,0)
    cells[EXIT[0]+w*EXIT[1]]=1092
    cells[BARRIER[0]+w*(BARRIER[1]+2*h)]=2297
    return struct.pack("<5I",3,w,h,3,len(cells))+struct.pack(f"<{len(cells)}H",*cells)

def mount(game,stage,rows,serialize):
    payload,before,old,widths=prev.mount(game,stage,rows,serialize)
    orig=loads(a.o.read(game,a.o.INFOS))
    meta=json.loads(a.o.read(stage,"johto-stage.json",limit=500_000))
    REQUIRE(not any("OLIVINE" in x["symbol"] and "GYM" in x["symbol"] for x in meta["maps"]),
            "Interior autoral apareceu; reauditar antes de reconstruir.")
    ids=a.select_pair(a.o.native_claims(game,orig),{x["destination_id"] for x in meta["maps"]},count=2)
    REQUIRE(ids[:1]==old,"A cidade mudou de slot efêmero.")
    city,room=ids; exterior,inside=(f"Data/Map{i:03d}.rxdata" for i in ids)
    raw=loads(payload[exterior]); out=deepcopy(raw); home=deepcopy(raw)
    classes,page,_,ruby,marshal,_=a.opening.gate.tools(a.ci.ROOT)
    tiles=loads(payload[a.o.TILES]); tid=26
    REQUIRE(text(tiles[tid].attrs["@tileset_name"])=="Inside" and a.o.read(game,inside,optional=True) is None,
            "Paleta stock ou slot descartável fora do alvo.")
    sys.path.insert(0,str(a.ci.ROOT/"scripts/regions"))
    try:
        from build_johto_violet_stage11 import tile
    finally:
        sys.path.pop(0)
    home.attrs.update({"@width":DIM[0],"@height":DIM[1],"@tileset_id":tid,"@events":{},"@encounter_list":[],
                       "@autoplay_bgm":False,"@autoplay_bgs":False,"@data":RubyData("Table",room_data(tile))})
    for key in ("@bgm","@bgs"):
        if isinstance(home.attrs.get(key),RubyObject):home.attrs[key].attrs["@name"]=b""
    g=a.g; floor=g.Ground(home,tiles)
    REQUIRE(len(g.walk(floor,LAND))==20 and not g.allows(floor,BARRIER,0) and
       [g.walk(floor,p,(EXIT,) if q!=EXIT else ()).get(q) for p,q in
        ((LAND,BARRIER_STAND),(BARRIER_STAND,EXIT),(LAND,EXIT))]==[2,3,1],"Vestíbulo abriu outra ala.")
    p=out.attrs["@events"][1].attrs["@pages"][0].attrs
    REQUIRE(p["@trigger"]==1 and [v.attrs["@code"] for v in p["@list"]]==[355,0] and
        p["@list"][0].attrs["@parameters"]==[prev.CALL.encode()],"Gatilho V43 não corresponde.")
    def cmd(code,indent,*args):
        return ruby("RPG::EventCommand",code=code,indent=indent,parameters=list(args))
    p["@list"]=[cmd(111,0,12,CALL.encode()),cmd(201,1,0,room,*LAND,8,0),cmd(0,1),cmd(412,0),cmd(0,0)]
    home.attrs["@events"][1]=ruby("RPG::Event",id=1,name=b"JH_OLIVINE_GYM_FOYER_QA_EXIT",x=EXIT[0],y=EXIT[1],
                                    pages=[page(warp=(city,*PORCH),touch=True)])
    REQUIRE(all(out.attrs[k]==v for k,v in raw.attrs.items() if k!="@events"),"Exterior autoral mudou.")
    before[inside]=None
    for path,m in ((exterior,out),(inside,home)):
        payload[path]=marshal(m,classes)
        REQUIRE(loads(payload[path])==m,"Mapas não serializaram.")
    maps=loads(payload[a.o.INFOS]); idx=deepcopy(maps[city])
    REQUIRE(set(maps)-set(orig)=={city},"Índice efêmero incorreto.")
    idx.attrs.update({"@name":ROOM.encode(),"@parent_id":city})
    maps[room]=idx; payload[a.o.INFOS]=serialize(maps)
    REQUIRE(loads(payload[a.o.INFOS])==maps,"Índice não serializou.")
    return payload,before,ids,widths

def additional_files(game):
    for p in PRIOR.values():
        REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{p['harness']}")==p["harness_git_blob"],
                "Recibo antecedente fora da revisão.")
    REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{HELPER}")==HELPER_BLOB,"Helper mudou.")
    for path,sha in PINS.items():
        REQUIRE(a.ci.run_git(game,"rev-parse",f"{a.preview.BASE_REV}:{path}")==sha and
                a.ci.run_git(game,"hash-object","--no-filters",path)==sha,"Dados ou arte stock mudaram.")
    helper=subprocess.run(["git","cat-file","blob",HELPER_BLOB],cwd=a.ci.ROOT,capture_output=True,
                          check=True,timeout=10).stdout
    REQUIRE(0<len(helper)<8000,"Helper fora da revisão.")
    return {**prev.additional_files(game),"Data/blue-johto-lighthouse-2f-v57-verified.rb":helper}

def regional_pbs(ids):
    c,r=ids
    return {a.LOCAL_PBS_METADATA:f"[{c:03d}]\nName = {SPEC[0][2]}\nOutdoor = true\n[{r:03d}]\nName = {ROOM}\nOutdoor = false\n".encode()}

def preserve_tables(old,new,om,nm,ids):
    REQUIRE(isinstance(old,list) and new==old and not any({v[0],v[3]}&set(ids) for v in old) and
            set(nm)==set(om)|set(ids) and all(nm.get(k)==v for k,v in om.items()) and
            [(text(nm[i].attrs["@real_name"]),nm[i].attrs["@outdoor_map"]) for i in ids]==[(SPEC[0][2],True),(ROOM,False)],
            "Conexões ou metadados globais mudaram.")

def config(token,ids):
    REQUIRE(re.fullmatch(r"[0-9a-f]{24}",token),"Token inválido.")
    return f"JOHTO_OLIVINE_GYM_ENTRY_CONFIG_V1\n{token}\n{ids[0]},{ids[1]}\n".encode()

def proof(raw,token,ids):
    REQUIRE(len(raw)<1400 and raw.endswith(b"\n"),"Recibo inválido.")
    ls=raw.decode("ascii").splitlines(); c,r=ids
    REQUIRE(len(ls)==13 and ls[:2]==["JOHTO_OLIVINE_GYM_ENTRY_RESULT_V1",token] and
        all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",v) for v in ls[2:]),"Wire inválido.")
    exp=[[c,*HOME],LEGS,[1,0,0,0,0,1,0,0,1,1,1,1,1,1,0,1],
         [c,*DOOR,0,c,*DOOR,0],[c,*DOOR,r,*LAND],[r,*BARRIER_STAND,8,*BARRIER,0],
         [r,*EXIT,c,*PORCH],[c,*DOOR,r,*LAND],[r,*EXIT,c,*PORCH],
         [1,3,1,1,0,0],[39,38,1,0,0]]
    REQUIRE([list(map(int,row.split(","))) for row in ls[2:]]==exp,
        "Recusas independentes, entrada original única ou saída não comprovadas.")
    return {"native_two_independent_single_prerequisite_refusals":True,"actual_gym_entrance_flag_once":True,
            "native_two_clean_room_foyer_visits_and_returns":True,"upper_hall_physically_closed":True,
            "native_steps":38,"native_bumps":1,"no_battle_mineral_or_release":True,"synthetic_autosaves":0}

if __name__=="__main__":
    try: gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto entrada Olivine não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
