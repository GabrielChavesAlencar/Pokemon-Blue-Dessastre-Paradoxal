"""V32: exact Georgina team, real native battle and first scoped candle page."""
from copy import deepcopy
import re
import struct
import subprocess
import sys
from qa.unified_campaign import johto_ecruteak_gym_guide as prev
from server.ruby_marshal import RubyData, loads

a,gold,REQUIRE=prev.a,prev.gold,prev.REQUIRE
SPEC,CONNECTION_COUNT,SOURCE_ROW=prev.SPEC,0,None
regional_pbs,preserve_tables=prev.regional_pbs,prev.preserve_tables
RUBY="qa/unified_campaign/JohtoEcruteakMediumCheck.rb"
HARNESS="Data/blue-johto-ecruteak-medium.rb"
MODULE="JohtoEcruteakMediumCheck"
STATUS="WINDOWS_REGIONAL_JOHTO_ECRUTEAK_NATIVE_GEORGINA_FIVE_KOS_AND_FIRST_CANDLE_PASSED_NOT_RELEASE_APPROVED"
SCHEMA=32
V31_BLOB="e64a768b2dfe950eeac6e118beed8b6558684361"
PRIOR={**prev.PRIOR,"native_gym_guide":{"run":46750540793,"job":143012110809,
      "commit":"9f9a4aeec9f2c921c851a41debce891765d2d1b8","harness_git_blob":V31_BLOB,"marker":prev.STATUS}}
TYPE="JOHTOIAN_HGSS_MEDIUM"
NAME="Georgina"
VERSION=91
PBS="PBS/trainers_johto_ecruteak_georgina_qa.txt"
SRC_CLASS="Data/trainer_types.dat"
READY="Data/blue-johto-ecruteak-candle-qa-ready.txt"
EXTRA_DATASETS=("trainers.dat",)
EXTRA_MARKERS=(READY.split("/")[-1],)
ART={"Graphics/Characters/NPC_HGSS_Medium_Candles.png":"e2c1abb8ea1bf50e2eda9a18a2e65c4354af7be1",
     "Graphics/Characters/NPC_HGSS_Medium.png":"5e2189d7775de2949a928a88e487ec9434f8c5f9",
     "Graphics/Trainers/JOHTOIAN_HGSS_MEDIUM.png":"1d66d4d68fff4ff44b188a0bd14b30aba7cb5166"}
ACTOR,STANCE=(17,39),(16,39)
CALL=MODULE+".challenge"
LEGS=[11,11,1,2]
PHASES=("ECRUTEAK_GEORGINA_COMPILING_TEAM","ECRUTEAK_GEORGINA_NATIVE_APPROACH",
        "ECRUTEAK_GEORGINA_REFUSE_NO_PARTY","ECRUTEAK_GEORGINA_NATIVE_BATTLE",
        "ECRUTEAK_GEORGINA_NATIVE_MOVES","ECRUTEAK_GEORGINA_NATIVE_OUTCOME",
        "ECRUTEAK_GEORGINA_CANDLE_AND_RETURN")
SCOPE={"route34_started_on_previously_verified_apron":False,
    "source_topology_references":{**prev.SCOPE["source_topology_references"],
       **{prev.prev.v26.PREV.ORIGIN+p:h for p,h in {
       "files/fielddata/script/scr_seq/scr_seq_0953.s":"680af50edde9263fb7add118970802d78e83ca23",
       "src/scrcmd_c.c":"c4131dcd8fd1ca993a36f5da6fb21a42f807bc04",
       "include/constants/trainers.h":"f39b49953d36c7c2d85b92071c89a7b3802d2481",
       "files/poketool/trainer/trainers.json":"f17aa25bfb0c04c7581cfaf3340858f7f465a369"}.items()}},
    "hgss_medium_georgina_key":494,"authentic_levels_and_species_not_hgss_move_or_ai_table_import":True,
    "hgss_actor_xz":list(ACTOR),"stock_lit_unlit_portrait_sources":ART,
    "version_91_is_disposable_not_hgss_rematch":True,
    "one_authentic_outcome_opens_only_local_candle_visual_page_no_fog_renderer":True,
    "approach_clean_room_not_exact_hgss_collision":True,
    "no_other_trainers_puzzle_falls_morty_fog_badge_surf_or_publication":True}

