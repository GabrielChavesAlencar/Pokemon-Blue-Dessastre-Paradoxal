# Source-only late gym proof. Prior entry, battle and rewards are fixture boundaries.
require "json"
require "tmpdir"
require "fileutils"
ROOT=File.expand_path("..",__dir__)
class PokemonGlobalMetadata; end
module BlueRegionData
  REGISTRY=JSON.parse(File.read(File.join(ROOT,"site/public/data/regions.json")))
end
require_relative "../scripts/battle_polish/Regions"
require_relative "../scripts/regions/KalosOpeningStory"
module BlueKalosSnowbelleApproach
  def self.flags; BlueKalosOpening.flags if $isolated_approach; end
end
%w[KalosPokemonVillage KalosSnowbelleGym].each do |name|
  require_relative "../scripts/regions/#{name}"
end
class Mon
  def egg?; false; end
  def fainted?; false; end
end
module TrainerBattle
  def self.start_core(*args)
    $battles << args
    $game_temp.battle_rules.clear
    $outcome
  end
end
module BattleCreationHelperMethods
  def self.skip_battle?; false; end
end
module GameData
  class Item
    def self.try_get(id); Struct.new(:move).new($move) if id==:TM13; end
  end
end
def _INTL(text,*); text; end
def pbMessage(*); nil; end
def pbConfirmMessage(*)
  hook,$on_confirm=$on_confirm,nil
  hook.call if hook
  $confirm
end
def setBattleRule(*args); $game_temp.battle_rules[:fixture]=args; end
def pbReceiveItem(id)
  return false unless $space
  $items << id
  true
end
def check(ok,label); raise label unless ok; end
gym=BlueKalosSnowbelleGym
village=BlueKalosPokemonVillage
registry=BlueRegionData::REGISTRY.fetch("regions").fetch("KALOS").fetch("milestones")
check(gym::PREVIOUS==registry[0,7] && gym::BADGE==registry.last,"badge list/schema differs")
source=File.read(File.join(ROOT,"scripts/regions/kalos_snowbelle_gym.py"))
check(source.include?("[BLUE_KALOS_WULFRIC_LEADER,Wulfric,0]") &&
      [["ABOMASNOW",56],["CRYOGONAL",55],["AVALUGG",59]].all? { |species,lv|
         source.include?("(\"#{species}\", #{lv},")
      },"authored leader roster source absent")
Dir.mktmpdir("kalos-k12-snowbelle-source") do |fixture|
  Dir.chdir(fixture) do
    $PokemonGlobal=PokemonGlobalMetadata.new
    state=$PokemonGlobal.blue_regions=BlueRegions.new_state("KALOS")
    local=BlueKalosOpening.flags
    $player=Struct.new(:party,:badges).new([Mon.new],Array.new(8,true))
    prior=$player.badges.dup
    $game_temp=Struct.new(:battle_rules).new({})
    $isolated_approach=false; $confirm=true; $on_confirm=nil
    $outcome=1; $space=false; $move=:ICEBEAM; $battles=[]; $items=[]
    FileUtils.mkdir_p("Data")
    [village,gym].each { |mod| File.write(mod::READY_FILE,mod::READY_VALUE) }
    local["anistar_olympia_won"]=true
    gym::PREVIOUS.each { |badge| check(BlueRegions.award(state,"KALOS",badge),"could not seed #{badge}") }
    previous=state["achievements"]["KALOS"].dup
    check(!gym.gym_open? && !village.meet_wulfric,"blocked previous lane still opened gym")
    $isolated_approach=true
    check(!gym.gym_open? && village.meet_wulfric && !village.meet_wulfric && gym.gym_open?,
          "Wulfric village record not required or not once")
    gym::PREVIOUS.each do |badge|
      state["achievements"]["KALOS"]=previous-[badge]
      check(!gym.gym_open? && !gym.arena_open? && !gym.wulfric,"missing #{badge} opened challenge")
    end
    [nil,false,{},{"HOENN"=>previous},{"KALOS"=>nil},{"KALOS"=>{BUG:true}},
     {"KALOS"=>previous+[previous.first]}, {"KALOS"=>previous+[:ICEBERG]},
     {"KALOS"=>previous+["FOREIGN"]}].each do |invalid|
      state["achievements"]=invalid
      check(!gym.gym_open? && !gym.arena_open? && !gym.iceberg_open?,
            "malformed achievements reached challenge: #{invalid.inspect}")
    end
    state["achievements"]={"KALOS"=>previous.dup,"HOENN"=>["STONE"]}
    check(gym.gym_open? && !gym.arena_open? && !gym.wulfric,"valid records did not open only stage one")
    local["anistar_olympia_won"]=false
    check(!gym.gym_open?,"badge array substituted Olympia")
    local["anistar_olympia_won"]=true
    gym::WINGS.each do |side,(target,guards)|
      check(!gym.rotate(side),"disk turned before trainers")
      guards.each do |key|
        $outcome=2
        check(!gym.battle(key) && !gym.rotate(side),"loss turned disc")
        $outcome=1
        check(gym.battle(key) && !gym.battle(key) &&
              $battles.last==[*gym::TRAINERS.fetch(key),0],"wrong trainer or duplicate")
      end
      $confirm=false
      check(!gym.rotate(side) && gym.orientation(local,side)==0,"decline turned disc")
      $confirm=true
      $on_confirm=-> { state["achievements"]["KALOS"]=previous+[previous.first] }
      check(!gym.rotate(side) && gym.orientation(local,side)==0,"corrupt badge mid-confirm passed")
      state["achievements"]["KALOS"]=previous.dup
      target.times { check(gym.rotate(side),"legitimate disk rotation denied") }
      check(gym.orientation(local,side)==target,"disk did not point at center")
      check(!gym.arena_open?,"one side opened arena") if side==:west
    end
    check(gym.arena_open? && !gym.iceberg_open?,"puzzle substituted Wulfric result")
    $outcome=2
    check(!gym.wulfric && !gym.iceberg_open?,"leader loss gave Iceberg")
    $outcome=1; $move=:WRONG
    check(gym.wulfric && gym.iceberg_open? && $items.empty? &&
          state["achievements"]=={"KALOS"=>previous+["ICEBERG"],"HOENN"=>["STONE"]} &&
          $player.badges==prior,"Iceberg not unique/local or wrong TM granted")
    $move=:ICEBEAM
    check(!gym.wulfric && !local.key?("snowbelle_tm13_received"),"full bag wrote TM13")
    $space=true
    check(gym.wulfric && !gym.wulfric && $items==[:TM13] &&
          $battles.count([:BLUE_KALOS_WULFRIC_LEADER,"Wulfric",0])==2,
          "TM13 repeated or rematched")
  end
end
puts "KALOS_K12_SOURCE_SNOWBELLE_OK prior=7_unique malformed=denied village=required discs=two_and_4_trainers iceberg=one_local tm13=once"
