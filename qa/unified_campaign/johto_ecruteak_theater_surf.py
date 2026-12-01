"""V37: native Dance Theater one Grunt + one genuine HM03, no Surf movement."""
from copy import deepcopy
import json
import re
import struct
import subprocess
import sys
from qa.unified_campaign import johto_ecruteak_morty as prev
from server.ruby_marshal import RubyData, RubyObject, loads, text

v26=prev.vest.v26
a,gold,REQUIRE=v26.a,v26.gold,v26.REQUIRE
SPEC,CONNECTION_COUNT,SOURCE_ROW=v26.SPEC,0,None
RUBY="qa/unified_campaign/JohtoEcruteakTheaterSurfCheck.rb"
CONTROLS="qa/unified_campaign/JohtoEcruteakTheaterBattleInput.rb"
HARNESS="Data/blue-johto-ecruteak-theater-surf.rb"
DRIVER="Data/blue-johto-ecruteak-theater-battle-input.rb"
MODULE="JohtoEcruteakTheaterSurfCheck"
STATUS="WINDOWS_REGIONAL_JOHTO_ECRUTEAK_THEATER_NATIVE_ROCKET_AND_HM03_ONCE_PASSED_NOT_RELEASE_APPROVED"
SCHEMA=37
V36_BLOB="7bb85c12624bafdd82e6ceaf5944b3b5c70963e1"
PRIOR={**prev.PRIOR,"native_morty_context_not_seeded":{"run":46767090158,"job":143070581895,
    "commit":"ec40636570cb16a533b18dfaa2ed4b5d625debbc","harness_git_blob":V36_BLOB,"marker":prev.STATUS}}
PBS="PBS/trainers_johto_ecruteak_theater_qa.txt"
READY="Data/blue-johto-ecruteak-ready.txt"
REWARD="Data/blue-johto-ecruteak-surf-ready.txt"
TYPE="BLUE_JOHTO_DANCE_ROCKET"
SOURCE_TYPE="JOHTOIAN_HGSS_ROCKET_GRUNT_MAN"
GRUNT_SPRITE="NPC_HGSS_Rocket_Grunt_Man"
GIFT_SPRITE="NPC_HGSS_Gentleman"
FRONT_ART=f"Graphics/Trainers/{SOURCE_TYPE}.png"
FRONT_ALIAS=f"Graphics/Trainers/{TYPE}.png"
PINS={
    f"Graphics/Characters/{GRUNT_SPRITE}.png":"3f666442390f4786f000f256fee7ebf855ecedda",
    f"Graphics/Characters/{GIFT_SPRITE}.png":"4d524ef2b7ebdaed92247444e459f144516a4695",
    FRONT_ART:"937ed3606571a4600eb2c93e2bb644915cee0764",
    "Graphics/Tilesets/Inside.png":"a100dfb30a821539cb4d9b7c78aa7ff96044c327",
    "Data/trainer_types.dat":"f21d3c70fb87eb589048d04bb3acb0510166b28d",
    "Data/items.dat":"a95f40c9ae7e7b6616d2b2de181946a4f46fa42c"}
EXTRA_DATASETS=("trainer_types.dat","trainers.dat")
EXTRA_MARKERS=tuple(p.split("/")[-1] for p in (READY,REWARD))
HOME,DOOR,STREET=(25,56),(43,47),(43,48)
EXIT,LAND=(7,17),(7,16)
GRUNT,GIFT=(7,6),(8,12)
P_GRUNT,P_GIFT=(7,7),(7,12)
DIM=(14,19)
ROOM="Ecruteak Dance Theater Regional QA"
LEGS=[26,1,4,5,5,5]
GUARD='BlueJohtoEcruteak.progress&.fetch("ecruteak_visited",false)==true'
GRUNT_CB="BlueJohtoEcruteak.dance_theater_rocket"
GIFT_CB="BlueJohtoEcruteak.surf_reward"
PHASES=("ECRUTEAK_THEATER_COMPILE_ROCKET_AND_VERIFY_NATIVE_HM03","ECRUTEAK_THEATER_NATIVE_FACADE",
    "ECRUTEAK_THEATER_HM03_REFUSED_BEFORE_ROCKET","ECRUTEAK_THEATER_ROCKET_NATIVE_BATTLE",
    "ECRUTEAK_THEATER_ROCKET_NATIVE_MOVES","ECRUTEAK_THEATER_ROCKET_NATIVE_OUTCOME",
    "ECRUTEAK_THEATER_HM03_NATIVE_RECEIPT_AND_RETURN")
