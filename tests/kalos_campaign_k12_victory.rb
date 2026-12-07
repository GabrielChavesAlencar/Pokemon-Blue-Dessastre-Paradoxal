# Historical isolated meeting/results are fixtures; gates and region registry are real.
require "json"
require "tmpdir"
require "fileutils"
ROOT=File.expand_path("..",__dir__)
class PokemonGlobalMetadata; attr_accessor :partner; end
module BlueRegionData
  REGISTRY=JSON.parse(File.read(File.join(ROOT,"site/public/data/regions.json")))
end
require_relative "../scripts/battle_polish/Regions"
require_relative "../scripts/regions/KalosOpeningStory"
module BlueKalosPokemonVillage
  def self.flags; BlueKalosOpening.flags; end
  def self.wulfric_met?; $wulfric_met; end
end
%w[KalosSnowbelleGym KalosFinalRoutes KalosVictoryRoad].each do |name|
  require_relative "../scripts/regions/#{name}"
end
class Mon
  def egg?; false; end
  def fainted?; false; end
end
Event=Struct.new(:id,:name,:map_id,:x,:y)
Actor=Struct.new(:event) do
  def pbFacingEvent(_); event; end
end
Player=Struct.new(:party) do
  def female?; true; end
end
module TrainerBattle
  def self.start_core(*args)
    $fights << args
    hook,$on_battle=$on_battle,nil; hook.call if hook
    $game_temp.battle_rules.clear
    $outcome
  end
end
module BattleCreationHelperMethods
  def self.skip_battle?; false; end
end
def _INTL(text,*); text; end
def pbMessage(*)
  hook,$on_dialogue=$on_dialogue,nil; hook.call if hook
end
def setBattleRule(*args); $game_temp.battle_rules[:fixture]=args; end
def check(ok,label); raise label unless ok; end
road=BlueKalosVictoryRoad
route=BlueKalosFinalRoutes
builder=File.read(File.join(ROOT,"scripts/regions/kalos_victory_road.py"))
id,name,x,y=road::ROBBIE_GATE
check(builder.scan("(#{id}, (#{x}, #{y}), \"#{name}\", \"robbie\")").length==1,
      "Robbie binding no longer matches authoring")
Dir.mktmpdir("kalos-k12-victory-source") do |fixture|
  Dir.chdir(fixture) do
    $PokemonGlobal=PokemonGlobalMetadata.new
    state=$PokemonGlobal.blue_regions=BlueRegions.new_state("KALOS")
    local=BlueKalosOpening.flags
    $player=Player.new([Mon.new]); $bag=nil
    $game_temp=Struct.new(:battle_rules).new({})
    $fights=[]; $outcome=1; $on_dialogue=nil; $on_battle=nil
    $wulfric_met=true
    $game_map=Struct.new(:map_id,:events).new(5914,{})
    robbie=Event.new(id,name,$game_map.map_id,x,y)
    $game_map.events[id]=robbie
    $game_player=Actor.new(robbie)
    FileUtils.mkdir_p("Data")
    [BlueKalosSnowbelleGym,route,road].each { |mod| File.write(mod::READY_FILE,mod::READY_VALUE) }
    local["anistar_olympia_won"]=true
    road::BADGES.each { |badge| check(BlueRegions.award(state,"KALOS",badge),"cannot seed prior #{badge}") }
    check(!route.open? && !road.badges_ready? && !road.robbie && $fights.empty?,
          "eight badges without Wulfric receipt opened route")
    local["snowbelle_wulfric_won"]=true
    check(route.open? && !route.waterfall_allowed? && road.badges_ready? && !road.entry_open?,
          "dry route depended on optional Waterfall or bypassed Robbie")
    $game_player.event=robbie.dup
    check(!road.robbie && $fights.empty?, "nearby/copy NPC opened entry")
    $game_player.event=robbie
    $on_dialogue=-> { $game_player.event=nil }
    check(!road.robbie && $fights.empty?, "stale dialogue started Robbie match")
    $game_player.event=robbie
    $outcome=2
    check(!road.robbie && !road.entry_open?,"loss awarded Robbie passage")
    $outcome=1
    $on_battle=-> { $game_player.event=nil }
    check(!road.robbie && !road.entry_open?,"outdated Robbie battle opened passage")
    $game_player.event=robbie
    $on_dialogue=-> { check(!road.robbie,"nested Robbie resumed battle") }
    check(road.robbie && !road.robbie && road.entry_open? && !road.upper_open? &&
          $fights==Array.new(3,[:BLUE_KALOS_VICTORY_GATE,"Robbie",0]),
          "entry not once without distinct rival proof")
    rival=Event.new(5002,"VICTORY_RIVAL",5915,19,8)
    $game_map=Struct.new(:map_id,:events).new(5915,{5002=>rival})
    $game_player.event=rival
    check(!road.rival && !road.upper_open? && $fights.length==3,"missing Kalos starter admitted")
    local["starter"]="FROAKIE"
    $outcome=2
    check(!road.rival && !road.upper_open?,"rival loss opened summit")
    $outcome=1
    check(road.rival && road.upper_open? && !road.rival &&
          $fights.last==[:BLUE_KALOS_VICTORY_RIVAL_M,"Calem",2] &&
          !local.key?("kalos_victory_rival_gift"),"true starter variant or optional reward guard changed")
    local["starter"]="CHESPIN"
    check(!road.upper_open?,"wrong starter variant after fight admitted")
    local["starter"]="FROAKIE"
    state["achievements"]["KALOS"].delete("PSYCHIC")
    check(!route.open? && !road.entry_open? && !road.upper_open?,"badge loss failed to close derived paths")
  end
end
puts "KALOS_K12_SOURCE_FINAL_ROUTES_OK dry=iceberg_without_waterfall robbie=5001:14,8_once summit=starter_variant optional_waterfall=not_opened"
