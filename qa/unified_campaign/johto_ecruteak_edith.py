"""V34: authentic Edith and candle 3 in a bounded regional prototype."""
from copy import deepcopy
import re
import struct
import subprocess
import sys
from qa.unified_campaign import johto_ecruteak_grace as prev
from server.ruby_marshal import RubyData, loads

a,gold,REQUIRE=prev.a,prev.gold,prev.REQUIRE
SPEC,CONNECTION_COUNT,SOURCE_ROW=prev.SPEC,0,None
regional_pbs,preserve_tables=prev.regional_pbs,prev.preserve_tables
RUBY="qa/unified_campaign/JohtoEcruteakEdithCheck.rb"
HARNESS="Data/blue-johto-ecruteak-edith.rb"
HELPER="Data/blue-johto-ecruteak-previous-grace.rb"
MODULE="JohtoEcruteakEdithCheck"
STATUS="WINDOWS_REGIONAL_JOHTO_ECRUTEAK_NATIVE_EDITH_ONE_KO_AND_THIRD_CANDLE_PASSED_NOT_RELEASE_APPROVED"
SCHEMA=34
V33_BLOB="5a472290e58fb95605f4390f36ab37c190ac64df"
PRIOR={**prev.PRIOR,"native_second_candle":{"run":46757385697,"job":143036553683,
    "commit":"f80a8da51ef220e068e61dbbe4eedd33fce37577","harness_git_blob":V33_BLOB,"marker":prev.STATUS}}
PBS="PBS/trainers_johto_ecruteak_edith_qa.txt"
MARK="Data/blue-johto-ecruteak-edith-qa-ready.txt"
EXTRA_DATASETS=("trainers.dat",)
EXTRA_MARKERS=prev.EXTRA_MARKERS+(MARK.split("/")[-1],)
ACTOR,STANCE=(9,29),(9,30)
CALL=MODULE+".challenge"
LEGS=[11,27,1,2]
PHASES=("ECRUTEAK_EDITH_COMPILE_THREE_REVIEWED_TEAMS","ECRUTEAK_EDITH_NATIVE_APPROACH",
        "ECRUTEAK_EDITH_REFUSES_BEFORE_FIRST_CANDLE","ECRUTEAK_EDITH_REFUSES_BEFORE_SECOND_CANDLE","ECRUTEAK_EDITH_NATIVE_BATTLE",
        "ECRUTEAK_EDITH_NATIVE_MOVES","ECRUTEAK_EDITH_NATIVE_OUTCOME","ECRUTEAK_EDITH_CANDLE_AND_RETURN")
SCOPE={"route34_started_on_previously_verified_apron":False,
    "source_topology_references":prev.SCOPE["source_topology_references"],
    "hgss_edith_trainer_key":493,"hgss_actor_xz":list(ACTOR),"hgss_original_candle_index_zero_based":2,
    "exact_hgss_species_levels_not_original_ai_moves_or_room_bytes":True,
    "starts_from_v33_proven_stance_new_isolated_profile":True,
    "first_two_local_switches_seeded_separately_from_v32_v33_only_after_negatives":True,
    "fixture_order_gate_not_claim_of_original_full_puzzle_order":True,
    "both_previous_medium_event_compilers_and_pages_preserved_no_replay":True,
    "no_full_fog_layout_other_trainers_morty_badge_surf_or_publication":True}

def mount(game,stage,rows,serialize):
    payload,before,ids,widths=prev.mount(game,stage,rows,serialize)
    rid=ids[2]; key=f"Data/Map{rid:03d}.rxdata"; m=loads(payload[key])
    w,h=prev.prev.prev.prev.DIM
    data=bytearray(m.attrs["@data"].data)
    at=lambda x,y:20+2*(x+w*y)
    floor=struct.unpack_from("<H",data,at(19,31))[0]
    wall=struct.unpack_from("<H",data,at(10,30))[0]
    for x,y in [*((x,31) for x in range(9,16)),STANCE,ACTOR]:
        REQUIRE(struct.unpack_from("<H",data,at(x,y))==(wall,) and floor!=wall,"Recorte anterior mudou.")
        struct.pack_into("<H",data,at(x,y),floor)
    m.attrs["@data"]=RubyData("Table",bytes(data))
    original=deepcopy(m.attrs["@events"])
    e=deepcopy(original[5])
    e.attrs.update({"@id":6,"@name":b"JH_ECR_EDITH_CANDLE_QA","@x":9,"@y":29})
    cmd=e.attrs["@pages"][0].attrs["@list"][0]
    REQUIRE(cmd.attrs["@parameters"]==[12,prev.CALL.encode()],"V33 não tem a regra exata.")
    cmd.attrs["@parameters"]=[12,CALL.encode()]
    m.attrs["@events"][6]=e
    REQUIRE(all(m.attrs["@events"][k]==v for k,v in original.items()),"Primeiro evento ou guia mudou.")
    blank=deepcopy(m); blank.attrs["@events"]={}
    g=a.g; grid=g.Ground(blank,loads(payload[a.o.TILES]))
    blocked=(ACTOR,prev.ACTOR,prev.prev.ACTOR,prev.prev.prev.GUIDE)
    reach=g.walk(grid,prev.STANCE,blocked)
    REQUIRE(reach.get(STANCE)==LEGS[0] and len(reach)==35 and
        g.walk(grid,STANCE,blocked).get(prev.prev.prev.prev.POINT)==LEGS[1] and
        all(not g.allows(grid,p,0) for p in ((8,30),(10,30),(9,32))),
        "Caminho proposto perdeu o recorte.")
    serialize_events=a.opening.gate.tools(a.ci.ROOT)
    payload[key]=serialize_events[4](m,serialize_events[0])
    REQUIRE(loads(payload[key])==m,"Mapa não serializou.")
    system=loads(payload[a.o.SYSTEM])
    system.attrs.update(dict(zip(("@start_map_id","@start_x","@start_y"),(rid,*prev.STANCE),strict=True)))
    payload[a.o.SYSTEM]=serialize(system,a.o.NATIVE_SYSTEM_CLASSES)
    return payload,before,ids,widths

