require "json"
require "minitest/mock"

mode, script, event_json, *support = ARGV
([script] + support).each { |name| require File.expand_path(name) }
factory = BlueKalosBallFactory
office, id, name, x, y = JSON.parse(event_json)
Map = Struct.new(:map_id,:events)
Event = Struct.new(:id,:name,:map_id,:x,:y)
Actor = Struct.new(:facing) do
  def pbFacingEvent(ignore_interpreter)
    raise "wrong event inquiry" unless ignore_interpreter == true
    facing
  end
end

# Only the contact predicate receives an isolated open-gate interface. No
# marker, receipts, battles, restored flag, doorway action or map is mounted.
local = {}
$player = Object.new
positive = Event.new(id, name, office, x, y)
$game_player = Actor.new(positive)
$game_map = Map.new(office, {id => positive})
def check(ok, name)
  abort(name) unless ok
end

check(!factory.ready? && !BlueKalosLaverreGym.ready? && !BlueKalosAutumnRoutes.ready? && !BlueKalosLostHotel.ready?,
      "original ready markers must stay closed")

factory.stub(:flags, local) do
  factory.stub(:factory_open?, true) do
    player, authentic_map, authentic_actor = $player, $game_map, $game_player
    check(factory.president_contact?(local, authentic_map, authentic_actor, player), "exact Action rejected")
    similar = Event.new(id, name, 5051, x, y)
    fake_map = Map.new(5051, {id => similar})
    $game_map, $game_player = fake_map, Actor.new(similar)
    contact = factory.president_contact?(local, fake_map, $game_player, player)
    check(contact == (mode == "original"), "expected before/after counterexample not seen")
    $game_map, $game_player = authentic_map, authentic_actor
    check(!factory.president_contact?({}, authentic_map, authentic_actor, player), "other state accepted")
    check(!factory.president_contact?(local, authentic_map, authentic_actor, Object.new), "other profile accepted")
    check(!factory.president_contact?(local, fake_map, authentic_actor, player), "non-live map accepted")
    $game_player.facing = positive.dup
    check(!factory.president_contact?(local, authentic_map, authentic_actor, player), "non-live facing event accepted")
    $game_player.facing = positive
    check(!factory.office_open? && !factory.combat_complete? && !factory.factory_safe?, "faked outcome")
  end
  check(!factory.president_contact?(local, $game_map, $game_player, $player), "closed gate accepted")
  check(!factory.president && local.empty?, "real closed writer mutated state")
end

check(!BlueKalosAutumnRoutes.open? && !BlueKalosLostHotel.hotel_open? && !BlueKalosLostHotel.south_open?,
      "downstream gates falsely opened")
check(!defined?(BlueKalosRoute12Surf), "denied module loaded")
puts "KALOS_FACTORY_CONTACT_RUBY_OK mode=#{mode} assertions=12 contact_only=true"
