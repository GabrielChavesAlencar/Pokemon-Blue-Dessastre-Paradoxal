# Code-only test for R14, authored gym seals and Valerie. No graphics or engine.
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
module BlueKalosPowerGenerator
  def self.flags; BlueKalosOpening.flags; end
  def self.power_online?; $grid; end # Previous grid stage was proved separately.
end
%w[KalosPrismTower KalosLaverreTrail KalosLaverreServices KalosLaverreGym].each do |name|
  require_relative "../scripts/regions/#{name}"
end
class Mon
  def egg?; false; end
  def fainted?; false; end
end
Event=Struct.new(:id,:name,:map_id,:x,:y)
Map=Struct.new(:map_id,:events)
Actor=Struct.new(:event) do
  def pbFacingEvent(_); event; end
end
module TrainerBattle
  def self.start_core(*args)
    $fights << args
    $game_temp.battle_rules.clear
    $result
  end
end
module BattleCreationHelperMethods
  def self.skip_battle?; false; end
end
module GameData
  class Item
    def self.try_get(id); Struct.new(:move).new($move) if id==:TM99; end
  end
end
def _INTL(text,*); text; end
def pbMessage(*)
  hook,$on_message=$on_message,nil
  hook.call if hook
end
def pbReceiveItem(id)
  return false unless $space
  $received << id
  true
end
def setBattleRule(*args); $game_temp.battle_rules[:fixture]=args; end
def check(ok,label); raise label unless ok; end
gym=BlueKalosLaverreGym
route=BlueKalosLaverreTrail
producer=File.read(File.join(ROOT,"scripts/regions/kalos_laverre_gym.py"))
gym::SEAL_EVENTS.each do |side,(id,name,x,y)|
  check(producer.scan("(#{id}, (#{x}, #{y}), \"#{name}\", \"seal(:#{side})\")").length==1,
        "authored seal binding changed")
end
Dir.mktmpdir("kalos-k09-laverre-source") do |fixture|
  Dir.chdir(fixture) do
    $PokemonGlobal=PokemonGlobalMetadata.new
    state=$PokemonGlobal.blue_regions=BlueRegions.new_state("KALOS")
    local=BlueKalosOpening.flags
    $player=Struct.new(:party,:badges).new([Mon.new],Array.new(8,true))
    prior=$player.badges.dup
    $game_temp=Struct.new(:battle_rules).new({})
    $grid=false; $result=1; $space=false; $move=:DAZZLINGGLEAM; $on_message=nil
    $fights=[]; $received=[]
    maps=gym::SEAL_EVENTS.to_a.each_with_index.to_h do |(side,(id,name,x,y)),i|
      mapid=5908+i # Synthetic, not a requested MapID.
      [side,Map.new(mapid,{id=>Event.new(id,name,mapid,x,y)})]
    end
    $game_player=Actor.new(nil)
    FileUtils.mkdir_p("Data")
    File.write(route::READY_FILE,route::READY_VALUE)
    File.write(gym::READY_FILE,gym::READY_VALUE)
    check(!route.route_open? && !gym.gym_open?,"fresh state unlocked Laverre")
    check(BlueRegions.award(state,"KALOS","VOLTAGE"),"could not seed prior local badge")
    local["prism_clemont_won"]=true
    check(!route.route_open? && !gym.gym_open?,"blackout failed to close trail")
    $grid=true
    local.delete("prism_clemont_won")
    check(!route.route_open? && !gym.gym_open?,"VOLTAGE alone opened trail")
    local["prism_clemont_won"]=true
    check(route.route_open? && gym.gym_open? && !gym.arena_open? &&
          !gym.valerie && $fights.empty?,"route receipt bypassed gym seals")
    [:west,:east].each do |side|
      other=side==:west ? :east : :west
      $game_map=maps.fetch(side)
      event=$game_map.events.fetch(3303)
      $game_player.event=event
      key, trainers=gym::SEALS.fetch(side)
      check(!gym.seal(side) && !local.key?(key),"seal before trainers")
      trainers.each_with_index do |trainer,i|
        name,_=gym::TRAINERS.fetch(trainer)
        $result=2
        check(!gym.battle(trainer) && !gym.seal(side),"loss counted for seal")
        $result=1
        check(gym.battle(trainer) && !gym.battle(trainer) &&
              $fights.last==[:BLUE_KALOS_LAVERRE_FURISODE,name,0],"wrong trainer call or duplicate")
        check(!gym.seal(side),"seal before second trainer") if i==0
      end
      $game_player.event=event.dup
      check(!gym.seal(side) && !local.key?(key),"same ID/name but wrong object allowed")
      $game_player.event=maps.fetch(other).events.fetch(3303)
      check(!gym.seal(side) && !local.key?(key),"cross-wing same ID allowed")
      $game_player.event=event
      original=event.x
      event.x+=1
      check(!gym.seal(side) && !local.key?(key),"wrong tile allowed")
      event.x=original
      $on_message=-> { check(!gym.seal(side),"reentrant seal wrote twice") }
      check(gym.seal(side) && !gym.seal(side) && local[key]==true,"legitimate seal not once")
      if side==:west
        check(!gym.arena_open? && !gym.valerie,"west seal only opened arena")
      end
    end
    check(gym.arena_open? && !gym.fairy_open?,"two seals awarded Fairy")
    $result=2
    check(!gym.valerie && !gym.fairy_open?, "loss gave Fairy")
    $result=1; $move=:WRONG
    check(gym.valerie && gym.fairy_open? && $received.empty? &&
          $player.badges==prior && state["achievements"]=={"KALOS"=>["VOLTAGE","FAIRY"]},
          "badge scope changed or wrong TM99 awarded")
    $move=:DAZZLINGGLEAM
    check(!gym.valerie && !local.key?("laverre_tm99_received"), "full bag wrote final reward")
    $space=true
    check(gym.valerie && !gym.valerie && $received==[:TM99] &&
          $fights.count([:BLUE_KALOS_VALERIE_LEADER,"Valerie",0])==2,
          "reward retry duplicated TM or rematched")
    state["current"]="HOENN"
    check(!gym.fairy_open? && !route.route_open?,"foreign region inherited receipts")
  end
end
puts "KALOS_K09_SOURCE_LAVERRE_GYM_OK route14=power_and_voltage seals=2_exact_same_id_separate_wings trainers=4 fairy=kalos_only tm99=once"
