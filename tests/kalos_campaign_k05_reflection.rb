# Source-only: real regional predicates and callbacks, instrumented game boundaries.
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
module BlueKalosGlittering
  def self.flags; BlueKalosOpening.flags; end
end
%w[KalosCyllage KalosCyllageField KalosGeosenge KalosReflection].each do |path|
  require_relative "../scripts/regions/#{path}"
end
module BattleCreationHelperMethods
  def self.skip_battle?; $skip; end
end
module GameData
  class Trainer
    def self.exists?(*args); $registered && args==BlueKalosReflection::R11_DUO; end
  end
end
module TrainerBattle
  def self.start_core(*args)
    $calls << [args,$game_temp.battle_rules.dup]
    hook,$battle_hook=$battle_hook,nil
    hook.call if hook
    $game_temp.battle_rules.clear
    $outcome
  end
end
Mon=Struct.new(:fainted) do
  def egg?; false; end
  def fainted?; fainted; end
end
Player=Struct.new(:party,:badges) do
  def able_pokemon_count; party.count { |p| !p.fainted? }; end
end
Actor=Struct.new(:x,:y,:direction,:facing) do
  def pbFacingEvent(_); facing; end
end
Event=Struct.new(:id,:name,:map_id,:x,:y)
Temp=Struct.new(:battle_rules) do
  def clear_battle_rules; battle_rules.clear; end
end
def _INTL(text,*); text; end
def pbMessage(text,*)
  hook,$message_hook=$message_hook,nil
  hook.call if hook
end
def pbConfirmMessage(*); $confirm; end
def setBattleRule(*rules)
  raise "foreign rules were commandeered" unless $game_temp.battle_rules.empty?
  $game_temp.battle_rules[:fixture]=rules
end
def check(ok,label); raise label unless ok; end
def controlled_error
  yield
  raise "expected fixture battle error"
rescue RuntimeError => e
  raise unless e.message=="fixture battle error"
end
def setup
  $PokemonGlobal=PokemonGlobalMetadata.new
  $PokemonGlobal.blue_regions=BlueRegions.new_state("KALOS")
  BlueKalosOpening.flags.update("glittering_flare_entrance"=>true,"glittering_flare_lower"=>true,
                                "glittering_flare_pair"=>true,"glittering_fossil"=>"SAILFOSSIL")
  $player=Player.new([Mon.new(false),Mon.new(false)],Array.new(8,true))
  $game_player=Actor.new(24,10,8,nil)
  $game_map=Struct.new(:map_id,:events).new(5903,{})
  $game_temp=Temp.new({})
  $calls=[]; $skip=false; $outcome=1; $confirm=true; $registered=true
  $message_hook=nil; $battle_hook=nil
  $PokemonGlobal.blue_regions
