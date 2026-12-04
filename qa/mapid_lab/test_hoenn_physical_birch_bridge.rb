# Unit tests load/audit exact legacy methods; WildBattle and RPG Maker actors are deliberate harness doubles.
require "minitest/autorun"
require_relative "hoenn_physical_birch_bridge"
require "tmpdir"

module BlueMapIDLabRegionalStart
  class << self
    attr_accessor :saved, :decline_record
    def prologue_in_progress?(r)
      r == "HOENN" && %i[pending starter_received].include?(saved[:phase])
    end
    def prologue_pending?(r)
      r == "HOENN" && saved[:phase] == :pending
    end
    def record_prologue_starter!(r,mon)
      return false unless prologue_pending?(r) && !decline_record
      saved.replace({phase: :starter_received, original: mon.species})
      $history << [:record, mon]
      true
    end
    def finish_prologue!(r)
      return false unless r == "HOENN" && saved[:phase] == :starter_received
      saved[:phase] = :complete
      $history << [:finish]
      true
    end
  end
end

class PokemonMapFactory
  def isPassableFromEdge?(_x,_y) = true
end

module BlueHoennPilot
  STARTERS=[:TREECKO,:TORCHIC,:MUDKIP].freeze
  class << self
    def metadata = [nil,{7=>2000,8=>2004,12=>2006,101=>2001}]
    def state = $flags
  end
end

