"""V30: actual donor Gym façade, isolated HGSS-referenced vestibule only."""
from copy import deepcopy
import json
import re
import struct
import subprocess
import sys
from qa.unified_campaign import johto_burned_b1f_awakening as prev
from server.ruby_marshal import RubyData, RubyObject, loads, text

v26=prev.prev.old
a,gold,REQUIRE=v26.a,v26.gold,v26.REQUIRE
SPEC,CONNECTION_COUNT,SOURCE_ROW=v26.SPEC,0,None
RUBY="qa/unified_campaign/JohtoEcruteakGymVestibuleCheck.rb"
HARNESS="Data/blue-johto-ecruteak-gym-vestibule.rb"
MODULE="JohtoEcruteakGymVestibuleCheck"
STATUS="WINDOWS_REGIONAL_JOHTO_ECRUTEAK_GYM_NATIVE_VESTIBULE_AND_FIRST_GUARD_PASSED_NOT_RELEASE_APPROVED"
SCHEMA=30
V29_BLOB="8c7883892450d580b99a2c7ba821fbfa1f6334fd"
PRIOR={**prev.PRIOR,"native_b1f_awakening":{"run":46739171633,"job":142971250753,
        "commit":"28e447910a145a26731637c03b8e3e61965cdd94","harness_git_blob":V29_BLOB,"marker":prev.STATUS}}
PHASES=("ECRUTEAK_GYM_NATIVE_FACADE_FIRST","ECRUTEAK_GYM_FIRST_NATIVE_EJECTION",
        "ECRUTEAK_GYM_PREAWAKENING_REENTRY_NO_DUPLICATE","ECRUTEAK_GYM_AFTER_AWAKENING_FRESH_NATIVE_ENTRY",
        "ECRUTEAK_GYM_POSTAWAKENING_NATIVE_CHECKPOINT","ECRUTEAK_GYM_NATIVE_RETURN")
HOME=v26.HOME
DOOR,STREET=(25,55),(25,56)
EXIT,LAND,GUARD_AT,POINT=(16,53),(16,52),(16,51),(16,50)
DIM=(22,55)
ROOM="Ecruteak Gym Vestibule QA"
STOCK="Graphics/Tilesets/Inside.png"
STOCK_BLOB="a100dfb30a821539cb4d9b7c78aa7ff96044c327"
RULE='!$game_self_switches[[$game_map.map_id,2,"A"]] && BlueJohtoEcruteak.progress&.fetch("burned_tower_beasts_awakened",false)!=true'
EARLY=[17,1,1,1,1,2]
AFTER=[17,1,1,1,1,2,17]
SCOPE={"source_topology_references":{**prev.SCOPE["source_topology_references"],
    **{v26.PREV.ORIGIN+"files/fielddata/"+p:h for p,h in {
       "eventdata/zone_event/077_T27GYM0101.json":"5cac2d015c6848cc83dca86c5d477224eae860cc",
       "script/scr_seq/scr_seq_0922_T27GYM0101.s":"2975726230cfa83d563f17c918bd11f6f94fa64e",
       "script/scr_seq/scr_seq_0695_T27GYM0101_hdr.s":"c1d4796f2e8967523dcccf69831ae1eb8e28755d"}.items()}},
    "route34_started_on_previously_verified_apron":False,
    "author_gym_facade_xy":list(DOOR),"hgss_city_gym_warp_xz":[376,183],"hgss_gym_exit_xz":list(EXIT),
    "hgss_first_guard_value_transition_0_to_1_vs_b1f_awakening_2":True,
    "guard_is_clean_room_timing_and_native_ejection_not_hgss_npc_or_cutscene":True,
    "ejection_and_exit_use_authored_city_sidewalk_instead_of_hgss_world_xz":True,
    "clean_room_vestibule_only_not_hgss_gym_import":True,
    "two_separate_new_games_plain_ecruteak_silver_seeded_prior_receipts_only":True,
    "no_gym_trainers_morty_fog_tm30_surf_darkness_puzzle_or_full_gym":True,
    "native_stock_art_blob":STOCK_BLOB}

