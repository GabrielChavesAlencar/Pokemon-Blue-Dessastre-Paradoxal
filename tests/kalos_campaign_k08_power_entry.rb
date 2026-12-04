# Source-only. Real Ruby gates and registry; mocked battle results and event objects.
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
module BlueKalosCoumarineRail
  def self.flags; BlueKalosOpening.flags; end
end
%w[KalosCoumarineGym KalosRoute13Fly KalosPowerPlant KalosPowerGenerator KalosLumioseNorth].each do |name|
  require_relative "../scripts/regions/#{name}"
end
Mon=Struct.new(:fainted) do
  def egg?; false; end
  def fainted?; fainted; end
end
Actor=Struct.new(:event) do
  def pbFacingEvent(_); event; end
end
Event=Struct.new(:id,:name,:map_id,:x,:y)
module TrainerBattle
  def self.start_core(*args)
    $requested << args
    $game_temp.battle_rules.clear
    $result
  end
end
module BattleCreationHelperMethods
  def self.skip_battle?; $skip; end
end
def _INTL(text,*); text; end
def pbMessage(*)
  hook,$on_message=$on_message,nil
  hook.call if hook
end
def pbReceiveItem(*)
  raise "The Power Plant pass is local story permission, not a bag item"
end
def setBattleRule(*args); $game_temp.battle_rules[:fixture]=args; end
def check(ok,label); raise label unless ok; end
plant=BlueKalosPowerPlant
gen=BlueKalosPowerGenerator
road=BlueKalosRoute13Fly
city=BlueKalosLumioseNorth
id,name,x,y=plant::PASS_ROCK
source=File.read(File.join(ROOT,"scripts/regions/kalos_power_plant.py"))
check(source.scan("(#{id}, (#{x}, #{y}), \"#{name}\", \"recover_pass\")").length==1,
      "physical source event differs from runtime")
Dir.mktmpdir("kalos-k08-power-source") do |fixture|
  Dir.chdir(fixture) do
    $PokemonGlobal=PokemonGlobalMetadata.new
    state=$PokemonGlobal.blue_regions=BlueRegions.new_state("KALOS")
    local=BlueKalosOpening.flags
    $player=Struct.new(:party,:badges).new([Mon.new(false)],Array.new(8,true))
    badges=$player.badges.dup
    $game_temp=Struct.new(:battle_rules).new({})
    $result=1; $skip=false; $on_message=nil; $requested=[]
    # IDs are synthetic; event identity and the coordinates are the authored ones.
    rock=Event.new(id,name,5905,x,y)
    $game_map=Struct.new(:map_id,:events).new(5905,{id=>rock})
    $game_player=Actor.new(rock)
    FileUtils.mkdir_p("Data")
    File.write(plant::READY_FILE,plant::READY_VALUE)
    File.write(gen::READY_FILE,gen::READY_VALUE)
    File.write(city::READY_FILE,city::READY_VALUE)
    local["coumarine_ramos_won"]=true
    check(!road.route_open? && !plant.battle(:bridge) && !plant.recover_pass && !city.north_open?,
          "Ramos receipt alone unlocked R13")
    check(BlueRegions.award(state,"KALOS","PLANT"),"cannot seed previous local badge")
    local.delete("coumarine_ramos_won")
    check(!road.route_open? && !plant.access_open? && !plant.battle(:bridge),"PLANT alone opened R13")
    local["coumarine_ramos_won"]=true
    check(road.route_open? && !plant.access_open? && plant.crisis_phase==:power_cut &&
          !plant.recover_pass && !plant.battle(:entrance) && !plant.battle(:corridor) &&
          !gen.generator_open? && !city.north_open?, "early route unlock crossed a later gate")
    $skip=true
    check(!plant.battle(:bridge) && $requested.empty?, "skip started battle")
    $skip=false; $result=2
    check(!plant.battle(:bridge) && !plant.recover_pass,"loss unlocked pass")
    $result=1
    check(plant.battle(:bridge) && !plant.battle(:bridge) && !plant.access_open?,
          "bridge result acted as pass or retriggered battle")
    $game_player.event=rock.dup
    check(!plant.recover_pass && !plant.access_open?, "copy of contact authorized")
    $game_player.event=rock
    rock.map_id=5906
    check(!plant.recover_pass && !plant.access_open?, "wrong map for rock")
    rock.map_id=5905; rock.y+=1
    check(!plant.recover_pass && !plant.access_open?, "wrong tile for rock")
    rock.y=y; rock.name="OTHER_ROCK"
    check(!plant.recover_pass && !plant.access_open?, "wrong name for rock")
    rock.name=name
    $on_message=-> { check(!plant.recover_pass,"nested rock pickup repeated") }
    check(plant.recover_pass && !plant.recover_pass && plant.access_open? &&
          plant.crisis_phase==:lobby_contested && !plant.hall_open?,
          "pass not once or unlocked too much")
    check(!plant.battle(:corridor) && plant.battle(:entrance) &&
          !plant.battle(:entrance) && plant.hall_open? &&
          plant.crisis_phase==:entry_corridor_contested && !gen.generator_open?,
          "hall skipped lobby, or generator skipped corridor")
    check(plant.battle(:corridor) && !plant.battle(:corridor) &&
          plant.crisis_phase==:entry_corridor_secured && gen.generator_open? &&
          !gen.command_open? && !gen.power_online? && !city.north_open?,
          "early corridor prematurely powered Lumiose")
    local[gen::GRID]=gen::TRANSMITTING
    check(!gen.power_online? && !city.north_open? &&
          !road::LANDING_KEYS.include?("LUMIOSE_NORTE"),
          "injected grid flag or Fly whitelist bypassed combat gate")
    check($requested==[[:BLUE_KALOS_POWER_FLARE_M,"Recruta",0],
                       [:BLUE_KALOS_POWER_FLARE_M,"Recruta",0],
                       [:BLUE_KALOS_POWER_FLARE_M,"Recruta",1],
                       [:BLUE_KALOS_POWER_FLARE_F,"Recruta",2]] &&
          state["achievements"]=={"KALOS"=>["PLANT"]} && $player.badges==badges,
          "wrong variants or mutation outside the local story")
  end
end
puts "KALOS_K08_SOURCE_POWER_ENTRY_OK plant=badge_and_ramos bridge=win pass=2602:18,9_once lobby_corridor=ordered generator=only lumiose=off"