legacy=File.read(File.expand_path("../../scripts/regions/HoennPilot.rb",__dir__))
%w[on_birch_route? route_birch starter choose_birch_ball grant_birch_starter hide_starter_balls rescue_birch_battle].each do |name|
  body = legacy.match(/^  def self\.#{Regexp.escape(name)}(?:[ \t]*\(|[ \t]*\r?$).*?^  end\r?$/m)&.[](0)
  raise "missing exact HoennPilot method #{name}" unless body
  BlueHoennPilot.module_eval(body, "HoennPilot.rb/#{name}", 1)
end
BlueHoennPilot.singleton_class.send(:private, :grant_birch_starter)
raise "provider contract diverged" unless BlueMapIDHoennBirchPhysical.provider_ready?
BlueHoennPilot.singleton_class.prepend(BlueMapIDHoennBirchPhysical::ExactGrantRecord)
PokemonMapFactory.prepend(BlueMapIDHoennBirchPhysical::NorthGate)

Pokemon=Struct.new(:species,:level)
Party=Struct.new(:party) do
  def party_full? = party.length >= 6
  def able_pokemon_count = party.length
  def heal_party = $history << [:heal]
end
module GameData
  module Species
    def self.get(s) = Struct.new(:name).new(s.to_s)
  end
end
module WildBattle
  def self.start(species, level)
    $history << [:battle,species,level]
    $battle_outcome
  end
end

Command=Struct.new(:code,:parameters)
Event=Struct.new(:id,:name,:x,:y,:trigger,:character_name,:list,:erased) do
  def erase = self.erased=true
end
Map=Struct.new(:map_id,:width,:height,:events)
Player=Struct.new(:x,:y,:direction,:through)
Temp=Struct.new(:player_transferring,:in_battle)
Interpreter=Struct.new(:current,:running) do
  def get_self = current
  def running? = running
end

def pbMapInterpreter = $interp
def pbConfirmMessage(_text) = $confirmed
def pbMessage(_text) = nil
def _INTL(text,*_args) = text
def pbAddToPartySilent(mon)
  $player.party << mon
  true
end
def setBattleRule(*rules) = $history << [:rules,*rules]

class BirchPhysicalBridgeTest < Minitest::Test
  B=BlueMapIDHoennBirchPhysical
  P=BlueMapIDLabRegionalStart

  def setup
    # This harness is not an installation receipt and does not call the binding loader.
    B.instance_variable_set(:@bound,true)
    $game_temp=Temp.new(false,false)
    $player=Party.new([])
    $game_player=Player.new(10,18,8,false)
    events={}
    B::TOUCHES.each do |id,(x,y)|
      events[id]=Event.new(id,"HN_BirchRescue_#{x}",x,y,1,"",
        [Command.new(355,["BlueMapIDHoennBirchPhysical.rescue"]),Command.new(0,[])])
    end
    B::BALLS.each do |mon,(id,x,y)|
      events[id]=Event.new(id,"HN_BirchBag_#{mon}",x,y,0,B::SPRITE,
        [Command.new(355,["BlueMapIDHoennBirchPhysical.choose(:#{mon})"]),Command.new(0,[])])
    end
    $game_map=Map.new(2001,20,20,events)
    $interp=Interpreter.new(events[1],true)
    $flags={}
    $history=[]
    $confirmed=true
    $battle_outcome=true
    P.saved={phase: :pending}
    P.decline_record=false
  end

  def touch(which=1)
    $interp.current=$game_map.events.fetch(which)
    $game_player.x,$game_player.y=$interp.current.x,$interp.current.y
    B.rescue
  end

  def ball(species)
    id,x,y=B::BALLS.fetch(species)
    $interp.current=$game_map.events.fetch(id)
    $game_player.x,$game_player.y,$game_player.direction=x,y+1,8
    B.choose(species)
  end

  def test_all_three_exact_events_record_actual_append_before_rescue
    B::BALLS.each_key do |pick|
      setup
      existing=Pokemon.new(:PIDGEY,2)
      $player.party << existing
      refute PokemonMapFactory.new.isPassableFromEdge?(10,-1)
      assert PokemonMapFactory.new.isPassableFromEdge?(10,20)
      assert touch(2)
      assert ball(pick)
      assert_equal 2,$player.party.size
      assert_same existing,$player.party.first
      species_record,battle,finish=$history[0],$history[2],$history[-1]
      assert_equal :record,species_record[0]
      assert_same $player.party.last,species_record[1]
      assert_equal [:battle,:ZIGZAGOON,2],battle
      assert_equal [:finish],finish
      assert_equal({phase: :complete,original:pick},P.saved)
      assert PokemonMapFactory.new.isPassableFromEdge?(10,-1)
      refute ball(pick)
    end
  end

  def test_physical_retry_after_loss_uses_history_even_with_different_party
    assert touch
    $battle_outcome=false
    refute ball(:MUDKIP)
    assert_equal({phase: :starter_received,original: :MUDKIP},P.saved)
    refute PokemonMapFactory.new.isPassableFromEdge?(10,-1)
    # Rebuild serialized marker/legacy state and map events; substitute a different able party.
    saved=Marshal.load(Marshal.dump([P.saved,$flags]))
    earlier=$history.dup
    setup
    P.saved,$flags=saved
    $history.concat(earlier)
    replacement=Pokemon.new(:ZIGZAGOON,7)
    $player.party << replacement
    refute ball(:TREECKO)
    refute BlueHoennPilot.route_birch
    refute BlueHoennPilot.rescue_birch_battle
    assert touch(2)
    assert_same replacement,$player.party.first
    assert_equal 1,$player.party.length
    assert_equal :MUDKIP,P.saved[:original]
    assert_equal 1,$history.count { |v| v[0]==:record }
    assert_equal 2,$history.count { |v| v[0]==:battle }
  end

  def test_legacy_or_visitor_is_not_affected
    P.saved={}
    assert PokemonMapFactory.new.isPassableFromEdge?(10,-1)
    refute touch
    refute ball(:TREECKO)
    assert_empty $player.party
    assert_empty $flags
  end

  def test_missing_receipt_never_binds_or_changes_state
    B.instance_variable_set(:@bound,nil)
    Dir.mktmpdir do |root|
      Dir.chdir(root) do
        refute B.bind!({"marker"=>B::LOCK,"map_id"=>B::MAP,
          "proof_branch"=>"hoenn_physical_opening","home_and_cold_resume_proved"=>true,"route_sha256"=>"1"*64})
      end
    end
    refute touch
    assert_empty $flags
    assert PokemonMapFactory.new.isPassableFromEdge?(10,-1)
  end

  def test_no_menu_no_impersonation_and_cancel
    refute BlueHoennPilot.route_birch
    assert touch
    refute BlueHoennPilot.choose_birch_ball(:MUDKIP)
    $interp.current=$game_map.events[5].dup
    $game_player.x,$game_player.y,$game_player.direction=10,17,8
    refute B.choose(:MUDKIP)
    $interp.current=$game_map.events[5]
    $game_player.direction=4
    refute B.choose(:MUDKIP)
    $confirmed=false
    refute ball(:MUDKIP)
    assert_empty $player.party
    assert_empty $history
    assert P.prologue_pending?("HOENN")
  end

  def test_rejected_handoff_never_battles_or_regrants
    assert touch
    P.decline_record=true
    refute ball(:TORCHIC)
    refute ball(:MUDKIP)
    refute touch
    assert_equal [:TORCHIC],$player.party.map(&:species)
    assert_empty $history
    assert P.prologue_pending?("HOENN")
    refute PokemonMapFactory.new.isPassableFromEdge?(10,-1)
  end
end