def mount(game,stage,rows,serialize):
    payload,before,ids,widths=v26.mount(game,stage,rows,serialize)
    orig=loads(a.o.read(game,a.o.INFOS))
    manifest=json.loads(a.o.read(stage,"johto-stage.json",limit=500_000))
    new=a.select_pair(a.o.native_claims(game,orig),{r["destination_id"] for r in manifest["maps"]},count=3)
    REQUIRE(new[:2]==ids,"IDs efêmeros mudaram.")
    c,_,n=new
    city,room=(f"Data/Map{i:03d}.rxdata" for i in (c,n))
    m=loads(payload[city]); untouched=deepcopy(m); inside=deepcopy(m)
    blank=deepcopy(m); blank.attrs['@events']={}
    g=a.g; tiles=loads(payload[a.o.TILES]); ground=g.Ground(blank,tiles)
    REQUIRE([g.tile_stack(ground,p) for p in ((24,55),DOOR,(26,55),STREET,(25,54))]==
        [(2067,2236),(2235,),(2069,2236),(2227,),(2060,2227)] and
        all(not g.allows(ground,p,0) for p in ((24,55),(26,55),(25,54))) and
        [g.walk(ground,HOME,(v26.DOOR,DOOR)).get(STREET),g.walk(ground,STREET).get(DOOR),
         g.walk(ground,STREET,(v26.DOOR,DOOR)).get(HOME)]==[17,1,17],
        "Fachada ou passeio autoral divergiram.")
    classes,page,_,ruby,marshal,_=a.opening.gate.tools(a.ci.ROOT)
    sys.path.insert(0,str(a.ci.ROOT/"scripts/regions"))
    try:
        from build_johto_violet_stage11 import tile
    finally:
        sys.path.pop(0)
    tid=26
    REQUIRE(text(tiles[tid].attrs["@tileset_name"])=="Inside","Fonte Inside ausente.")
    w,h=DIM
    cells=[tile(88,(x+y)%2) if x==16 and 50<=y<=53 else tile(190,0)
           for y in range(h) for x in range(w)]+[0]*(w*h*2)
    inside.attrs.update({"@width":w,"@height":h,"@tileset_id":tid,"@events":{},"@encounter_list":[],
        "@autoplay_bgm":False,"@autoplay_bgs":False,
        "@data":RubyData("Table",struct.pack("<5I",3,w,h,3,len(cells))+struct.pack(f"<{len(cells)}H",*cells))})
    for sound in ("@bgm","@bgs"):
        if isinstance(inside.attrs.get(sound),RubyObject):
            inside.attrs[sound].attrs["@name"]=b""
    gi=g.Ground(inside,tiles)
    REQUIRE(g.walk(gi,LAND)=={POINT:2,GUARD_AT:1,LAND:0,EXIT:1} and not g.allows(gi,(16,49),0),
            "Vestíbulo autoriza além do recorte.")
    def op(code,i,*args):
        return ruby("RPG::EventCommand",code=code,indent=i,parameters=list(args))
    def event(i,label,p,ep):
        return ruby("RPG::Event",id=i,name=label.encode(),x=p[0],y=p[1],pages=[ep])
    ent=page(warp=(n,*LAND),touch=True)
    ent.attrs["@list"][0].attrs["@parameters"][4]=8
    m.attrs["@events"][2]=event(2,"JH_ECR_GYM_QA_ENTRY",DOOR,ent)
    ret=page(warp=(c,*STREET),touch=True)
    lock=page(script=RULE,touch=True)
    lock.attrs["@list"]=[op(111,0,12,RULE.encode()),op(123,1,b"A",0),
        op(201,1,0,c,*STREET,2,0),op(0,1),op(412,0),op(0,0)]
    inside.attrs["@events"]={1:event(1,"JH_ECR_GYM_QA_EXIT",EXIT,ret),
                             2:event(2,"JH_ECR_GYM_QA_FIRST_EJECTION",GUARD_AT,lock)}
    REQUIRE(m.attrs["@events"][1]==untouched.attrs["@events"][1] and
        all(m.attrs[k]==v for k,v in untouched.attrs.items() if k!="@events") and
        a.o.read(game,room,optional=True) is None,"Cidade autoral, porta da torre ou slot nativo mudou.")
    before[room]=None
    for rel,world in ((city,m),(room,inside)):
        payload[rel]=marshal(world,classes)
        REQUIRE(loads(payload[rel])==world,"Mapa não serializou.")
    info=loads(payload[a.o.INFOS]); row=deepcopy(info[c])
    row.attrs.update({"@name":ROOM.encode(),"@parent_id":c})
    info[n]=row
    payload[a.o.INFOS]=serialize(info)
    return payload,before,new,widths