end
geo=BlueKalosGeosenge
cave=BlueKalosReflection
Dir.mktmpdir("kalos-k05-reflexos-source") do |fixture|
  Dir.chdir(fixture) do
    state=setup; f=BlueKalosOpening.flags; before=$player.badges.dup
    FileUtils.mkdir_p("Data")
    File.write(geo::READY_FILE,geo::READY_VALUE)
    File.write(cave::READY_FILE,cave::READY_VALUE)
    check(!geo.battle(:flare_one) && !geo.geo_open? && !cave.cave_open?, "missing CLIFF passed")
    check(BlueRegions.award(state,"KALOS","CLIFF"),"could not seed prior badge")
    [:flare_one,:flare_two,:flare_three].each_with_index do |key,i|
      check(!geo.geo_open? && !geo.battle(:korrina) && !cave.cave_open?, "fewer than three Flare unlocked path")
      check(geo.battle(key) && !geo.battle(key) && $calls.length==i+1, "Flare win not exactly once")
    end
    check(geo.geo_open? && !geo.r11_open? && !geo.battle(:emanuel), "R11 lacks Korrina")
    $message_hook=-> { $game_temp.battle_rules[:external]="keep me" }
    check(!geo.battle(:korrina) && $calls.length==3 && $game_temp.battle_rules=={external:"keep me"},
          "foreign post-dialogue rules overwritten")
    $game_temp.battle_rules.clear
    map=$game_map
    $message_hook=-> { $game_map=map.dup }
    check(!geo.battle(:korrina) && $calls.length==3, "stale world launched battle")
    $game_map=map
    actor=$game_player
    $message_hook=-> { $game_player=actor.dup }
    check(!geo.battle(:korrina) && $calls.length==3, "replaced actor launched battle")
    $game_player=actor
    $message_hook=-> { actor.direction=4 }
    check(!geo.battle(:korrina) && $calls.length==3, "changed actor position passed")
    actor.direction=8
    $message_hook=-> { check(!geo.battle(:korrina),"nested UI launched duplicate battle") }
    $outcome=2
    check(!geo.battle(:korrina) && !geo.r11_open?, "loss opened R11")
    $outcome=1
    $battle_hook=-> { $game_player=actor.dup }
    check(!geo.battle(:korrina) && !geo.r11_open?, "stale postbattle actor gained victory")
    $game_player=actor
    $battle_hook=-> { raise "fixture battle error" }
    controlled_error { geo.battle(:korrina) }
    check($game_temp.battle_rules.empty?, "owned rules left after exception")
    $battle_hook=-> {
      $game_temp.battle_rules.replace({external:"replacement"})
      raise "fixture battle error"
    }
    controlled_error { geo.battle(:korrina) }
    check($game_temp.battle_rules=={external:"replacement"}, "foreign same-object rules cleared on error")
    $game_temp.battle_rules.clear
    old_temp=$game_temp
    $battle_hook=-> {
      $game_temp=Temp.new({external:"new temp"})
      raise "fixture battle error"
    }
    controlled_error { geo.battle(:korrina) }
    check($game_temp.battle_rules=={external:"new temp"}, "foreign temp cleared on error")
    $game_temp=old_temp
    old_temp.battle_rules.clear
    check(geo.battle(:korrina) && !geo.battle(:korrina) && geo.r11_open? && !cave.cave_open?,
          "Korrina win did not open only R11")
    check(state["achievements"]=={"KALOS"=>["CLIFF"]} && $player.badges==before,
          "first Korrina granted a gym badge")
    sign=Event.new(1303,"KALOS_R11_CAVE_SIGN",map.map_id,24,9)
    map.events[1303]=sign
    actor.facing=sign.dup
    hits=$calls.length
    check(!cave.route_sign && $calls.length==hits, "copy of authored contact passed")
    actor.facing=sign
    $player.party.last.fainted=true
    check(!cave.route_sign && $calls.length==hits, "one able Pokémon entered double")
    $player.party.last.fainted=false
    $registered=false
    check(!cave.route_sign && $calls.length==hits, "missing double roster passed")
    $registered=true; $confirm=false
    check(!cave.route_sign && $calls.length==hits, "decline started double")
    $confirm=true; $outcome=2
    check(!cave.route_sign && !cave.cave_open?, "loss opened cave")
    $outcome=1
    check(cave.route_sign && cave.cave_open? && !cave.route_sign && $calls.length==hits+2,
          "double victory missing or duplicated")
    expected= [cave::R11_DUO,{fixture:["double","nopartner","canlose","cannotrun","outcome",-1]}]
    check($calls.last==expected,"double roster/rules changed")
    f.delete(cave::R11_DUO_WON)
    f["reflection_lane_won"]=true
    check(cave.cave_open? && !f.key?(cave::R11_DUO_WON),"older cave visitor was blocked or awarded invented proof")
    f.delete("reflection_lane_won")
    f["shalour_korrina_won"]=true
    check(!cave.cave_open? && BlueRegions.award(state,"KALOS","RUMBLE") &&
          cave.cave_open? && !f.key?(cave::R11_DUO_WON), "legacy Shalour receipt check changed")
    state["current"]="HOENN"
    check(!cave.cave_open? && !geo.r11_open?, "Kalos gate leaked outside its region")
  end
end
puts "KALOS_K05_SOURCE_REFLECTION_OK flare=3 geo_actor=stable foreign_rules=preserved r11=win_then_double legacy=kept_without_forgery"
