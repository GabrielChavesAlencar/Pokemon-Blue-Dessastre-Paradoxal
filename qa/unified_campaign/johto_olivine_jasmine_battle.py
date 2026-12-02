"""Olivine V71: genuine first Jasmine battle, exact HGSS33 trainer and original Mineral award."""
import re,subprocess,sys
from qa.unified_campaign import johto_cianwood_chuck as chuck
from qa.unified_campaign import johto_olivine_gym_aisle as prev
from server.ruby_marshal import loads

a,gold,REQUIRE=prev.a,prev.gold,prev.REQUIRE
SPEC,CONNECTION_COUNT,SOURCE_ROW=prev.SPEC,0,None
RUBY="qa/unified_campaign/JohtoOlivineJasmineBattleCheck.rb"
SCENE_RUBY="qa/unified_campaign/JohtoOlivineJasmineBattleScene.rb"
SCENE_LOAD="Data/blue-johto-olivine-jasmine-battle-scene.rb"
HARNESS="Data/blue-johto-olivine-jasmine-battle.rb"
MODULE="JohtoOlivineJasmineBattleCheck"
SCHEMA=71
STATUS="WINDOWS_REGIONAL_JOHTO_OLIVINE_NATIVE_JASMINE_THREE_KOS_AND_REGIONAL_MINERAL_PASSED_NOT_RELEASE_APPROVED"
PHASES=("OLIVINE_JASMINE_COMPILE_ORIGINAL_HGSS33","OLIVINE_JASMINE_NATIVE_BOTH_PREREQUISITES_ENTRY",
        "OLIVINE_JASMINE_NATIVE_CENTRAL_AISLE","OLIVINE_JASMINE_NATIVE_HGSS33_BATTLE",
        "OLIVINE_JASMINE_NATIVE_INPUT","OLIVINE_JASMINE_NATIVE_OUTCOME",
        "OLIVINE_JASMINE_NATIVE_MINERAL_ONCE_AND_RETURN")
TYPE="BLUE_JOHTO_JASMINE"
SOURCE_TYPE="JOHTOIAN_HGSS_JASMINE"
MARK="Data/blue-johto-jasmine-ready.txt"
PBS="PBS/trainers_johto_olivine_jasmine_qa.txt"
FRONT_ALIAS=f"Graphics/Trainers/{TYPE}.png"
EXTRA_DATASETS=("trainer_types.dat","trainers.dat")
EXTRA_MARKERS=(MARK.split("/")[-1],)
PORT,CALL=MODULE+".native_gate",MODULE+".native_jasmine"
ARCH=("THUNDERBOLT","SUPERSONIC","SONICBOOM","THUNDERWAVE")
TEAM=(("MAGNEMITE",30,None,ARCH,"MAGNETPULL"),
      ("MAGNEMITE",30,None,ARCH,"STURDY"),
      ("STEELIX",35,"SITRUSBERRY",("SCREECH","SANDSTORM","ROCKTHROW","IRONTAIL"),"STURDY"))
ITEMS=("HYPERPOTION","HYPERPOTION")
PINS={p:s for p,s in chuck.PINS.items() if p.startswith("Data/")}
PINS["Data/abilities.dat"]="9530a79f615f89518861135fe5abec4f4bf9b995"
PRIOR={**prev.PRIOR,"actual_v70_native_jasmine_aisle":{
       "run":46851176718,"job":143355986312,"commit":"f93f66f5a157b291c70df8a78dda0fcf60446535",
       "harness_git_blob":"bb684c49bfc83b20c9138b35e1403d22d637e542","marker":prev.STATUS}}
SCOPE={k:v for k,v in prev.SCOPE.items() if k not in {
       "battle_reference_only_not_loaded","original_jasmine_challenge_called_twice_backend_refused_no_battle",
       "no_native_mineral_or_shipped_content"}}