def additional_files(game):
    out=prev.prev.additional_files(game)
    REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{prev.RUBY}")==V29_BLOB,"Prova de despertar V29 mudou.")
    REQUIRE(a.ci.run_git(game,"rev-parse",f"{a.preview.BASE_REV}:{STOCK}")==STOCK_BLOB and
        a.ci.run_git(game,"hash-object","--no-filters",STOCK)==STOCK_BLOB and
        a.o.read(game,STOCK,limit=900_000).startswith(b"\x89PNG\r\n\x1a\n"),"Arte Inside mudou.")
    return out

def regional_pbs(ids):
    out=v26.regional_pbs(ids[:2])
    out[a.LOCAL_PBS_METADATA]+=f"[{ids[2]:03d}]\nName = {ROOM}\nOutdoor = false\n".encode()
    return out

def preserve_tables(oldc,new,om,nm,ids):
    n=ids[2]
    REQUIRE(n not in om and n in nm and text(nm[n].attrs["@real_name"])==ROOM and
        nm[n].attrs["@outdoor_map"] is False,"Metadados Gym fora do recorte.")
    v26.preserve_tables(oldc,new,om,{k:v for k,v in nm.items() if k!=n},ids[:2])
    REQUIRE(not any(n in (r[0],r[3]) for r in oldc),"Slot já tinha conexão.")

def config(token,ids):
    return prev.prev.config(token,ids).replace(b"JOHTO_BURNED_B1F_CONFIG_V1",b"JOHTO_ECR_GYM_CONFIG_V1",1)

def proof(raw,token,ids):
    REQUIRE(len(raw)<1600 and raw.endswith(b"\n"),"Recibo de Ginásio inválido.")
    lines=raw.decode("ascii").splitlines()
    REQUIRE(len(lines)==11 and lines[:2]==["JOHTO_ECR_GYM_RESULT_V1",token] and
        all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",s) for s in lines[2:]),"Wire inválido.")
    c,_,g=ids
    expect=[EARLY,[c,*DOOR,g,*LAND],[g,*GUARD_AT,c,*STREET],[g,*GUARD_AT,1,0],
        AFTER,[c,*DOOR,g,*LAND],[g,*POINT,0,1],[g,*EXIT,c,*STREET],[sum(EARLY),sum(AFTER),0]]
    REQUIRE([list(map(int,s.split(","))) for s in lines[2:]]==expect,"Não provou porta, recusa única, retorno ou passos.")
    return {"native_exterior_gym_warps":3,"first_preawakening_native_ejection_once":True,
        "preawakening_reentry_not_permanent_exterior_lock":True,"native_postawakening_vestibule_checkpoint":True,
        "native_normal_exit_warps":2,"native_walk_steps":[sum(EARLY),sum(AFTER)],"synthetic_autosaves":0}

if __name__=="__main__":
    try: gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto Gym Ecruteak não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
