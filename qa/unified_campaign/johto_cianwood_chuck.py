"""Native first Cianwood Chuck battle, source-backed roster and original Storm award."""
import re,struct,subprocess,sys
from qa.unified_campaign import johto_cianwood_waterfall as prev
from server.ruby_marshal import loads

a,gold,REQUIRE=prev.a,prev.gold,prev.REQUIRE
SPEC,CONNECTION_COUNT,SOURCE_ROW=prev.SPEC,0,None
RUBY="qa/unified_campaign/JohtoCianwoodChuckCheck.rb"
HARNESS="Data/blue-johto-cianwood-chuck-battle.rb"
MODULE="JohtoCianwoodChuckCheck"
SCHEMA=68
STATUS="WINDOWS_REGIONAL_JOHTO_CIANWOOD_NATIVE_CHUCK_TWO_KOS_AND_REGIONAL_STORM_PASSED_NOT_RELEASE_APPROVED"
PHASES=("CIANWOOD_CHUCK_COMPILE_ORIGINAL_HGSS34","CIANWOOD_CHUCK_NATIVE_PRE_WINCH_DENIAL",
        "CIANWOOD_CHUCK_NATIVE_BATTLE","CIANWOOD_CHUCK_NATIVE_MOVES","CIANWOOD_CHUCK_NATIVE_OUTCOME",
        "CIANWOOD_CHUCK_STORM_SINGLE_AWARD_AND_RETURN")
TYPE="BLUE_JOHTO_CHUCK"
SOURCE_TYPE="JOHTOIAN_HGSS_CHUCK"
MARK="Data/blue-johto-cianwood-ready.txt"
PBS="PBS/trainers_johto_cianwood_chuck_qa.txt"
FRONT_ART=f"Graphics/Trainers/{SOURCE_TYPE}.png"
FRONT_ALIAS=f"Graphics/Trainers/{TYPE}.png"
EXTRA_DATASETS=("trainer_types.dat","trainers.dat")
EXTRA_MARKERS=(MARK.split("/")[-1],)
CALL="JohtoCianwoodChuckCheck.challenge"
HOME=prev.ARRIVAL
TEAM=(("PRIMEAPE",29,None,("LEER","DOUBLETEAM","FOCUSPUNCH","ROCKSLIDE")),
      ("POLIWRATH",31,"SITRUSBERRY",("HYPNOSIS","SURF","FOCUSPUNCH","BODYSLAM")))
ITEMS=("HYPERPOTION","HYPERPOTION")
PINS={FRONT_ART:"ae89e11fc1f508c8bca0cebed3c74e67765747d0",
      "Data/trainer_types.dat":"f21d3c70fb87eb589048d04bb3acb0510166b28d",
      "Data/moves.dat":"698261511dcc72b5403c39da2e9bea0d57d58ebc",
      "Data/items.dat":"a95f40c9ae7e7b6616d2b2de181946a4f46fa42c",
      "Data/species.dat":"ee2e2fe4380a1d07ae63d44aa03e4d40ea1c5f2d"}
PRIOR={**prev.PRIOR,"native_v67_winch_input_only":{
       "run":46841425689,"job":143322736169,"commit":"983ca402e624ada33d1285d817dc9b709c7e88ef",
       "marker":prev.STATUS,"harness_git_blob":"3db7dbf8af61bc263c7296f0301f898329668054"}}
SCOPE={"route34_started_on_previously_verified_apron":False,
       "same_v67_geometry_already_native_proven_spawn_at_inner_arrival":HOME,
       "stock_alias_preserves_base_money30_skill100_and_no_numeric_id":True,
       "canonical_hgss34_roster_and_battle_item_source":{
         "files/poketool/trainer/trainers.json":"f17aa25bfb0c04c7581cfaf3340858f7f465a369",
         "include/constants/trainers.h":"f39b49953d36c7c2d85b92071c89a7b3802d2481","trainer_index":34},
       "original_playable_roster_not_hgss_ai_exact_iv_or_cinematic":True,
       "cianwood_fog_and_winch_only_reconstituted_not_storm":True,
       "scope_original_project_storm_only_no_tm_fly_jasmine_or_rematch":True,
       "expected_native_stock_payout_not_hgss_economy":930}

def mount(game,stage,rows,serialize):
    data,before,ids,widths=prev.mount(game,stage,rows,serialize)
    room=ids[1]; rel=f"Data/Map{room:03d}.rxdata"; m=loads(data[rel])
    actor=m.attrs["@events"][2].attrs
    cmd=actor["@pages"][0].attrs["@list"][0].attrs
    REQUIRE((actor["@x"],actor["@y"])==prev.CHUCK and cmd["@code"]==355 and
            cmd["@parameters"]==[prev.CALL.encode()],"Ator V67 mudou.")
    cmd["@parameters"]=[CALL.encode()]
    classes,_,_,_,marshal,_=a.opening.gate.tools(a.ci.ROOT)
    data[rel]=marshal(m,classes)
    REQUIRE(loads(data[rel])==m,"Sala proposta não serializou.")
    system=loads(data[a.o.SYSTEM])
    system.attrs.update({"@start_map_id":room,"@start_x":HOME[0],"@start_y":HOME[1]})
    data[a.o.SYSTEM]=serialize(system,a.o.NATIVE_SYSTEM_CLASSES)
    return data,before,ids,widths

def roster_pbs():
    lines=[f"[{TYPE},Chuck,0]","Items = "+",".join(ITEMS)]
    for species,lv,item,moves in TEAM:
        lines.extend((f"Pokemon = {species},{lv}","    Moves = "+",".join(moves)))
        if item: lines.append("    Item = "+item)
    return ("\n".join(lines)+"\n").encode()

