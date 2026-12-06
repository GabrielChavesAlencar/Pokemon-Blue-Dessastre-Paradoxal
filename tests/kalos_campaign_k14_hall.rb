# Source-only endgame. Battle/Mega availability, prior path and actor are fixtures.
require "tmpdir"
require "fileutils"
ROOT=File.expand_path("..",__dir__)
class PokemonGlobalMetadata
  attr_accessor :blue_regions,:partner
end
require_relative "../scripts/regions/KalosOpeningStory"
module BlueKalosVictoryRoad
  def self.flags; BlueKalosOpening.flags; end
  def self.badges_ready?; $prior && !!flags; end
  def self.upper_open?; $prior && !!flags; end
end
%w[KalosLeagueEntry KalosLeagueWings KalosLeagueDiantha KalosLeagueHall].each do |name|
  require_relative "../scripts/regions/#{name}"
end
module Settings
  MAX_PARTY_SIZE=6
  NO_MEGA_EVOLUTION=25
end
class Battle
  def pbCanMegaEvolve?; end
  def pbMegaEvolve; end
  class AI
    def pbEnemyShouldMegaEvolve?; end
  end
end
module GameData
  class Species
    def self.try_get(id); id if %w[GARDEVOIR PIKACHU RAICHU].include?(id.to_s); end
  end
  class Item
    def self.try_get(id); id==:MEGARING ? Ring.new : id; end
    class Ring
      def has_flag?(name); name=="MegaRing"; end
    end
  end
  class Trainer
    def self.try_get(*args)
      return unless args==[:BLUE_KALOS_CHAMPION_DIANTHA,"Diantha",0]
      Struct.new(:items,:pokemon).new([:MEGARING],Array.new(5,{species: :FIXTURE})+
        [{species: :GARDEVOIR,level:68,item:$stone,form:0}])
    end
    def self.exists?(*args)
      [[:BLUE_KALOS_CHAMPION_DIANTHA,"Diantha",0],[:BLUE_KALOS_EPILOGUE_AZ,"AZ",0]].include?(args)
    end
  end
end
class Pokemon
  attr_accessor :species,:level,:item,:form
  def initialize(species,level,*); @species,@level,@form=species,level,0; end
  def egg?; false; end
  def fainted?; false; end
  def hasMegaForm?; $mega_form; end
end
Event=Struct.new(:id,:name,:map_id,:x,:y)
Map=Struct.new(:map_id,:events)
Actor=Struct.new(:event) do
  def pbFacingEvent(_); event; end
end
module BattleCreationHelperMethods
  def self.skip_battle?; false; end
end
module TrainerBattle
  def self.start_core(*args)
    $battles << args
    hook,$on_battle=$on_battle,nil; hook.call if hook
    $game_temp.battle_rules.clear
    $decision
  end
end
def _INTL(text,*); text; end
def pbMessage(*); nil; end
def pbConfirmMessage(*)
  hook,$on_confirm=$on_confirm,nil; hook.call if hook
  $confirm
end
def setBattleRule(*args); $game_temp.battle_rules[:fixture]=args; end
def check(ok,label); raise label unless ok; end
entry=BlueKalosLeagueEntry
diantha=BlueKalosLeagueDiantha
hall=BlueKalosLeagueHall
generator=File.read(File.join(ROOT,"scripts/regions/kalos_league_hall.py"))
[[hall::HALL_EVENT,"register"],[hall::AZ_EVENT,"az"]].each do |(id,name,x,y),callback|
  check(generator.scan("(#{id}, (#{x}, #{y}), \"#{name}\", \"#{callback}\")").length==1,
        "source Hall/AZ identity binding differs")
end
champion=File.read(File.join(ROOT,"scripts/regions/kalos_league_diantha.py"))
check(champion.include?('(5301, (11, 6), "LEAGUE_DIANTHA", "battle")') &&
      champion.include?("Items = MEGARING"),"authored Diantha source differs")