SCOPE={"source_topology_references":{**prev.SCOPE["source_topology_references"],
    **{v26.PREV.ORIGIN+p:h for p,h in {
      "src/data/map_headers.h":"052e216165f67f5dd0dc5b38f09603853d8c48d4",
      "files/fielddata/eventdata/zone_event/083_T27R0501.json":"0b2030a8cad9289157b09513a21ad86289984f47",
      "files/fielddata/script/scr_seq/scr_seq_0928_T27R0501.s":"01ca53c174039495049d0a84f3c2fb4842a80f96",
      "files/msgdata/msg/msg_0618_T27R0501.json":"ac67e7406d5ec2e67dc6b49e6a932a6869b09954"}.items()}},
    "route34_started_on_previously_verified_apron":False,
    "author_city_theater_door_and_sidewalk":[DOOR,STREET],"hgss_facade_xz":[397,173],
    "hgss_room_event_positions_only_no_imported_room_or_cutscene":[EXIT,GRUNT,GIFT],
    "separate_theater_fixture_not_combined_with_gym_test":True,
    "rocket_team_source_index":601,"rocket_setup_not_seeded":True,
    "pre_fog_hm03_stock_receipt_does_not_permit_surf":True,
    "actual_surf_traversal_gym_fog_award_kimono_choreography_and_publication_excluded":True,
    "native_stock_hashes":PINS}

