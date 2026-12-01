"""V35: authentic Martha and candle 4 in a bounded regional prototype."""
from copy import deepcopy
import re
import struct
import subprocess
import sys
from qa.unified_campaign import johto_ecruteak_edith as prev
from server.ruby_marshal import RubyData, loads

a,gold,REQUIRE=prev.a,prev.gold,prev.REQUIRE
SPEC,CONNECTION_COUNT,SOURCE_ROW=prev.SPEC,0,None
regional_pbs,preserve_tables=prev.regional_pbs,prev.preserve_tables
RUBY="qa/unified_campaign/JohtoEcruteakMarthaCheck.rb"
HARNESS="Data/blue-johto-ecruteak-martha.rb"
HELPER="Data/blue-johto-ecruteak-previous-edith.rb"
MODULE="JohtoEcruteakMarthaCheck"
STATUS="WINDOWS_REGIONAL_JOHTO_ECRUTEAK_NATIVE_MARTHA_THREE_KOS_AND_FOURTH_CANDLE_PASSED_NOT_RELEASE_APPROVED"
SCHEMA=35
V34_BLOB="5552087ea793608b0958ca241d0aeb50071de4ff"
PRIOR={**prev.PRIOR,"native_third_candle":{"run":46760336425,"job":143046956031,
    "commit":"d6e3b06bb9c8f9789a1c1927716c8346a81f8c4b","harness_git_blob":V34_BLOB,"marker":prev.STATUS}}
PBS="PBS/trainers_johto_ecruteak_martha_qa.txt"
MARK="Data/blue-johto-ecruteak-martha-qa-ready.txt"
EXTRA_DATASETS=("trainers.dat",)
EXTRA_MARKERS=prev.EXTRA_MARKERS+(MARK.split("/")[-1],)
ACTOR,STANCE=(11,19),(11,20)
CALL=MODULE+".challenge"
LEGS=[14,35,1,2]
PHASES=("ECRUTEAK_MARTHA_COMPILE_FOUR_REVIEWED_TEAMS","ECRUTEAK_MARTHA_NATIVE_APPROACH",
        "ECRUTEAK_MARTHA_REFUSES_BEFORE_FIRST_CANDLE","ECRUTEAK_MARTHA_REFUSES_BEFORE_SECOND_CANDLE","ECRUTEAK_MARTHA_REFUSES_BEFORE_THIRD_CANDLE",
        "ECRUTEAK_MARTHA_NATIVE_BATTLE",
        "ECRUTEAK_MARTHA_NATIVE_MOVES","ECRUTEAK_MARTHA_NATIVE_OUTCOME","ECRUTEAK_MARTHA_CANDLE_AND_RETURN")
SCOPE={"route34_started_on_previously_verified_apron":False,
    "source_topology_references":prev.SCOPE["source_topology_references"],
    "hgss_martha_trainer_key":46,"hgss_actor_xz":list(ACTOR),"hgss_original_candle_index_zero_based":3,
    "exact_hgss_species_levels_not_original_ai_moves_or_room_bytes":True,
    "starts_from_v34_proven_stance_new_isolated_profile":True,
    "first_three_local_switches_seeded_separately_from_v32_v33_v34_only_after_negatives":True,
    "fixture_order_gate_not_claim_of_original_full_puzzle_order":True,
    "three_previous_medium_event_compilers_and_pages_preserved_no_replay":True,
    "no_full_fog_layout_other_trainers_morty_badge_surf_or_publication":True}