SCOPE.update({"untouched_v70_geometry_only_two_qa_callback_names_retargeted":True,
       "source_trainer":{**prev.SCOPE["battle_reference_only_not_loaded"],
          "canonical_personal_data":"4c4f1b6e7c0b6d5425d56cea5c9465a8ec1deb9b",
          "pid_ability_slot_source":"4a9da2baa2a7f32ca9bfa81672401fad2563fd15",
          "resolved_source_abilities":[m[4] for m in TEAM]},
       "trainer_scoped_native_ability_fields_no_species_or_abilities_table_edit":True,
       "isolated_source_roster_not_hgss_ai_stats_or_cinematics":True,
       "stock_decades_native_class_payout":1050,
       "regional_mineral_only_no_tm_whirl_islands_jasmine_rematch_or_shipping":True})

def mount(game,stage,rows,serialize):
    data,before,ids,widths=prev.mount(game,stage,rows,serialize)
    classes,_,_,_,marshal,_=a.opening.gate.tools(a.ci.ROOT)
    for mid,num,code,old,new in ((ids[0],1,111,[12,prev.PORT.encode()],[12,PORT.encode()]),
                                (ids[1],2,355,[prev.CALL.encode()],[CALL.encode()])):
        rel=f"Data/Map{mid:03d}.rxdata"
        m=loads(data[rel])
        cmd=m.attrs["@events"][num].attrs["@pages"][0].attrs["@list"][0].attrs
        REQUIRE((cmd["@code"],cmd["@parameters"])==(code,old),"As ações do corredor V70 mudaram.")
        cmd["@parameters"]=new
        data[rel]=marshal(m,classes)
        REQUIRE(loads(data[rel])==m,"Mapa não serializou.")
    return data,before,ids,widths

def roster_pbs():
    lines=[f"[{TYPE},Jasmine,0]","Items = "+",".join(ITEMS)]
    for spec,lv,item,moves,ability in TEAM:
        lines.extend((f"Pokemon = {spec},{lv}","    Ability = "+ability,"    Moves = "+",".join(moves)))
        if item: lines.append("    Item = "+item)
    return ("\n".join(lines)+"\n").encode()

def additional_files(game):
    REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{prev.RUBY}")==PRIOR["actual_v70_native_jasmine_aisle"]["harness_git_blob"],
            "QA nativa V70 mudou.")
    extra=prev.additional_files(game)
    for path,sha in PINS.items():
        REQUIRE(a.ci.run_git(game,"rev-parse",f"{a.preview.BASE_REV}:{path}")==sha and
                a.ci.run_git(game,"hash-object","--no-filters",path)==sha,"Catálogo original mudou.")
    moves=loads(a.o.read(game,"Data/moves.dat",limit=500_000))
    items=loads(a.o.read(game,"Data/items.dat",limit=500_000))
    species=loads(a.o.read(game,"Data/species.dat",limit=2_000_000))
    abilities=loads(a.o.read(game,"Data/abilities.dat",limit=200_000))
    REQUIRE(({m for _,_,_,ms,_ in TEAM for m in ms}|{"EARTHQUAKE"})<=moves.keys() and
            set(ITEMS+("SITRUSBERRY",))<=items.keys() and
            ({"HAXORUS"}|{row[0] for row in TEAM})<=species.keys() and
            ({"MOLDBREAKER"}|{row[4] for row in TEAM})<=abilities.keys(),
            "Não substituir espécie, item, habilidade ou ataque original.")
    return {**extra,PBS:roster_pbs(),FRONT_ALIAS:a.o.read(game,prev.FRONT,limit=64_000),
            SCENE_LOAD:a.o.read(a.ci.ROOT,SCENE_RUBY,limit=8000)}

