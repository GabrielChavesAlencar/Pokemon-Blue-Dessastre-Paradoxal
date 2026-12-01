"""V33: authentic Grace and candle 2 in a bounded regional prototype."""
from copy import deepcopy
import re
import struct
import subprocess
import sys
from qa.unified_campaign import johto_ecruteak_medium as prev
from server.ruby_marshal import RubyData, loads

a,gold,REQUIRE=prev.a,prev.gold,prev.REQUIRE
SPEC,CONNECTION_COUNT,SOURCE_ROW=prev.SPEC,0,None
regional_pbs,preserve_tables=prev.regional_pbs,prev.preserve_tables
RUBY="qa/unified_campaign/JohtoEcruteakGraceCheck.rb"
HARNESS="Data/blue-johto-ecruteak-grace.rb"
HELPER="Data/blue-johto-ecruteak-previous-medium.rb"
MODULE="JohtoEcruteakGraceCheck"
STATUS="WINDOWS_REGIONAL_JOHTO_ECRUTEAK_NATIVE_GRACE_TWO_KOS_AND_SECOND_CANDLE_PASSED_NOT_RELEASE_APPROVED"
SCHEMA=33
V32_BLOB="8fabf5067a257b07f3fd38383ffc8ad1484e1da6"
PRIOR={**prev.PRIOR,"native_first_candle":{"run":46753753339,"job":143023578240,
    "commit":"82e1785ace45714bf49d53e754d927659f1fa054","harness_git_blob":V32_BLOB,"marker":prev.STATUS}}
PBS="PBS/trainers_johto_ecruteak_grace_qa.txt"
MARK="Data/blue-johto-ecruteak-grace-qa-ready.txt"
EXTRA_DATASETS=("trainers.dat",)
EXTRA_MARKERS=prev.EXTRA_MARKERS+(MARK.split("/")[-1],)
ACTOR,STANCE=(19,30),(19,31)
CALL=MODULE+".challenge"
LEGS=[11,22,1,2]
PHASES=("ECRUTEAK_GRACE_COMPILE_BOTH_REVIEWED_TEAMS","ECRUTEAK_GRACE_NATIVE_APPROACH",
        "ECRUTEAK_GRACE_REFUSES_BEFORE_FIRST_CANDLE","ECRUTEAK_GRACE_NATIVE_BATTLE",
        "ECRUTEAK_GRACE_NATIVE_MOVES","ECRUTEAK_GRACE_NATIVE_OUTCOME","ECRUTEAK_GRACE_CANDLE_AND_RETURN")
SCOPE={"route34_started_on_previously_verified_apron":False,
    "source_topology_references":prev.SCOPE["source_topology_references"],
    "hgss_grace_trainer_key":89,"hgss_actor_xz":list(ACTOR),"hgss_original_candle_index_zero_based":1,
    "exact_hgss_species_levels_not_original_ai_moves_or_room_bytes":True,
    "starts_from_v32_proven_stance_new_isolated_profile":True,
    "prior_candle_1_local_switch_seeded_from_v32_only_after_negative_test":True,
    "fixture_order_gate_not_claim_of_original_full_puzzle_order":True,
    "first_medium_event_compiler_and_pages_preserved_no_replay":True,
    "no_full_fog_layout_other_trainers_morty_badge_surf_or_publication":True}