def additional_files(game):
    REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{prev.RUBY}")==
            PRIOR["native_v67_winch_input_only"]["harness_git_blob"],"Prova nativa do guincho mudou.")
    REQUIRE(a.o.read(game,MARK,optional=True) is None,"Backend marcado antes da compilação QA.")
    for path,sha in PINS.items():
        REQUIRE(a.ci.run_git(game,"rev-parse",f"{a.preview.BASE_REV}:{path}")==sha and
                a.ci.run_git(game,"hash-object","--no-filters",path)==sha,"Arte ou dados stock mudou.")
    front=a.o.read(game,FRONT_ART,limit=64000)
    REQUIRE(front[:8]==b"\x89PNG\r\n\x1a\n" and struct.unpack_from(">II",front,16)==(160,160),
            "Retrato Chuck não corresponde.")
    moves=loads(a.o.read(game,"Data/moves.dat",limit=500_000)); items=loads(a.o.read(game,"Data/items.dat",limit=500_000))
    species=loads(a.o.read(game,"Data/species.dat",limit=2_000_000))
    REQUIRE(({m for _,_,_,ms in TEAM for m in ms}|{"DRAGONCLAW"})<=moves.keys() and
            {"HYPERPOTION","SITRUSBERRY"}<=items.keys() and
            {"PRIMEAPE","POLIWRATH","HAXORUS"}<=species.keys(),"Não substituir espécie, item ou ataque.")
    return {**prev.additional_files(game),PBS:roster_pbs(),FRONT_ALIAS:front}

def compile_stage():
    def row(team):
        spec,level,item,moves=team
        return f"[:{spec},{level},"+("nil" if item is None else ":"+item)+",["+",".join(":"+m for m in moves)+"]]"
    team="["+",".join(map(row,TEAM))+"]"
    return f'''  File.binwrite("{a.PHASE}","CIANWOOD_CHUCK_COMPILE_ORIGINAL_HGSS34")
  # This compile-only Main leaves stock enumerators cold; load originals, not substitutes.
  GameData::Item.load
  GameData::Move.load
  GameData::Species.load
  GameData::Ability.load
  potion=GameData::Item.get(:HYPERPOTION)
  berry=GameData::Item.get(:SITRUSBERRY)
  raise "Canonical stock Chuck items missing" unless
    [potion.id,potion.real_name,potion.battle_use,potion.consumable]==[:HYPERPOTION,"Hyper Potion",1,true] &&
    [berry.id,berry.real_name]==[:SITRUSBERRY,"Sitrus Berry"]
  typefile="Data/trainer_types.dat"
  types=load_data(typefile)
  stock=types.fetch(:{SOURCE_TYPE})
  raise "Unrecognized or already assigned stock type" unless stock.id==:{SOURCE_TYPE} &&
    stock.gender==0 && stock.base_money==30 && stock.skill_level==100 && !types.key?(:{TYPE})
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
  key=[:{TYPE},"Chuck",0]
  raise "Unexpected trainer or collision" unless trainers.keys==[key] && !required.key?(key)
  tr=trainers.fetch(key)
  raise "Chuck HGSS34 exact roster/items missing" unless tr.items==[:HYPERPOTION,:HYPERPOTION] &&
    tr.pokemon.map {{ |p| p.values_at(:species,:level,:item,:moves) }}=={team}
  save_data(required.merge(trainers),f)
  actual=load_data(f)
  raise "Other trainers changed" unless actual.size==required.size+1 &&
    required.all? {{ |k,v| Marshal.dump(v)==Marshal.dump(actual.fetch(k)) }}
  File.binwrite("{MARK}","BLUE_JOHTO_CIANWOOD_V1_READY")
'''

regional_pbs=prev.regional_pbs
preserve_tables=prev.preserve_tables

def config(token,ids):
    REQUIRE(re.fullmatch(r"[0-9a-f]{24}",token),"Token inválido.")
    return f"JOHTO_CIANWOOD_CHUCK_CONFIG_V1\n{token}\n{ids[0]},{ids[1]}\n".encode()

def proof(raw,token,ids):
    REQUIRE(len(raw)<1400 and raw.endswith(b"\n"),"Recibo inválido.")
    ls=raw.decode("ascii").splitlines(); c,r=ids
    REQUIRE(len(ls)==11 and ls[:2]==["JOHTO_CIANWOOD_CHUCK_RESULT_V1",token] and
        all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",x) for x in ls[2:]),"Wire inválido.")
    rs=[list(map(int,row.split(","))) for row in ls[2:]]
    REQUIRE(rs[:4]==[[r,*HOME],[7,8],[r,*prev.STANCE,8,*prev.CHUCK],[0,1,0]] and
       len(rs[4])==5 and rs[4][:4]==[1,1,0,0] and 2<=rs[4][4]<=8 and
       rs[5:]==[[1,930,930,1,1,3],[r,*prev.EXIT,c,*prev.STREET],[15,15,0,0,0],[1,1,0,0,0]],
       "Batalha, Storm regional, pagamento ou isolamento divergiram.")
    return {"native_chuck_trainer_key":34,"native_chuck_team":TEAM,"native_chuck_bag_items":ITEMS,
            "two_native_opponent_kos":True,"storm_regional_once":True,"unchanged_stock_native_payout":930,
            "native_steps":15,"synthetic_autosaves":0,"no_fly_tm_or_release":True}

if __name__=="__main__":
    try: gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto batalha Chuck não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