def compile_stage():
    def row(team):
        spec,level,item,moves,ability=team
        return f"[:{spec},{level},"+("nil" if item is None else ":"+item)+",["+",".join(":"+m for m in moves)+"],:"+ability+"]"
    team="["+",".join(map(row,TEAM))+"]"
    return f'''  File.binwrite("{a.PHASE}","OLIVINE_JASMINE_COMPILE_ORIGINAL_HGSS33")
  # This compile-only Main leaves stock enumerators cold; load originals, not substitutes.
  GameData::Item.load
  GameData::Move.load
  GameData::Species.load
  GameData::Ability.load
  potion=GameData::Item.get(:HYPERPOTION)
  berry=GameData::Item.get(:SITRUSBERRY)
  raise "Canonical stock Jasmine items missing" unless
    [potion.id,potion.real_name,potion.battle_use,potion.consumable]==[:HYPERPOTION,"Hyper Potion",1,true] &&
    [berry.id,berry.real_name]==[:SITRUSBERRY,"Sitrus Berry"]
  typefile="Data/trainer_types.dat"
  types=load_data(typefile)
  stock=types.fetch(:{SOURCE_TYPE})
  raise "Unrecognized or already assigned stock type" unless stock.id==:{SOURCE_TYPE} &&
    stock.gender==1 && stock.base_money==30 && stock.skill_level==100 && !types.key?(:{TYPE})
  aliases=types.dup
  copy=Marshal.load(Marshal.dump(stock))
  copy.instance_variable_set(:@id,:{TYPE})
  aliases[:{TYPE}]=copy
  save_data(aliases,typefile)
  GameData::TrainerType.load
  reloaded=load_data(typefile)
  raise "Other classes changed" unless reloaded.size==types.size+1 &&
    types.all? {{ |k,v| Marshal.dump(v)==Marshal.dump(reloaded.fetch(k)) }}
  f="Data/trainers.dat"
  required=load_data(f)
  Compiler.send(:compile_trainers,"{PBS}")
  trainers=load_data(f)
  key=[:{TYPE},"Jasmine",0]
  raise "Unexpected trainer or collision" unless trainers.keys==[key] && !required.key?(key)
  tr=trainers.fetch(key)
  raise "Jasmine HGSS33 exact roster/items missing" unless tr.items==[:HYPERPOTION,:HYPERPOTION] &&
    tr.pokemon.map {{ |p| p.values_at(:species,:level,:item,:moves,:ability) }}=={team}
  save_data(required.merge(trainers),f)
  actual=load_data(f)
  raise "Other trainers changed" unless actual.size==required.size+1 &&
    required.all? {{ |k,v| Marshal.dump(v)==Marshal.dump(actual.fetch(k)) }}
  File.binwrite("{MARK}","BLUE_JOHTO_JASMINE_V1_READY")
'''

regional_pbs=prev.regional_pbs
preserve_tables=prev.preserve_tables

def config(token,ids):
    REQUIRE(re.fullmatch(r"[0-9a-f]{24}",token),"Token inválido.")
    return f"JOHTO_OLIVINE_JASMINE_BATTLE_CONFIG_V1\n{token}\n{ids[0]},{ids[1]}\n".encode()

def proof(raw,token,ids):
    REQUIRE(len(raw)<1400 and raw.endswith(b"\n"),"Recibo inválido.")
    ls=raw.decode("ascii").splitlines(); c,r=ids
    REQUIRE(len(ls)==13 and ls[:2]==["JOHTO_OLIVINE_JASMINE_BATTLE_RESULT_V1",token] and
        all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",s) for s in ls[2:]),"Wire inválido.")
    rs=[list(map(int,row.split(","))) for row in ls[2:]]
    REQUIRE(rs[:6]==[[c,*prev.HOME],prev.LEGS,[c,*prev.prev.DOOR,r,*prev.prev.LAND],
       [r,*prev.ROW1,r,*prev.ROW2],[r,*prev.STAND,8,*prev.ACTOR],[0,1,1,0]] and
       len(rs[6])==6 and rs[6][:5]==[1,1,0,0,0] and 3<=rs[6][5]<=8 and
       rs[7:]==[[1,1,1050,1050,1,1,4],[1,1,1,1,1,0],[r,*prev.prev.EXIT,c,*prev.HOME],[42,42,0,0,0]],
       "Batalha, prêmio regional ou percurso nativo divergiram.")
    return {"native_gym_first_battle_trainer_hgss_key":33,"native_team":TEAM,"native_team_items":ITEMS,
            "native_three_opponent_kos":True,"mineral_awarded_once_regional_only":True,
            "native_pay":1050,"native_steps":42,"synthetic_saves":0,"no_tm_whirl_islands_or_release":True}

if __name__=="__main__":
    try: gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto batalha Jasmine não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