def mount(game,stage,rows,serialize):
    payload,before,ids,widths=prev.mount(game,stage,rows,serialize)
    rid=ids[2]; key=f"Data/Map{rid:03d}.rxdata"; m=loads(payload[key])
    w,h=prev.prev.prev.DIM
    data=bytearray(m.attrs["@data"].data)
    at=lambda x,y:20+2*(x+w*y)
    floor=struct.unpack_from("<H",data,at(16,39))[0]
    wall=struct.unpack_from("<H",data,at(16,30))[0]
    for x,y in [*((16,y) for y in range(31,39)),(17,31),(18,31),STANCE,ACTOR]:
        REQUIRE(struct.unpack_from("<H",data,at(x,y))==(wall,) and floor!=wall,"Recorte anterior mudou.")
        struct.pack_into("<H",data,at(x,y),floor)
    m.attrs["@data"]=RubyData("Table",bytes(data))
    original=deepcopy(m.attrs["@events"])
    e=deepcopy(original[4])
    e.attrs.update({"@id":5,"@name":b"JH_ECR_GRACE_CANDLE_QA","@x":19,"@y":30})
    cmd=e.attrs["@pages"][0].attrs["@list"][0]
    REQUIRE(cmd.attrs["@parameters"]==[12,prev.CALL.encode()],"V32 não tem a regra exata.")
    cmd.attrs["@parameters"]=[12,CALL.encode()]
    m.attrs["@events"][5]=e
    REQUIRE(all(m.attrs["@events"][k]==v for k,v in original.items()),"Primeiro evento ou guia mudou.")
    blank=deepcopy(m); blank.attrs["@events"]={}
    g=a.g; grid=g.Ground(blank,loads(payload[a.o.TILES]))
    blocked=(ACTOR,prev.ACTOR,prev.prev.GUIDE)
    reach=g.walk(grid,prev.STANCE,blocked)
    REQUIRE(reach.get(STANCE)==LEGS[0] and len(reach)==27 and
        g.walk(grid,STANCE,blocked).get(prev.prev.prev.POINT)==LEGS[1] and
        all(not g.allows(grid,p,0) for p in ((20,31),(19,32),(16,30))),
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
    REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{prev.RUBY}")==V32_BLOB,"Recibo V32 mudou.")
    original=subprocess.run(["git","cat-file","blob",V32_BLOB],cwd=a.ci.ROOT,capture_output=True,
                            check=True,timeout=10).stdout
    REQUIRE(0<len(original)<12000 and b"def self.challenge" in original,"Callback anterior indisponível.")
    return {**out,HELPER:original,PBS:(f"[{prev.TYPE},Grace,91]\n"+"Pokemon = HAUNTER,20\n"*2).encode()}

def compile_stage():
    return f'''  f="Data/trainers.dat"
  baseline=load_data(f)
  raise "Baseline trainers invalid" unless baseline.is_a?(Hash)
  GameData::TrainerType.load
  GameData::Species.load
  GameData::Move.load
  GameData::Ability.load
  GameData::Item.load
  cls=GameData::TrainerType.get(:{prev.TYPE})
  raise "Canonical Medium class missing" unless cls.id==:{prev.TYPE} && cls.base_money==30
  File.binwrite("{a.PHASE}","ECRUTEAK_GRACE_COMPILE_BOTH_REVIEWED_TEAMS")
  Compiler.send(:compile_trainers,"{prev.PBS}","{PBS}")
  teams=load_data(f)
  first=[:{prev.TYPE},"Georgina",91]
  second=[:{prev.TYPE},"Grace",91]
  raise "Unexpected trainers or colliding QA key" unless teams.keys.sort==[first,second].sort &&
    (teams.keys & baseline.keys).empty?
  [[first,:GASTLY,16,5],[second,:HAUNTER,20,2]].each do |key,species,level,count|
    tr=teams.fetch(key)
    raise "Original roster #{{key.inspect}} diverged" unless tr.items.empty? && tr.pokemon.size==count &&
      tr.pokemon.all? {{ |p| p[:species]==species && p[:level]==level && (p[:moves]||[]).empty? &&
                        p[:item].nil? && p[:ability_index].nil? }}
  end
  save_data(baseline.merge(teams),f)
  merged=load_data(f)
  raise "Unrelated trainers altered" unless merged.size==baseline.size+2 &&
      baseline.all? {{ |k,p| Marshal.dump(p)==Marshal.dump(merged.fetch(k)) }}
  File.binwrite("{prev.READY}","JOHTO_GEORGINA_QA_ONLY")
  File.binwrite("{MARK}","JOHTO_GRACE_QA_ONLY")
'''

def config(token,ids):
    return prev.config(token,ids).replace(b"JOHTO_ECR_MEDIUM_CONFIG_V1",b"JOHTO_ECR_GRACE_CONFIG_V1",1)

def proof(raw,token,ids):
    REQUIRE(len(raw)<1600 and raw.endswith(b"\n"),"Recibo Grace inválido.")
    ls=raw.decode("ascii").splitlines()
    REQUIRE(len(ls)==9 and ls[:2]==["JOHTO_ECR_GRACE_RESULT_V1",token] and
        all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",s) for s in ls[2:]),"Wire inválido.")
    c,_,g=ids; rs=[list(map(int,s.split(","))) for s in ls[2:]]
    REQUIRE(rs[:3]==[[g,*prev.STANCE],LEGS,[g,*STANCE,0,0,0]] and len(rs[3])==5 and
        rs[3][:4]==[1,1,0,0] and 2<=rs[3][4]<=6 and rs[4:]==[[g,*STANCE,1,1,1],
        [g,*prev.prev.prev.EXIT,c,*prev.prev.prev.STREET],[36,36,1,0]],
        "Não provou ordem da fixture, dois KOs, vela 2 e retorno.")
    return {"native_grace_team":[["HAUNTER",20]]*2,"native_grace_battle_decision":1,
        "native_grace_two_kos":True,"second_candle_local_native_page_extinguished_once":True,
        "native_first_candle_preserved":True,"native_walk_steps":36,"synthetic_autosaves":0}

if __name__=="__main__":
    try: gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto Grace não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
