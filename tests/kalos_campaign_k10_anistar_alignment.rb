# Source-only. Anistar's local logic is real; reachable profile, battle and UI are fixtures.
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
module BlueKalosRoute17Trail
  def self.flags; BlueKalosOpening.flags; end
  def self.open?; !!(flags && $isolated_entry); end
end
module BlueKalosLaverreTrail
  def self.route_open?; !!BlueKalosOpening.regional_state; end
  def self.flags; BlueKalosOpening.flags; end
end
%w[KalosLaverreServices KalosLaverreGym KalosAnistar].each do |name|
  require_relative "../scripts/regions/#{name}"
end
class Mon
  def egg?; false; end
  def fainted?; false; end
end
Event=Struct.new(:id,:name,:map_id,:x,:y)
Actor=Struct.new(:event,:x,:y) do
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
    def self.try_get(id); Struct.new(:move).new($move) if id==:TM04; end
  end
end
def _INTL(text,*); text; end
def pbMessage(*); $messages+=1; end
def pbConfirmMessage(*)
  hook,$on_confirm=$on_confirm,nil
  hook.call if hook
  $confirm
end
def setBattleRule(*args); $game_temp.battle_rules[:fixture]=args; end
def pbReceiveItem(id)
  return false unless $space
  $received << id
  true
end
def check(ok,label); raise label unless ok; end
sky=BlueKalosAnistar
author=File.read(File.join(ROOT,"scripts/regions/kalos_anistar.py"))
sky::ALIGNMENT_EVENTS.each do |kind,(id,name,x,y)|
  check(author.scan("(#{id}, (#{x}, #{y}), \"#{name}\", \"align(:#{kind})\")").length==1,
        "authored panel mapping differs")
end
Dir.mktmpdir("kalos-k10-anistar-source") do |fixture|
  Dir.chdir(fixture) do
    $PokemonGlobal=PokemonGlobalMetadata.new
    state=$PokemonGlobal.blue_regions=BlueRegions.new_state("KALOS")
    local=BlueKalosOpening.flags
    $player=Struct.new(:party,:badges).new([Mon.new],Array.new(8,true))
    native=$player.badges.dup
    $game_temp=Struct.new(:battle_rules).new({})
    # MapID 5913 is synthetic; names/coordinates are from the Anistar binder.
    by_symbol=sky::ALIGNMENT_EVENTS.to_h { |k,(id,n,x,y)| [k,Event.new(id,n,5913,x,y)] }
    events=by_symbol.values.to_h { |event| [event.id,event] }
    $game_map=Struct.new(:map_id,:events).new(5913,events)
    $game_player=Actor.new(by_symbol.fetch(:star),13,18)
    $isolated_entry=false; $confirm=true; $on_confirm=nil; $messages=0
    $result=1; $space=false; $move=:CALMMIND; $received=[]; $fights=[]
    FileUtils.mkdir_p("Data")
    File.write(sky::READY_FILE,sky::READY_VALUE)
    File.write(BlueKalosLaverreGym::READY_FILE,BlueKalosLaverreGym::READY_VALUE)
    check(!sky.open? && !sky.align(:star) && !sky.olympia && $fights.empty?,
          "isolated source bypassed an unopened prior path")
    $isolated_entry=true
    check(sky.open? && !sky.arena_open? && !sky.psychic_open?,"bad isolated source baseline")
    star=by_symbol.fetch(:star)
    $game_player.event=star.dup
    check(!sky.align(:star) && !local.key?("anistar_alignment_next"),"same-looking but separate event passed")
    $game_player.event=star
    $confirm=false
    check(!sky.align(:star) && !local.key?("anistar_alignment_next"),"cancel advanced")
    $confirm=true
    $on_confirm=-> { $game_player.event=by_symbol.fetch(:moon) }
    check(!sky.align(:star) && !local.key?("anistar_alignment_next"),"changed contact after confirmation accepted")
    $game_player.event=star
    $on_confirm=-> { local["anistar_alignment_next"]=1 }
    check(!sky.align(:star) && local["anistar_alignment_next"]==1,
          "old choice overwrote newer puzzle state")
    local.delete("anistar_alignment_next")
    check(sky.align(:star) && local["anistar_alignment_next"]==1,"star did not start")
    $game_player.event=by_symbol.fetch(:sun)
    check(!sky.align(:sun) && local["anistar_alignment_next"]==0 &&
          !local.key?("anistar_alignment_complete"),"out-of-order symbol did not reset")
    sky::ALIGNMENT.each_with_index do |symbol,i|
      $game_player.event=by_symbol.fetch(symbol)
      $on_confirm=-> { check(!sky.align(symbol),"nested panel call ran") }
      check(sky.align(symbol) && local["anistar_alignment_next"]==i+1,"ordered constellation missing")
    end
    check(!sky.arena_open? && !sky.psychic_open? && !sky.olympia,"alignment alone opened arena")
    sky::TRAINERS.each do |key,(n,receipt)|
      $result=2
      check(!sky.battle(key) && !local.key?(receipt),"loss opened trainer gate")
      $result=1
      check(sky.battle(key) && !sky.battle(key) &&
            $fights.last==[:BLUE_KALOS_ANISTAR_PSYCHIC,n,0],"wrong trainer or duplicated win")
    end
    exit_port=Event.new(1,"Kalos Portal ANISTAR",5913,13,18)
    events[1]=exit_port
    check(sky.arena_open? && !sky.flare_holo_at_gym_exit(exit_port),"Holo played before Olympia")
    $result=2
    check(!sky.olympia && !sky.psychic_open?,"defeat gave Psychic Badge")
    $result=1; $move=:WRONG
    check(sky.olympia && sky.psychic_open? && $received.empty? &&
          state["achievements"]=={"KALOS"=>["PSYCHIC"]} && $player.badges==native,
          "wrong TM04 or nonregional badge granted")
    $move=:CALMMIND
    check(!sky.olympia && !local.key?("anistar_tm04_received"),"full bag set TM04 receipt")
    $space=true
    check(sky.olympia && !sky.olympia && $received==[:TM04] &&
          $fights.count([:BLUE_KALOS_OLYMPIA_LEADER,"Olympia",0])==2,"rematch or duplicate Calm Mind")
    check(!sky.flare_holo_at_gym_exit(exit_port.dup) && sky.flare_holo_at_gym_exit(exit_port) &&
          !sky.flare_holo_at_gym_exit(exit_port) && local[sky::FLARE_HOLO_SEEN]==true,
          "Holo receipt awarded without correct egress or did not persist")
  end
end
puts "KALOS_K10_SOURCE_ANISTAR_OK panels=3_exact stale_dialogue=denied trainers=2 psychic=kalos_only holo=outbound_once r17_crossing=not_proven"
