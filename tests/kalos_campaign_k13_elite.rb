# Independent source proof; trust boundary for prior travel, UI and combat modeled.
require "tmpdir"
require "fileutils"
ROOT=File.expand_path("..",__dir__)
class PokemonGlobalMetadata
  attr_accessor :blue_regions,:partner
end
require_relative "../scripts/regions/KalosOpeningStory"
module BlueKalosVictoryRoad
  def self.flags; BlueKalosOpening.flags; end
  def self.badges_ready?; $badge_test && !!flags; end
  def self.upper_open?; $rival_test && !!flags; end
end
require_relative "../scripts/regions/KalosLeagueEntry"
require_relative "../scripts/regions/KalosLeagueWings"
class Mon
  def egg?; false; end
  def fainted?; false; end
end
Event=Struct.new(:id,:name,:map_id,:x,:y)
Map=Struct.new(:map_id,:events)
Actor=Struct.new(:event) do
  def pbFacingEvent(_); event; end
end
module GameData
  class Trainer
    def self.exists?(*args); $roster_db.include?(args); end
  end
end
module TrainerBattle
  def self.start_core(*args)
    $fights << args
    hook,$on_battle=$on_battle,nil; hook.call if hook
    $game_temp.battle_rules.clear
    $result
  end
end
module BattleCreationHelperMethods
  def self.skip_battle?; $skip; end
end
def _INTL(text,*); text; end
def pbMessage(_text, choices=nil, *); choices ? $choice : nil; end
def pbConfirmMessage(*)
  hook,$on_confirm=$on_confirm,nil; hook.call if hook
  $confirm
end
def setBattleRule(*args); $game_temp.battle_rules[:fixture]=args; end
def check(ok,label); raise label unless ok; end
entry=BlueKalosLeagueEntry
wings=BlueKalosLeagueWings
events=entry::CHAMBER_EVENTS
expected={malva: [:BLUE_KALOS_E4_MALVA,"Malva",0], siebold: [:BLUE_KALOS_E4_SIEBOLD,"Siebold",0],
          wikstrom: [:BLUE_KALOS_E4_WIKSTROM,"Wikstrom",0], drasna: [:BLUE_KALOS_E4_DRASNA,"Drasna",0]}
entry_code=File.read(File.join(ROOT,"scripts/regions/kalos_league_entry.py"))
wings_code=File.read(File.join(ROOT,"scripts/regions/kalos_league_wings.py"))
events.each do |key,(id,name,x,y)|
  producer=entry::INITIAL_CHAMBERS.include?(key.to_s) ? entry_code : wings_code
  check(producer.scan("(#{id}, (#{x}, #{y}), \"#{name}\", \"battle(:#{key})\")").length==1,
        "wrong authored chamber contact")
  kind, trainer=expected.fetch(key)
  check(producer.include?("(\"#{kind}\", \"#{trainer}\","),"missing authored PBS identity")
