require_relative "../scripts/regions/KalosFrostCavern"
F = BlueKalosFrostCavern
def F.flags; $flags; end
def F.open?; $open; end
def _INTL(*p); p.first; end
def pbMessage(m); $messages << m; end
def pbReceiveItem(item); $items << item; true; end
def check(desc)
  raise desc unless yield
end
module BlueKalosLaverreGym
  def self.native_win?(kind, name)
    $calls << [kind, name]
    $during_battle&.call
    $win
  end
end
module GameData
  module Item
    Row = Struct.new(:id, :move, :portion_name)
    def self.try_get(id); Row.new(id, id == :TM79 ? :FROSTBREATH : nil, id.to_s); end
  end
end
Map = Struct.new(:map_id, :events)
Ev = Struct.new(:id, :name, :map_id, :x, :y)
Actor = Struct.new(:facing) do
  def pbFacingEvent(strict)
    raise "wrong facing" unless strict
    facing
  end
end
Bag = Struct.new(:items, :full) do
  def add_all(item, count)
    return false if full
    items.concat([item] * count)
    true
  end
end
$flags, $messages, $calls, $items = {}, [], [], []
$open = true
$win = true
$player = Object.new
$bag = Bag.new([], true)
$game_map = Map.new(5200, {})
events = F::STORY_EVENTS.transform_values { |id, name, x, y| Ev.new(id, name, $game_map.map_id, x, y) }
%i[guard patrol mable abomasnow].each { |key| ev=events[key]; $game_map.events[ev.id]=ev }
$game_player = Actor.new(events[:abomasnow])
check("wrong contact launches a fight") { !F.battle(:guard) && $calls.empty? }
check("cannot rescue Abomasnow before both guards and Mable") { !F.abomasnow && !F.crisis_resolved? }
$game_player.facing = events[:mable]
check("Mable starts before guards") { !F.battle(:mable) && $calls.empty? }
$game_player.facing = events[:guard]
$win = false
check("losing to the first guard records victory") { !F.battle(:guard) && !F.won?($flags, :guard) }
$win = true
$open = false
check("unmounted Frost Cavern starts battle") { !F.battle(:guard) && $calls.length == 1 }
$open = true
check("first guard did not count") { F.battle(:guard) && F.won?($flags, :guard) }
check("first guard can be replayed") { !F.battle(:guard) }
$game_player.facing = events[:patrol]
check("second guard did not count") { F.battle(:patrol) && F.guards_clear?($flags) }
$game_player.facing = events[:mable]
$during_battle = -> { $game_player.facing = events[:patrol] }
check("Mable receipt moved across context") { !F.battle(:mable) && !F.won?($flags, :mable) }
$during_battle = nil
$game_player.facing = events[:mable]
check("Mable must count after both guards but not complete the rescue") {
  F.battle(:mable) && F.won?($flags, :mable) && !F.crisis_resolved?
}
$game_player.facing = events[:abomasnow].dup
check("duplicate-facing object accepted") { !F.abomasnow && !F.crisis_resolved? }
$game_player.facing = events[:abomasnow]
check("bag capacity should not postpone the rescue") {
  !F.abomasnow && F.crisis_resolved? && !$flags["kalos_frost_abomasite_received"] && $bag.items.empty?
}
$bag.full = false
check("reward must be recoverable and given once only") {
  F.abomasnow && !F.abomasnow && $bag.items == [:ABOMASITE] && $flags["kalos_frost_abomasite_received"]
}
check("TM claimed without actual floor contact") { !F.frost_breath && $items.empty? }
tm = events[:frost_breath]
$game_map.events[tm.id] = tm
$game_player.facing = tm
check("authored TM contact does not give one correct TM") {
  F.frost_breath && !F.frost_breath && $items == [:TM79]
}
puts "KALOS_FROST_STORY_SOURCE_CONTRACT_OK"
