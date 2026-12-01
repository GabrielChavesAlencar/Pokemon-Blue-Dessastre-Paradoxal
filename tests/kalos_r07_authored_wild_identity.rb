# Unit contract for two candidate source files, not hosted engine evidence.
require "tmpdir"
require_relative "../qa/kalos_r07_native/identity_candidate/Journey"
require_relative "../qa/kalos_r07_native/identity_candidate/KalosRouteSeven"

class Pokemon
  attr_accessor :species,:level,:item,:ability_index,:shiny,:super_shiny
  attr_reader :moves,:recalculated,:healed
  def initialize(species,level); @species,@level=species,level; @moves=[]; end
  def forget_all_moves; @moves.clear; end
  def learn_move(move); @moves<<move; end
  def reset_moves; @moves=[:NATIVE_LEARNSET]; end
  def calc_stats; @recalculated=true; end
  def heal; @healed=true; end
end
module GameData
  class Stub
    def self.try_get(_); true; end
  end
  Item=Species=Move=Stub
end
module BlueCampaign
  def self.active?; true; end
  def self.wild_level; 45; end
end
module BlueStory
  def self.enabled?; true; end
  def self.cap; 350; end
  def self.adjust(mon,_)
    copy=Marshal.load(Marshal.dump(mon))
    copy.species=:STOCK_SUBSTITUTE
    copy
  end
end
module BlueKalosCamphrier
  class << self; attr_accessor :flags,:unlocked; end
  def self.r05_open?; unlocked; end
end
module BlueKalosOpening
  def self.has_partner?; true; end
end
module BattleCreationHelperMethods
  def self.skip_battle?; false; end
end
class MockBattle
  prepend BlueJourney::WildTeams
  attr_reader :foe
  def initialize(_,_,opponents,_,_); @foe=opponents.first; end
end
def ordinary(foe); MockBattle.new(nil,nil,[foe],nil,nil).foe; end
def check(ok); raise "Scoped R07 identity assertion failed" unless ok; end
def setBattleRule(*)
  $game_temp.battle_rules.merge!("canRun"=>true,"outcomeVar"=>-1)
end
module WildBattle
  class << self; attr_accessor :check_callback; end
  def self.start_core(foe); check_callback.call(foe); end
end
def BlueKalosRouteSeven.pbConfirmMessage(_); true; end
def BlueKalosRouteSeven.pbMessage(_); nil; end
def BlueKalosRouteSeven._INTL(text); text; end
Event=Struct.new(:id,:name,:map_id,:x,:y)
Map=Struct.new(:map_id,:events)
Actor=Struct.new(:facing) do
  def pbFacingEvent(_); facing; end
end
Temp=Struct.new(:battle_rules) do
  def clear_battle_rules; battle_rules.clear; end
end
Dir.mktmpdir do |folder|
  Dir.chdir(folder) do
    Dir.mkdir("Data")
    File.write(BlueKalosRouteSeven::READY_FILE,BlueKalosRouteSeven::READY_VALUE)
    e=Event.new(501,"KALOS_R07_FLUTE_KEEPER",11,6,9)
    $game_map=Map.new(11,{501=>e})
    $game_player=Actor.new(e)
    $game_temp=Temp.new({})
    $player=Object.new
    BlueKalosCamphrier.unlocked=true
    BlueKalosCamphrier.flags={"palace_flute_loan"=>true}
    original=nil
    WildBattle.check_callback=lambda do |real|
      original=real
      check(BlueKalosRouteSeven.owns_authored_foe?(real))
      check(!BlueKalosRouteSeven.owns_authored_foe?(Marshal.load(Marshal.dump(real))))
      check(ordinary(Pokemon.new(:SNORLAX,15)).species==:STOCK_SUBSTITUTE)
      check(ordinary(Pokemon.new(:PIDGEY,15)).species==:STOCK_SUBSTITUTE)
      result=ordinary(real)
      check(!result.equal?(real) && result.species==:SNORLAX && result.level==45 &&
           result.item==:SITRUSBERRY && result.moves==[:NATIVE_LEARNSET] && result.recalculated && result.healed)
      check(real.level==15 && real.moves==BlueKalosRouteSeven::MOVES)
      $game_player.facing=nil
      check(!BlueKalosRouteSeven.owns_authored_foe?(real) && ordinary(real).species==:STOCK_SUBSTITUTE)
      $game_player.facing=e
      e.map_id=12
      check(!BlueKalosRouteSeven.owns_authored_foe?(real))
      e.map_id=11
      BlueKalosCamphrier.unlocked=false
      check(!BlueKalosRouteSeven.owns_authored_foe?(real))
      BlueKalosCamphrier.unlocked=true
      $game_temp.clear_battle_rules
      3
    end
    check(BlueKalosRouteSeven.play_flute==false && !BlueKalosRouteSeven.owns_authored_foe?(original))
    check(ordinary(original).species==:STOCK_SUBSTITUTE)
    WildBattle.check_callback=lambda do |real|
      original=real
      check(BlueKalosRouteSeven.owns_authored_foe?(real))
      raise "simulated engine failure"
    end
    begin
      BlueKalosRouteSeven.play_flute
      raise "expected engine failure"
    rescue RuntimeError=>error
      check(error.message=="simulated engine failure")
    end
    check($game_temp.battle_rules.empty? && !BlueKalosRouteSeven.owns_authored_foe?(original))
    check(ordinary(original).species==:STOCK_SUBSTITUTE)
  end
end
puts "KALOS_R07_AUTHORED_WILD_IDENTITY_UNIT_ONLY: keep species; keep scaling; expire exact claim"