Dir.mktmpdir("kalos-k14-local-hall-source") do |fixture|
  Dir.chdir(fixture) do
    $PokemonGlobal=PokemonGlobalMetadata.new
    state=$PokemonGlobal.blue_regions={"version"=>1,"current"=>"KALOS","leagues"=>[]}
    local=BlueKalosOpening.flags
    $player=Struct.new(:party).new([Pokemon.new(:PIKACHU,31)])
    $game_player=Actor.new(nil)
    $game_temp=Struct.new(:battle_rules).new({})
    $game_switches={}; $battles=[]
    $prior=false; $decision=1; $confirm=true; $on_battle=nil; $on_confirm=nil
    $stone=:GARDEVOIRITE; $mega_form=true
    build_map=lambda do |number,(id,name,x,y)|
      event=Event.new(id,name,number,x,y)
      Map.new(number,{id=>event})
    end
    arena=build_map.call(5921,[5301,"LEAGUE_DIANTHA",11,6])
    archive_room=build_map.call(5922,hall::HALL_EVENT)
    court=build_map.call(5923,hall::AZ_EVENT)
    face=lambda do |map|
      $game_map=map
      $game_player.event=map.events.values.first
    end
    face.call(arena)
    FileUtils.mkdir_p("Data")
    [entry,BlueKalosLeagueWings,diantha,hall].each { |mod| File.write(mod::READY_FILE,mod::READY_VALUE) }
    check(!diantha.arena_open? && !diantha.battle && !hall.hall_open?,
          "missing prior path was bypassed")
    $prior=true
    check(entry.registrar && !diantha.arena_open? && !diantha.battle && $battles.empty?,
          "Diantha skipped Elite experience")
    record=entry.attempt
    entry::CHAMBER_KEYS.each { |key| record["wins"][key]=true } # Previous proof is modeled, not rerun.
    check(diantha.arena_open? && !hall.hall_open? && !hall.az_open?,"Elite result credited Hall")
    $stone=:WRONG
    check(!diantha.battle && $battles.empty?,"wrong stock Mega Stone enabled match")
    $stone=:GARDEVOIRITE; $mega_form=false
    check(!diantha.battle && $battles.empty?,"unsupported stock form forced")
    $mega_form=true
    $game_switches[Settings::NO_MEGA_EVOLUTION]=true
    check(!diantha.battle && $battles.empty?,"global Mega setting bypassed")
    $game_switches.clear
    $decision=2
    check(!diantha.battle && !hall.hall_open? && entry.attempt["status"]=="failed","Diantha loss stayed eligible")
    check(entry.registrar,"cannot retry")
    record=entry.attempt
    entry::CHAMBER_KEYS.each { |key| record["wins"][key]=true }
    record[diantha::RECEIPT]=true # Old isolated Diantha result without captured team.
    check(!hall.hall_open? && !hall.az_open?, "legacy winner without party admitted")
    $decision=1
    check(diantha.battle && !diantha.battle && hall.hall_open? && !hall.az_open? &&
          record[diantha::PARTY_PROOF]==[{"species"=>"PIKACHU","form"=>0,"level"=>31}],
          "legacy retry missing original party")
    check(!hall.register && !hall.az_open?,"claimed archive from wrong map")
    face.call(archive_room)
    next_attempt={"schema"=>1,"status"=>"active","wins"=>record.fetch("wins").dup}
    local[entry::ATTEMPT]=next_attempt
    check(diantha.arena_open? && !hall.hall_open? && !hall.register && !local.key?(hall::ARCHIVE),
          "Diantha's old victory and party opened the Hall for a different attempt")
    local[entry::ATTEMPT]=record
    $on_confirm=-> { local[entry::ATTEMPT]=record.merge("wins"=>record.fetch("wins").dup) }
    check(!hall.register && !local.key?(hall::ARCHIVE),"Hall registration crossed into a replaced attempt")
    local[entry::ATTEMPT]=record
    local[hall::ARCHIVE]={"damaged"=>true}
    check(!hall.register && local[hall::ARCHIVE]=={"damaged"=>true},"malformed archive overwritten")
    local.delete(hall::ARCHIVE)
    $confirm=false
    check(!hall.register && !hall.az_open?,"canceled register opened AZ")
    $confirm=true
    contact=$game_player.event
    $on_confirm=-> { $game_player.event=contact.dup }
    check(!hall.register && !hall.az_open?,"stale register contact accepted")
    face.call(archive_room)
    $on_confirm=-> { record[diantha::PARTY_PROOF][0]["level"]=32 }
    check(!hall.register && !local.key?(hall::ARCHIVE),"changed party silently archived")
    record[diantha::PARTY_PROOF][0]["level"]=31
    $on_confirm=-> { check(!hall.register,"nested archive registration went through") }
    check(hall.register && !hall.register && hall.az_open? && !hall.memorial_open?,"archive or AZ gate wrong")
    archived=hall.archive
    record[diantha::PARTY_PROOF][0]["species"].replace("RAICHU")
    check(archived["party"]==[{"species"=>"PIKACHU","form"=>0,"level"=>31}],
          "historic archived party shared mutable strings with attempt")
    check(!hall.az && $battles.count([:BLUE_KALOS_EPILOGUE_AZ,"AZ",0])==0,
          "register with same event ID counted as AZ contact")
    face.call(court)
    az=$game_player.event
    $on_confirm=-> { $game_player.event=az.dup }
    check(!hall.az && $battles.count([:BLUE_KALOS_EPILOGUE_AZ,"AZ",0])==0,"stale AZ contact dispatched")
    face.call(court)
    $decision=2
    check(!hall.az && !hall.memorial_open? && hall.archive.equal?(archived) &&
          entry.attempt.equal?(record) && hall.az_open?,"AZ loss erased the archive or run")
    $decision=1
    $on_battle=-> { $game_player.event=nil }
    check(!hall.az && !hall.memorial_open?,"stale post-AZ win unlocked memorial")
    face.call(court)
    check(hall.az && !hall.az && hall.memorial_open? && hall.postgame_local? &&
          hall.archive.equal?(archived) &&
          state["leagues"].empty? &&
          $battles==Array.new(2,[:BLUE_KALOS_CHAMPION_DIANTHA,"Diantha",0])+
                    Array.new(3,[:BLUE_KALOS_EPILOGUE_AZ,"AZ",0]),
          "local memorial not once or global league was changed")
    unlinked=record.merge("wins"=>record.fetch("wins").dup)
    unlinked.delete(hall::ATTACHMENT)
    local[entry::ATTEMPT]=unlinked
    check(hall.hall_open? && hall.archive.equal?(archived) && hall.postgame_local? &&
          !hall.memorial_open? && !hall.show_party,
          "historical AZ victory opened the memorial in an unlinked attempt")
    local[entry::ATTEMPT]=record
    check(hall.memorial_open? && hall.archive.equal?(archived),"current linked victory lost memorial access")
  end
end
puts "KALOS_K14_SOURCE_DIANTHA_HALL_AZ_OK mega=validated_fixture_only hall=exact_same_party az=loss_keeps_archive memorial=local_only global_complete=unchanged"