def mount(game,stage,rows,serialize):
    payload,before,prior,widths=v26.mount(game,stage,rows,serialize)
    native=loads(a.o.read(game,a.o.INFOS))
    manifest=json.loads(a.o.read(stage,"johto-stage.json",limit=500_000))
    ids=a.select_pair(a.o.native_claims(game,native),{r["destination_id"] for r in manifest["maps"]},count=3)
    REQUIRE(ids[:2]==prior,"IDs efêmeros mudaram.")
    city,tower,n=ids
    c,g=(f"Data/Map{i:03d}.rxdata" for i in (city,n))
    m=loads(payload[c]); original=deepcopy(m); blank=deepcopy(m); blank.attrs["@events"]={}
    inside=deepcopy(m)
    grids=a.g; tiles=loads(payload[a.o.TILES]); outdoor=grids.Ground(blank,tiles)
    REQUIRE([grids.tile_stack(outdoor,q) for q in ((42,47),DOOR,(44,47),STREET,(43,46))]==
       [(1370,2236),(1371,2235),(1372,2236),(1126,529,2227),(1363,2227)] and
       all(not grids.allows(outdoor,q,0) for q in ((42,47),(44,47),(43,46))) and
       [grids.walk(outdoor,HOME,(v26.DOOR,DOOR)).get(STREET),grids.walk(outdoor,STREET).get(DOOR)]==[26,1],
       "Fachada e percurso original não correspondem.")
    classes,page,_,ruby,marshal,_=a.opening.gate.tools(a.ci.ROOT)
    sys.path.insert(0,str(a.ci.ROOT/"scripts/regions"))
    try:
        from build_johto_violet_stage11 import tile
    finally:
        sys.path.pop(0)
    w,h=DIM; tid=26
    REQUIRE(text(tiles[tid].attrs["@tileset_name"])=="Inside","Tileset Inside indisponível.")
    surface=[tile(88,(x+y)%2) if ((x==7 and 6<=y<=17) or (x,y)==GIFT) else tile(190,0)
             for y in range(h) for x in range(w)]+[0]*(w*h*2)
    inside.attrs.update({"@width":w,"@height":h,"@tileset_id":tid,"@events":{},"@encounter_list":[],
        "@autoplay_bgm":False,"@autoplay_bgs":False,
        "@data":RubyData("Table",struct.pack("<5I",3,w,h,3,len(surface))+struct.pack(f"<{len(surface)}H",*surface))})
    for field in ("@bgm","@bgs"):
        if isinstance(inside.attrs.get(field),RubyObject):
            inside.attrs[field].attrs["@name"]=b""
    room=grids.Ground(inside,tiles); block=(GRUNT,GIFT)
    REQUIRE(len(grids.walk(room,LAND,block))==11 and
      [grids.walk(room,f,block).get(t) for f,t in ((LAND,P_GIFT),(P_GIFT,P_GRUNT),(P_GRUNT,P_GIFT),(P_GIFT,EXIT))]==[4,5,5,5],
      "Vestíbulo proposto abriu outra área.")
    def op(code,i,*args):
        return ruby("RPG::EventCommand",code=code,indent=i,parameters=list(args))
    def add(world,i,p,pg,label):
        world.attrs["@events"][i]=ruby("RPG::Event",id=i,name=label.encode(),x=p[0],y=p[1],pages=[pg])
    ent=page(warp=(n,*LAND),touch=True)
    ent.attrs["@list"]=[op(111,0,12,GUARD.encode()),op(201,1,0,n,*LAND,8,0),op(0,1),op(412,0),op(0,0)]
    add(m,2,DOOR,ent,"JH_ECR_THEATER_QA_ENTRY")
    add(inside,1,EXIT,page(warp=(city,*STREET),touch=True),"JH_ECR_THEATER_QA_RETURN")
    add(inside,2,GRUNT,page(script=GRUNT_CB,sprite=GRUNT_SPRITE),"JH_ECR_THEATER_QA_ROCKET")
    add(inside,3,GIFT,page(script=GIFT_CB,sprite=GIFT_SPRITE),"JH_ECR_THEATER_QA_HM03")
    REQUIRE(m.attrs["@events"][1]==original.attrs["@events"][1] and
        all(m.attrs[k]==v for k,v in original.attrs.items() if k!="@events") and
        a.o.read(game,g,optional=True) is None,"Cidade ou slot nativo alterado.")
    before[g]=None
    for rel,world in ((c,m),(g,inside)):
        payload[rel]=marshal(world,classes)
        REQUIRE(loads(payload[rel])==world,"Teatro não serializou.")
    info=loads(payload[a.o.INFOS]); row=deepcopy(info[city])
    row.attrs.update({"@name":ROOM.encode(),"@parent_id":city})
    info[n]=row; payload[a.o.INFOS]=serialize(info)
    sysdata=loads(payload[a.o.SYSTEM])
    sysdata.attrs.update(dict(zip(("@start_map_id","@start_x","@start_y"),(city,*HOME),strict=True)))
    payload[a.o.SYSTEM]=serialize(sysdata,a.o.NATIVE_SYSTEM_CLASSES)
    return payload,before,ids,widths

def additional_files(game):
    out=v26.additional_files(game)
    REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{prev.RUBY}")==V36_BLOB,"Recibo Morty mudou.")
    for rel,sha in PINS.items():
        REQUIRE(a.ci.run_git(game,"rev-parse",f"{a.preview.BASE_REV}:{rel}")==sha and
            a.ci.run_git(game,"hash-object","--no-filters",rel)==sha,"Arte ou dados nativos divergem.")
    item=loads(a.o.read(game,"Data/items.dat",limit=500_000))["HM03"].attrs
    REQUIRE(item["@id"]=="HM03" and item["@move"]=="SURF" and item["@field_use"]==4 and
        item["@consumable"] is False,"Item HM03 não auditado, sem substituição.")
    return {**out,PBS:f"[{TYPE},Rocket,0]\nPokemon = KOFFING,12\n".encode(),
      FRONT_ALIAS:a.o.read(game,FRONT_ART,limit=64_000),DRIVER:a.o.read(a.ci.ROOT,CONTROLS,limit=8000)}