def additional_files(game):
    out=prev.additional_files(game)
    REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{prev.RUBY}")==V33_BLOB,"Recibo V33 mudou.")
    original=subprocess.run(["git","cat-file","blob",V33_BLOB],cwd=a.ci.ROOT,capture_output=True,
                            check=True,timeout=10).stdout
    REQUIRE(0<len(original)<12000 and b"def self.challenge" in original,"Callback anterior indisponível.")
    return {**out,HELPER:original,PBS:(f"[{prev.prev.TYPE},Edith,91]\nPokemon = HAUNTER,22\n").encode()}

def compile_stage():
    return f'''  f="Data/trainers.dat"
  baseline=load_data(f)
  raise "Baseline trainers invalid" unless baseline.is_a?(Hash)
  GameData::TrainerType.load
  GameData::Species.load
  GameData::Move.load
  GameData::Ability.load
  GameData::Item.load
  cls=GameData::TrainerType.get(:{prev.prev.TYPE})
  raise "Canonical Medium class missing" unless cls.id==:{prev.prev.TYPE} && cls.base_money==30
  File.binwrite("{a.PHASE}","ECRUTEAK_EDITH_COMPILE_THREE_REVIEWED_TEAMS")
  Compiler.send(:compile_trainers,"{prev.prev.PBS}","{prev.PBS}","{PBS}")
  teams=load_data(f)
  first=[:{prev.prev.TYPE},"Georgina",91]
  second=[:{prev.prev.TYPE},"Grace",91]
  third=[:{prev.prev.TYPE},"Edith",91]
  raise "Unexpected trainers or colliding QA key" unless teams.keys.sort==[first,second,third].sort &&
    (teams.keys & baseline.keys).empty?
  [[first,:GASTLY,16,5],[second,:HAUNTER,20,2],[third,:HAUNTER,22,1]].each do |key,species,level,count|
    tr=teams.fetch(key)
    raise "Original roster #{{key.inspect}} diverged" unless tr.items.empty? && tr.pokemon.size==count &&
      tr.pokemon.all? {{ |p| p[:species]==species && p[:level]==level && (p[:moves]||[]).empty? &&
                        p[:item].nil? && p[:ability_index].nil? }}
  end
  save_data(baseline.merge(teams),f)
  merged=load_data(f)
  raise "Unrelated trainers altered" unless merged.size==baseline.size+3 &&
      baseline.all? {{ |k,p| Marshal.dump(p)==Marshal.dump(merged.fetch(k)) }}
  File.binwrite("{prev.prev.READY}","JOHTO_GEORGINA_QA_ONLY")
  File.binwrite("{prev.MARK}","JOHTO_GRACE_QA_ONLY")
  File.binwrite("{MARK}","JOHTO_EDITH_QA_ONLY")
'''

def config(token,ids):
    return prev.config(token,ids).replace(b"JOHTO_ECR_GRACE_CONFIG_V1",b"JOHTO_ECR_EDITH_CONFIG_V1",1)

def proof(raw,token,ids):
    REQUIRE(len(raw)<1600 and raw.endswith(b"\n"),"Recibo Edith inválido.")
    ls=raw.decode("ascii").splitlines()
    REQUIRE(len(ls)==10 and ls[:2]==["JOHTO_ECR_EDITH_RESULT_V1",token] and
        all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",s) for s in ls[2:]),"Wire inválido.")
    c,_,g=ids; rs=[list(map(int,s.split(","))) for s in ls[2:]]
    REQUIRE(rs[:4]==[[g,*prev.STANCE],LEGS,[g,*STANCE,0,0,0,0],[g,*STANCE,0,1,0,0]] and
        len(rs[4])==4 and rs[4][:3]==[1,1,0] and 1<=rs[4][3]<=4 and
        rs[5:]==[[g,*STANCE,1,1,1,1],[g,*prev.prev.prev.prev.EXIT,c,*prev.prev.prev.prev.STREET],[41,41,1,0]],
        "Não provou duas recusas, KO, vela 3 e retorno.")
    return {"native_edith_team":[["HAUNTER",22]],"native_edith_battle_decision":1,
        "native_edith_one_ko":True,"third_candle_local_native_page_extinguished_once":True,
        "native_previous_two_candles_preserved":True,"native_walk_steps":41,"synthetic_autosaves":0}

if __name__=="__main__":
    try: gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto Edith não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
