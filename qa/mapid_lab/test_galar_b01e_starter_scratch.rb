require "minitest/autorun"
require_relative "galar_b01e_starter_scratch"

# These are deliberately stand-ins for the engine. No persisted registry/flag.
MapStub = Struct.new(:map_id)
PlayerStub = Struct.new(:x,:y)
TrainerStub = Struct.new(:party) do
  def party_full?
    party.length >= 6
  end
end
module GameData
  class Species
    def self.get(species)
      Struct.new(:name).new(species.to_s)
    end
  end
  class Move
    def self.get(id)
      raise "wrong move" unless [:SCRATCH,:TACKLE,:POUND,:GROWL].include?(id)
    end
  end
end
class Pokemon
  M = Struct.new(:id)
  attr_reader :species,:level,:moves
  def initialize(species,level,owner,with_moves)
    raise "must bypass incompatible donor default moves" unless with_moves == false
    @species,@level,@moves = species,level,[]
  end
  def forget_all_moves
    @moves.clear
  end
  def learn_move(id)
    @moves << M.new(id)
  end
end
module BlueMapIDGalarLeonMeetingActor
  def self.contact
    $contacts += 1
    "galar:wedgehurst:first_leon_meeting"
  end
end
def _INTL(s,*)
  s
end
def pbMessage(_,_,_)
  raise "unexpected menu" unless $menu.is_a?(Integer)
  $menu
end
def pbConfirmMessage(_)
  $confirm
end
def pbAddToPartySilent(pkmn)
  raise "must never move full-party gift to storage" if $player.party_full?
  return false if $reject_add
  $adds += 1
  $player.party << pkmn
  true
end

class StarterScratchTest < Minitest::Test
  Route = BlueMapIDGalarStarterScratch
  def setup
    @preserved = Object.new
    $player = TrainerStub.new([@preserved])
    $map_factory = Object.new
    $contacts = $adds = 0
    $menu,$confirm,$reject_add = 0,true,false
    @s = Route::Session.new($player,$map_factory)
    loc(Route::COURT)
  end
  def loc(coords)
    id,x,y = coords
    $game_map,$game_player = MapStub.new(id),PlayerStub.new(x,y)
  end
  def pass_route
    Route::CROSSINGS.each_with_index do |(from,to),i|
      loc(to)
      assert @s.observe_native_crossing(from,to)
      if i == 1
        loc(Route::MEETING_APPROACH)
        assert @s.meet_native_actor
      end
    end
    loc(Route::COURT)
  end
  def test_cannot_import_marker_or_just_visit
    assert_equal :unwitnessed,@s.offer
    assert_nil @s.receipt
    assert_equal 0,$contacts
    Route::CROSSINGS.first(2).each { |from,to| loc(to); assert @s.observe_native_crossing(from,to) }
    from,to = Route::CROSSINGS.fetch(2)
    loc(to)
    refute @s.observe_native_crossing(from,to)
    loc(Route::COURT)
    assert_equal :unwitnessed,@s.offer
  end
  def test_three_species_exact_and_cannot_repeat
    {GROOKEY:[:SCRATCH,:GROWL],SCORBUNNY:[:TACKLE,:GROWL],SOBBLE:[:POUND,:GROWL]}.each_with_index do |(choice,moves),i|
      setup
      pass_route
      $menu = i
      assert_equal :granted,@s.offer
      assert_same @preserved,$player.party[0]
      actual = $player.party.last
      assert_equal [choice,5,moves], [actual.species,actual.level,actual.moves.map(&:id)]
      assert_equal 1,@s.receipt[:index]
      assert_equal 1,$contacts
      $menu = (i+1)%3
      assert_equal :already_granted,@s.offer
      assert_equal [2,1],[$player.party.length,$adds]
      $player.party.pop
      assert_equal :already_granted,@s.offer
    end
  end
  def test_full_cancel_confirm_failure_and_retry
    pass_route
    $player.party = 6.times.map { Object.new }
    full = $player.party.dup
    assert_equal :party_full,@s.offer
    assert_equal full,$player.party
    assert_nil @s.receipt
    $player.party.pop
    $menu = -1
    assert_equal :declined,@s.offer
    $menu,$confirm = 0,false
    assert_equal :declined,@s.offer
    $confirm,$reject_add = true,true
    assert_equal :not_added,@s.offer
    assert_nil @s.receipt
    assert_equal [5,0],[$player.party.size,$adds]
    $reject_add = false
    assert_equal :granted,@s.offer
    assert_equal [6,1],[$player.party.size,$adds]
  end
  def test_wrong_court_or_factory_cannot_grant
    pass_route
    loc([7000,26,19])
    assert_equal :unwitnessed,@s.offer
    loc(Route::COURT)
    $map_factory = Object.new
    assert_equal :unwitnessed,@s.offer
    assert_equal 0,$adds
  end
end
