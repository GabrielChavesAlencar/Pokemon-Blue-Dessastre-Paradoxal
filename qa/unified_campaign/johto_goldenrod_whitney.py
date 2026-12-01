"""Goldenrod Whitney v0: native HGSS roster, genuine win, separate true Plain award."""
import re
import subprocess
import sys

from qa.unified_campaign import johto_goldenrod_gym as gym
from server.ruby_marshal import loads

gold=gym.gold
a=gold.a
REQUIRE=a.REQUIRE
HARNESS="Data/blue-johto-goldenrod-whitney.rb"
RUBY="qa/unified_campaign/JohtoGoldenrodWhitneyCheck.rb"
MODULE="JohtoGoldenrodWhitneyCheck"
STATUS="WINDOWS_REGIONAL_JOHTO_GOLDENROD_WHITNEY_NATIVE_PLAIN_PASSED_NOT_RELEASE_APPROVED"
SCHEMA=17
TYPE="BLUE_JOHTO_WHITNEY"
TRAINER="PBS/trainers_johto_whitney_qa.txt"
TYPE_PBS="PBS/trainer_types_johto_whitney_qa.txt"
PORTRAIT="Graphics/Trainers/LASS.png"
PORTRAIT_BLOB="cca159c04161bf23d9ef585ae028a90fc4330923"
READY="Data/blue-johto-goldenrod-ready.txt"
READY_VALUE="BLUE_JOHTO_GOLDENROD_V1_READY"
EXTRA_DATASETS=("trainer_types.dat","trainers.dat")
EXTRA_MARKERS=(READY.split("/")[-1],)
# pret/pokeheartgold@1bb969ba trainers.json index 30, plus the three
# upper-level starter gates from prior tested receipts.
TEAM=(("CLEFAIRY",17,None,None,("DOUBLESLAP","MIMIC","ENCORE","METRONOME")),
      ("MILTANK",19,"LUMBERRY",1,("ROLLOUT","ATTRACT","STOMP","MILKDRINK")))
ITEMS=("SUPERPOTION","SUPERPOTION")
LEGS=[26,27]
STEPS=sum(LEGS)
PRIOR={"gym_interior":{"run":46687416584,"commit":"76c544d94e495dd9a41ab47d667d3d6e5c030ced"},
       **gym.PRIOR}
PHASES=("WHITNEY_TYPE_COMPILE","WHITNEY_TEAM_COMPILE","WHITNEY_TEAM_VERIFIED",
        "WHITNEY_PHYSICAL_STANCE","WHITNEY_PLAIN_EARLY_REFUSAL","WHITNEY_NATIVE_BATTLE",
        "WHITNEY_NATIVE_SCENE_STARTED","WHITNEY_NATIVE_MOVES","WHITNEY_NATIVE_SCENE_ENDED",
        "WHITNEY_POST_WIN_NO_PLAIN","WHITNEY_PLAIN_SECOND_INTERACTION","WHITNEY_DUPLICATE_REFUSAL",
        "WHITNEY_RETURN_TO_GOLDENROD")
SCOPE={k:v for k,v in gym.SCOPE.items() if k not in {
    "whitney_roster_compiled_or_battled","plain_badge_granted_or_claimed",
    "goldenrod_started_at_previously_verified_radio_sidewalk","scope_is_native_gate_not_full_gym"}}
SCOPE.update({
    "started_at_previously_verified_gym_interior_landing":True,"full_gym_puzzle_validated":False,
    "exact_whitney_hgss_trainer_key":30,"battle_portrait_is_generic_stock_placeholder":True,
    "battle_portrait_stock_blob":PORTRAIT_BLOB,"retains_existing_regional_callbacks":True,
    "native_synthetic_party_level":80,"whitney_t45_attract_gift_tested":False,
    "heartgold_cinematic_or_rematch_tested":False,"booted_without_replaying_radio_or_hive":True,
})


def mount(game,stage,rows,serialize):
    payload,before,ids,widths=gym.mount(game,stage,rows,serialize)
    system=loads(payload[a.o.SYSTEM])
    system.attrs.update(dict(zip(("@start_map_id","@start_x","@start_y"),(ids[2],*gym.LAND),strict=True)))
    payload[a.o.SYSTEM]=serialize(system,a.o.NATIVE_SYSTEM_CLASSES)
    REQUIRE(loads(payload[a.o.SYSTEM])==system,"Início de Whitney fora da chegada já provada.")
    return payload,before,ids,widths


regional_pbs=gym.regional_pbs
preserve_tables=gym.preserve_tables


def team_pbs():
    lines=[f"[{TYPE},Whitney,0]",f"Items = {','.join(ITEMS)}"]
    for name,lv,item,ability_id,moves in TEAM:
        lines.append(f"Pokemon = {name},{lv}")
        if item:
            lines.append(f"    Item = {item}")
        if ability_id is not None:
            lines.append(f"    AbilityIndex = {ability_id}")
        lines.append(f"    Moves = {','.join(moves)}")
    return ("\n".join(lines)+"\n").encode("ascii")