def mount(game,stage,rows,serialize):
    payload,before,ids,widths=prev.mount(game,stage,rows,serialize)
    key=f"Data/Map{ids[2]:03d}.rxdata"
    m=loads(payload[key]); w,h=prev.prev.DIM
    data=bytearray(m.attrs["@data"].data)
    at=lambda x,y:20+2*(x+w*y)
    floor=struct.unpack_from("<H",data,at(16,50))[0]
    wall=struct.unpack_from("<H",data,at(17,49))[0]
    for x,y in [*((16,y) for y in range(39,50)),ACTOR]:
        REQUIRE(struct.unpack_from("<H",data,at(x,y))==(wall,) and floor!=wall,"Foyer V31 já tinha outro caminho.")
        struct.pack_into("<H",data,at(x,y),floor)
    m.attrs["@data"]=RubyData("Table",bytes(data))
    snap=deepcopy(m.attrs["@events"])
    classes,page,_,ruby,marshal,_=a.opening.gate.tools(a.ci.ROOT)
    def op(code,i,*args):
        return ruby("RPG::EventCommand",code=code,indent=i,parameters=list(args))
    lit=page(script=CALL,sprite="NPC_HGSS_Medium_Candles")
    lit.attrs["@list"]=[op(111,0,12,CALL.encode()),op(123,1,b"A",0),op(0,1),op(412,0),op(0,0)]
    unlit=page(script="nil",sprite="NPC_HGSS_Medium")
    unlit.attrs["@list"]=[op(0,0)]
    unlit.attrs["@condition"].attrs.update({"@self_switch_valid":True,"@self_switch_ch":b"A"})
    for p in (lit,unlit):
        p.attrs.update({"@direction_fix":True,"@walk_anime":False})
        p.attrs["@graphic"].attrs["@direction"]=4
    m.attrs["@events"][4]=ruby("RPG::Event",id=4,name=b"JH_ECR_GEORGINA_CANDLE_QA",x=17,y=39,pages=[lit,unlit])
    REQUIRE(all(m.attrs["@events"][k]==v for k,v in snap.items()),"Eventos V31 mudaram.")
    clone=deepcopy(m); clone.attrs["@events"]={}
    g=a.g; grid=g.Ground(clone,loads(payload[a.o.TILES]))
    home=prev.prev.POINT
    reach=g.walk(grid,home,(ACTOR,prev.GUIDE))
    REQUIRE(reach.get(STANCE)==11 and len(reach)==16 and not g.allows(grid,(16,38),0) and
            g.walk(grid,STANCE,(ACTOR,prev.GUIDE)).get(home)==11,"Recorte de caminho não corresponde.")
    payload[key]=marshal(m,classes)
    REQUIRE(loads(payload[key])==m,"Mapa da Medium não serializou.")
    return payload,before,ids,widths

def additional_files(game):
    out=prev.additional_files(game)
    REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{prev.RUBY}")==V31_BLOB,"Recibo V31 mudou.")
    for rel,sha in {**ART,SRC_CLASS:"f21d3c70fb87eb589048d04bb3acb0510166b28d"}.items():
        REQUIRE(a.ci.run_git(game,"rev-parse",f"{a.preview.BASE_REV}:{rel}")==sha and
                a.ci.run_git(game,"hash-object","--no-filters",rel)==sha,"Base classe, arte ou PNG diverge.")
    return {**out,PBS:(f"[{TYPE},{NAME},{VERSION}]\n"+"Pokemon = GASTLY,16\n"*5).encode()}

def compile_stage():
    return f'''  team_file="Data/trainers.dat"
  baseline=load_data(team_file)
  raise "Baseline trainers invalid" unless baseline.is_a?(Hash)
  GameData::TrainerType.load
  GameData::Species.load
  GameData::Move.load
  GameData::Ability.load
  GameData::Item.load
  cls=GameData::TrainerType.get(:{TYPE})
  raise "Canonical stock Medium class missing" unless cls.id==:{TYPE} && cls.base_money==30
  File.binwrite("{a.PHASE}","ECRUTEAK_GEORGINA_COMPILING_TEAM")
  Compiler.send(:compile_trainers,"{PBS}")
  key=[:{TYPE},"{NAME}",{VERSION}]
  compiled=load_data(team_file)
  raise "Unexpected trainer or existing key" unless compiled.keys==[key] && !baseline.key?(key)
  tr=compiled.fetch(key)
  raise "Only five Lv16 Gastly in source roster" unless tr.items.empty? &&
    tr.pokemon.size==5 && tr.pokemon.all? {{ |p| p[:species]==:GASTLY && p[:level]==16 &&
      (p[:moves]||[]).empty? && p[:item].nil? && p[:ability_index].nil? }}
  save_data(baseline.merge(compiled),team_file)
  merged=load_data(team_file)
  raise "Unrelated trainers altered" unless merged.size==baseline.size+1 &&
      baseline.all? {{ |k,p| Marshal.dump(p)==Marshal.dump(merged.fetch(k)) }}
  File.binwrite("{READY}","JOHTO_GEORGINA_QA_ONLY")
'''

def config(token,ids):
    return prev.config(token,ids).replace(b"JOHTO_ECR_GUIDE_CONFIG_V1",b"JOHTO_ECR_MEDIUM_CONFIG_V1",1)

def proof(raw,token,ids):
    REQUIRE(len(raw)<1600 and raw.endswith(b"\n"),"Recibo Georgina inválido.")
    ls=raw.decode("ascii").splitlines()
    REQUIRE(len(ls)==9 and ls[:2]==["JOHTO_ECR_MEDIUM_RESULT_V1",token] and
        all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",s) for s in ls[2:]),"Wire inválido.")
    c,_,g=ids; rows=[list(map(int,s.split(","))) for s in ls[2:]]
    REQUIRE(rows[:3]==[[g,*prev.prev.POINT],LEGS,[g,*STANCE,0,0]] and len(rows[3])==8 and
         rows[3][:7]==[1,1,0,0,0,0,0] and 5<=rows[3][7]<=10 and
         rows[4:]==[[g,*STANCE,1,1],[g,*prev.prev.EXIT,c,*prev.prev.STREET],[25,25,1,0]],
         "Não provou decisão, cinco KOs, luz única e retorno.")
    return {"native_georgina_team":[["GASTLY",16]]*5,"native_georgina_battle_decision":1,
        "native_georgina_five_kos":True,"first_candle_local_native_page_extinguished_once":True,
        "native_walk_steps":25,"synthetic_autosaves":0}

if __name__=="__main__":
    try: gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto Georgina não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