def compile_stage():
    return f'''  File.binwrite("{a.PHASE}","ECRUTEAK_THEATER_COMPILE_ROCKET_AND_VERIFY_NATIVE_HM03")
  GameData::Item.load
  GameData::Move.load
  GameData::Species.load
  GameData::Ability.load
  hm=GameData::Item.get(:HM03)
  raise "Exact native HM03 failed" unless hm.id==:HM03 && hm.is_HM? && hm.consumable==false && hm.move==:SURF
  typefile="Data/trainer_types.dat"
  types=load_data(typefile)
  stock=types.fetch(:{SOURCE_TYPE})
  raise "Missing or duplicate stock type" unless stock.id==:{SOURCE_TYPE} && stock.gender==0 && !types.key?(:{TYPE})
  clone=Marshal.load(Marshal.dump(stock))
  clone.instance_variable_set(:@id,:{TYPE})
  save_data(types.merge(:{TYPE}=>clone),typefile)
  GameData::TrainerType.load
  checked=load_data(typefile)
  raise "Other classes changed" unless checked.size==types.size+1 &&
    types.all? {{ |k,v| Marshal.dump(v)==Marshal.dump(checked.fetch(k)) }}
  f="Data/trainers.dat"
  baseline=load_data(f)
  Compiler.send(:compile_trainers,"{PBS}")
  entries=load_data(f)
  key=[:{TYPE},"Rocket",0]
  raise "Unexpected trainer or collision" unless entries.keys==[key] && !baseline.key?(key)
  tr=entries.fetch(key)
  raise "Not HGSS Rocket 601" unless tr.items.empty? && tr.pokemon.size==1 &&
    tr.pokemon.first.values_at(:species,:level,:item)==[:KOFFING,12,nil] && (tr.pokemon.first[:moves]||[]).empty?
  save_data(baseline.merge(entries),f)
  merged=load_data(f)
  raise "Other trainers changed" unless merged.size==baseline.size+1 &&
    baseline.all? {{ |k,v| Marshal.dump(v)==Marshal.dump(merged.fetch(k)) }}
  File.binwrite("{READY}","BLUE_JOHTO_ECRUTEAK_V1_READY")
  File.binwrite("{REWARD}","BLUE_JOHTO_ECRUTEAK_SURF_V1_READY")
'''

def regional_pbs(ids):
    p=v26.regional_pbs(ids[:2])
    p[a.LOCAL_PBS_METADATA]+=f"[{ids[2]:03d}]\nName = {ROOM}\nOutdoor = false\n".encode()
    return p

def preserve_tables(oldc,new,om,nm,ids):
    n=ids[2]
    REQUIRE(n not in om and n in nm and text(nm[n].attrs["@real_name"])==ROOM and
        nm[n].attrs["@outdoor_map"] is False,"Metadados Teatro divergiram.")
    v26.preserve_tables(oldc,new,om,{k:v for k,v in nm.items() if k!=n},ids[:2])
    REQUIRE(not any(n in (r[0],r[3]) for r in oldc),"Slot já tinha conexão.")

def config(token,ids):
    return prev.config(token,ids).replace(b"JOHTO_ECR_MORTY_CONFIG_V1",b"JOHTO_ECR_THEATER_CONFIG_V1",1)

def proof(raw,token,ids):
    REQUIRE(len(raw)<1600 and raw.endswith(b"\n"),"Recibo Teatro inválido.")
    ls=raw.decode("ascii").splitlines()
    REQUIRE(len(ls)==11 and ls[:2]==["JOHTO_ECR_THEATER_RESULT_V1",token] and
        all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",s) for s in ls[2:]),"Wire inválido.")
    c,_,g=ids; rs=[list(map(int,s.split(","))) for s in ls[2:]]
    REQUIRE(rs[:4]==[[c,*HOME],LEGS,[c,*DOOR,g,*LAND],[g,*P_GIFT,0,0,0]] and
        len(rs[4])==4 and rs[4][:3]==[1,1,0] and 1<=rs[4][3]<=3 and
        rs[5:]==[[g,*P_GIFT,1,1,0],[g,*P_GIFT,1,1,0],[g,*EXIT,c,*STREET],[46,46,1,0]],
        "Não provou Rocket, HM03 uma vez, recusa de permissão pré-Fog e retorno.")
    return {"native_rocket_601_first_win":True,"native_koffing_level":12,"native_hm03_quantity":1,
        "native_hm03_move":"SURF","native_pre_fog_surf_permission":False,"native_walk_steps":46,
        "synthetic_autosaves":0}

if __name__=="__main__":
    try: gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto Teatro não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