def mount(game,stage,rows,serialize):
    payload,before,ids,widths=prev.mount(game,stage,rows,serialize)
    rid=ids[2]; key=f"Data/Map{rid:03d}.rxdata"; m=loads(payload[key])
    w,h=prev.prev.prev.prev.prev.DIM
    data=bytearray(m.attrs["@data"].data)
    at=lambda x,y:20+2*(x+w*y)
    floor=struct.unpack_from("<H",data,at(11,31))[0]
    wall=struct.unpack_from("<H",data,at(10,20))[0]
    for x,y in [*((11,y) for y in range(20,31)),ACTOR]:
        REQUIRE(struct.unpack_from("<H",data,at(x,y))==(wall,) and floor!=wall,"Recorte anterior mudou.")
        struct.pack_into("<H",data,at(x,y),floor)
    m.attrs["@data"]=RubyData("Table",bytes(data))
    original=deepcopy(m.attrs["@events"])
    e=deepcopy(original[6])
    e.attrs.update({"@id":7,"@name":b"JH_ECR_MARTHA_CANDLE_QA","@x":11,"@y":19})
    cmd=e.attrs["@pages"][0].attrs["@list"][0]
    REQUIRE(cmd.attrs["@parameters"]==[12,prev.CALL.encode()],"V34 não tem a regra exata.")
    cmd.attrs["@parameters"]=[12,CALL.encode()]
    m.attrs["@events"][7]=e
    REQUIRE(all(m.attrs["@events"][k]==v for k,v in original.items()),"Primeiro evento ou guia mudou.")
    blank=deepcopy(m); blank.attrs["@events"]={}
    g=a.g; grid=g.Ground(blank,loads(payload[a.o.TILES]))
    blocked=(ACTOR,prev.ACTOR,prev.prev.ACTOR,prev.prev.prev.ACTOR,prev.prev.prev.prev.GUIDE)
    reach=g.walk(grid,prev.STANCE,blocked)
    REQUIRE(reach.get(STANCE)==LEGS[0] and len(reach)==46 and
        g.walk(grid,STANCE,blocked).get(prev.prev.prev.prev.prev.POINT)==LEGS[1] and
        all(not g.allows(grid,p,0) for p in ((10,20),(12,20),(10,30))),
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
    REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{prev.RUBY}")==V34_BLOB,"Recibo V34 mudou.")
    original=subprocess.run(["git","cat-file","blob",V34_BLOB],cwd=a.ci.ROOT,capture_output=True,
                            check=True,timeout=10).stdout
    REQUIRE(0<len(original)<12000 and b"def self.challenge" in original,"Callback anterior indisponível.")
    return {**out,HELPER:original,PBS:(f"[{prev.prev.prev.TYPE},Martha,91]\nPokemon = GASTLY,18\nPokemon = HAUNTER,20\nPokemon = GASTLY,20\n").encode()}

def compile_stage():
    return f'''  f="Data/trainers.dat"
  baseline=load_data(f)
  raise "Baseline trainers invalid" unless baseline.is_a?(Hash)
  GameData::TrainerType.load
  GameData::Species.load
  GameData::Move.load
  GameData::Ability.load
  GameData::Item.load
  cls=GameData::TrainerType.get(:{prev.prev.prev.TYPE})
  raise "Canonical Medium class missing" unless cls.id==:{prev.prev.prev.TYPE} && cls.base_money==30
  File.binwrite("{a.PHASE}","ECRUTEAK_MARTHA_COMPILE_FOUR_REVIEWED_TEAMS")
  Compiler.send(:compile_trainers,"{prev.prev.prev.PBS}","{prev.prev.PBS}","{prev.PBS}","{PBS}")
  teams=load_data(f)
  first=[:{prev.prev.prev.TYPE},"Georgina",91]
  second=[:{prev.prev.prev.TYPE},"Grace",91]
  third=[:{prev.prev.prev.TYPE},"Edith",91]
  fourth=[:{prev.prev.prev.TYPE},"Martha",91]
  raise "Unexpected trainers or colliding QA key" unless teams.keys.sort==[first,second,third,fourth].sort &&
    (teams.keys & baseline.keys).empty?
  [[first,[[:GASTLY,16]]*5],[second,[[:HAUNTER,20]]*2],[third,[[:HAUNTER,22]]],
    [fourth,[[:GASTLY,18],[:HAUNTER,20],[:GASTLY,20]]]].each do |key,roster|
    tr=teams.fetch(key)
    raise "Original roster #{{key.inspect}} diverged" unless tr.items.empty? &&
      tr.pokemon.map {{ |p| p.values_at(:species,:level) }}==roster &&
      tr.pokemon.all? {{ |p| (p[:moves]||[]).empty? && p[:item].nil? && p[:ability_index].nil? }}
  end
  save_data(baseline.merge(teams),f)
  merged=load_data(f)
  raise "Unrelated trainers altered" unless merged.size==baseline.size+4 &&
      baseline.all? {{ |k,p| Marshal.dump(p)==Marshal.dump(merged.fetch(k)) }}
  File.binwrite("{prev.prev.prev.READY}","JOHTO_GEORGINA_QA_ONLY")
  File.binwrite("{prev.prev.MARK}","JOHTO_GRACE_QA_ONLY")
  File.binwrite("{prev.MARK}","JOHTO_EDITH_QA_ONLY")
  File.binwrite("{MARK}","JOHTO_MARTHA_QA_ONLY")
'''

def config(token,ids):
    return prev.config(token,ids).replace(b"JOHTO_ECR_EDITH_CONFIG_V1",b"JOHTO_ECR_MARTHA_CONFIG_V1",1)

def proof(raw,token,ids):
    REQUIRE(len(raw)<1600 and raw.endswith(b"\n"),"Recibo Martha inválido.")
    ls=raw.decode("ascii").splitlines()
    REQUIRE(len(ls)==11 and ls[:2]==["JOHTO_ECR_MARTHA_RESULT_V1",token] and
        all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",s) for s in ls[2:]),"Wire inválido.")
    c,_,g=ids; rs=[list(map(int,s.split(","))) for s in ls[2:]]
    REQUIRE(rs[:5]==[[g,*prev.STANCE],LEGS,[g,*STANCE,0,0,0,0,0],[g,*STANCE,0,1,0,0,0],[g,*STANCE,0,1,1,0,0]] and
        len(rs[5])==6 and rs[5][:5]==[1,1,0,0,0] and 3<=rs[5][5]<=7 and
        rs[6:]==[[g,*STANCE,1,1,1,1,1],[g,*prev.prev.prev.prev.prev.EXIT,c,*prev.prev.prev.prev.prev.STREET],[52,52,1,0]],
        "Não provou três recusas, três KOs, vela 4 e retorno.")
    return {"native_martha_team":[["GASTLY",18],["HAUNTER",20],["GASTLY",20]],"native_martha_battle_decision":1,
        "native_martha_three_kos":True,"fourth_candle_local_native_page_extinguished_once":True,
        "native_previous_three_candles_preserved":True,"native_walk_steps":52,"synthetic_autosaves":0}

if __name__=="__main__":
    try: gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto Martha não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