def additional_files(game):
    out=gym.additional_files(game)
    git=lambda *argv: a.ci.run_git(game,*argv)
    REQUIRE(git("rev-parse",f"{a.preview.BASE_REV}:{PORTRAIT}")==PORTRAIT_BLOB and
            git("hash-object","--no-filters",PORTRAIT)==PORTRAIT_BLOB,
            "Retrato nativo de referência fora da revisão.")
    portrait=a.o.read(game,PORTRAIT,limit=64_000)
    REQUIRE(portrait.startswith(b"\x89PNG\r\n\x1a\n"),"Retrato de referência não é PNG.")
    return {**out, f"Graphics/Trainers/{TYPE}.png":portrait, TRAINER:team_pbs(),
            TYPE_PBS:f"[{TYPE}]\nName = Gym Leader\nGender = Female\nBaseMoney = 100\n".encode("ascii")}


def compile_stage():
    def rb(value):
        return "nil" if value is None else str(value) if isinstance(value,int) else ":"+value
    raw_team=",\n      ".join("["+','.join((rb(name),rb(lv),rb(item),rb(ability),"["+','.join(map(rb,moves))+"]"))+"]"
              for name,lv,item,ability,moves in TEAM)
    return f'''  target_types = "Data/{EXTRA_DATASETS[0]}"
  target_trainers = "Data/{EXTRA_DATASETS[1]}"
  old_types = load_data(target_types)
  old_trainers = load_data(target_trainers)
  raise "Invalid baseline trainer datasets" unless old_types.is_a?(Hash) && old_trainers.is_a?(Hash)
  GameData::Species.load
  GameData::Item.load
  GameData::Move.load
  GameData::Ability.load
  File.binwrite("{a.PHASE}","WHITNEY_TYPE_COMPILE")
  Compiler.send(:compile_trainer_types,"{TYPE_PBS}")
  types=load_data(target_types)
  raise "Whitney type outside baseline/additive contract" unless types.keys==[:{TYPE}] &&
    (types.keys & old_types.keys).empty?
  save_data(old_types.merge(types),target_types)
  GameData::TrainerType.load
  File.binwrite("{a.PHASE}","WHITNEY_TEAM_COMPILE")
  Compiler.send(:compile_trainers,"{TRAINER}")
  trainers=load_data(target_trainers)
  entry=trainers[[:{TYPE},"Whitney",0]]
  expected=[{raw_team}]
  raise "Whitney HGSS v0 party, orders, moves, berries or items diverged" unless entry &&
    trainers.keys==[[:{TYPE},"Whitney",0]] && (trainers.keys & old_trainers.keys).empty? &&
    entry.items==[{','.join(map(rb,ITEMS))}] &&
    entry.pokemon.map {{ |pkmn| pkmn.values_at(:species,:level,:item,:ability_index,:moves) }}==expected
  save_data(old_trainers.merge(trainers),target_trainers)
  [[target_types,old_types],[target_trainers,old_trainers]].each do |file,previous|
    compiled=load_data(file)
    raise "Unrelated native trainer row changed" unless compiled.length==previous.length+1 &&
      previous.all? {{ |key,row| Marshal.dump(row)==Marshal.dump(compiled.fetch(key)) }}
  end
  File.binwrite("{READY}","{READY_VALUE}")
  File.binwrite("{a.PHASE}","WHITNEY_TEAM_VERIFIED")
'''


def config(token,ids):
    REQUIRE(re.fullmatch(r"[0-9a-f]{24}",token),"Token regional inválido.")
    return ("JOHTO_GOLDENROD_WHITNEY_CONFIG_V1\n"+token+"\n"+",".join(map(str,ids))+"\n").encode("ascii")


def proof(raw,token,ids):
    REQUIRE(len(raw)<1400 and raw.endswith(b"\n"),"Recibo da Whitney inválido.")
    lines=raw.decode("ascii").splitlines()
    REQUIRE(len(lines)==11 and lines[:2]==["JOHTO_GOLDENROD_WHITNEY_RESULT_V1",token] and
            all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",s) for s in lines[2:]),
            "Wire da Whitney inválido.")
    _,c,w=ids
    start,legs,stance,early,battle,events,strength,back,audit=[list(map(int,s.split(","))) for s in lines[2:]]
    REQUIRE(start==[w,*gym.LAND] and legs==LEGS and stance==[w,*gym.STANCE] and early==[0,0,0] and
            len(battle)==7 and battle[:4]==[1,1,0,0] and (1<=battle[4]<=12) and battle[5:]==[0,0] and
            events==[1,0,1,1,0,1] and strength==[0,1] and back==[w,*gym.EXIT,c,*gym.STREET] and
            audit==[STEPS,STEPS,0,0],"Prova não confirma KOs reais, Plain posterior única ou preservação.")
    return {"native_walk_legs":LEGS,"native_step_callbacks":STEPS,"native_hgss_whitney_party":TEAM,
            "native_trainer_items":ITEMS,"native_battle_decision":1,"whitney_opponent_hp_after_victory":[0,0],
            "native_winning_move_choices":battle[4],"native_whitney_fight_started_once":True,
            "plain_claim_before_victory_refused":True,"plain_absent_within_scene_and_immediately_after_win":True,
            "plain_granted_once_on_later_action_button":True,"duplicate_plain_claim_refused":True,
            "regional_achievements_after":["HIVE","PLAIN"],"native_decades_badges_unchanged":True,
            "strength_permission_still_requires_tool":True,"synthetic_autosaves":0}


if __name__=="__main__":
    try:
        gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto regional Whitney não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