end
Dir.mktmpdir("kalos-k13-elite-source") do |fixture|
  Dir.chdir(fixture) do
    $PokemonGlobal=PokemonGlobalMetadata.new
    state=$PokemonGlobal.blue_regions={"version"=>1,"current"=>"KALOS","leagues"=>[]}
    local=BlueKalosOpening.flags
    $player=Struct.new(:party).new([Mon.new])
    $game_temp=Struct.new(:battle_rules).new({})
    $game_player=Actor.new(nil)
    $fights=[]; $skip=false; $choice=0; $confirm=true; $result=1
    $roster_db=expected.values
    $on_confirm=nil; $on_battle=nil; $badge_test=true; $rival_test=false
    maps=events.to_a.each_with_index.to_h do |(key,(id,name,x,y)),i|
      n=5916+i # Isolated synthetic MapID; no new identities are reserved.
      [key,Map.new(n,{id=>Event.new(id,name,n,x,y)})]
    end
    face=lambda do |key|
      $game_map=maps.fetch(key)
      $game_player.event=$game_map.events.values.first
    end
    face.call(:malva)
    FileUtils.mkdir_p("Data")
    [entry,wings].each { |mod| File.write(mod::READY_FILE,mod::READY_VALUE) }
    check(!entry.lobby_open? && !entry.registrar && !entry.battle(:malva),"missing prior path admitted")
    $rival_test=true
    check(entry.lobby_open? && !entry.room_open? && !entry.battle(:malva),"room opened without attempt")
    $confirm=false
    check(!entry.registrar && !entry.room_open?,"decline registered attempt")
    $confirm=true
    check(entry.registrar && entry.room_open? && wings.room_open? &&
          !entry.initial_rooms_clear? && !wings.all_rooms_clear?, "new attempt not scoped")
    File.unlink(wings::READY_FILE)
    face.call(:wikstrom)
    check(!entry.battle(:wikstrom) && $fights.empty?,"extra chamber without own readiness accepted")
    File.write(wings::READY_FILE,wings::READY_VALUE)
    check(wings.room_open? && !entry.initial_rooms_clear?,"authored optional wings order changed")
    face.call(:siebold)
    check(!entry.battle(:malva) && $fights.empty?,"same event ID in other wing permitted")
    face.call(:malva)
    contact=$game_player.event
    $on_confirm=-> { $game_player.event=contact.dup }
    check(!entry.battle(:malva) && $fights.empty?,"stale contact passed confirmation")
    face.call(:malva)
    $PokemonGlobal.partner=Object.new
    check(!entry.battle(:malva) && $fights.empty? && $PokemonGlobal.partner,
          "foreign partner was consumed or bypassed")
    $PokemonGlobal.partner=nil
    $roster_db=expected.values-[expected.fetch(:malva)]
    check(!entry.battle(:malva) && $fights.empty?, "uncompiled trainer roster was invoked")
    $roster_db=expected.values
    old=entry.attempt
    $on_confirm=-> { entry.replace_attempt(local,"active") }
    check(!entry.battle(:malva) && $fights.empty? && !entry.attempt.equal?(old),
          "new prior attempt received stale confirmation")
    face.call(:malva)
    $on_battle=-> { $game_player.event=nil }
    check(!entry.battle(:malva) && entry.attempt["wins"].empty?,"new actor contact credited old result")
    face.call(:siebold)
    $on_confirm=-> { check(!entry.battle(:siebold),"nested confirmation reentered chamber") }
    check(entry.battle(:siebold) && !entry.battle(:siebold) && !entry.initial_rooms_clear?,
          "initial chamber order/once changed")
    face.call(:malva)
    check(entry.battle(:malva) && entry.initial_rooms_clear? && !wings.all_rooms_clear?,
          "first two wins did not remain scoped to their rooms")
    face.call(:drasna)
    $result=5
    check(!entry.battle(:drasna) && entry.attempt=={"schema"=>1,"status"=>"failed","wins"=>{}} &&
          !entry.room_open? && !wings.room_open?, "draw did not invalidate this attempt")
    check(entry.registrar && entry.attempt["wins"].empty?,"registration preserved failed wins")
    $result=1
    [:malva,:siebold,:wikstrom,:drasna].each do |key|
      face.call(key)
      check(entry.battle(key) && !entry.battle(key) && $fights.last==expected[key],
            "authored opponent mismatch or repeated win")
    end
    check(wings.all_rooms_clear? && state["leagues"].empty?,
          "four wins missing or falsely awarded champion")
    $choice=2
    check(entry.registrar && entry.attempt["status"]=="abandoned" && entry.attempt["wins"].empty? &&
          !wings.all_rooms_clear?, "abandon did not clear attempt")
  end
end
puts "KALOS_K13_SOURCE_ELITE_OK rooms=4_exact_same_ids_scoped optional_wings=ready_any_order attempt=isolated draw_cancel_retry=guarded champion=not_awarded"
