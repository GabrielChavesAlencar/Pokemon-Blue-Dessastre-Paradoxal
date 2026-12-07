# Exercises the actual dormant R17 source with a stand-in native bag.
require "json"
require_relative "../scripts/regions/KalosRoute17Trail"

module BlueKalosFrostCavern
  def self.flags
    $qa_flags
  end

  def self.crisis_resolved?
    $qa_rescue
  end
end

module GameData
  module Item
    def self.try_get(_id)
      $qa_item
    end
  end
end

def _INTL(text)
  text
end

def pbMessage(_text)
end

def pbReceiveItem(id)
  raise "wrong native item" unless id == :RARECANDY
  $qa_calls += 1
  $bag.count += $qa_increment
  $qa_hook&.call
  $qa_return
end

def BlueKalosRoute17Trail.ready?
  $qa_ready
end

Event = Struct.new(:id, :name, :map_id, :x, :y)
Trail = Struct.new(:map_id, :events)
Actor = Struct.new(:facing) do
  def pbFacingEvent(_ignore_through)
    facing
  end
end
Bag = Struct.new(:count) do
  def quantity(id)
    raise "wrong quantity item" unless id == :RARECANDY
    count
  end
end
Item = Struct.new(:id)

def reset
  $qa_flags = {}
  $qa_rescue = true
  $qa_ready = true
  $qa_calls = 0
  $qa_return = true
  $qa_increment = 1
  $qa_item = Item.new(:RARECANDY)
  $qa_hook = nil
  $qa_event = Event.new(3902, "R17_RIDGELINE_FIND", 5127, 8, 4)
  $game_map = Trail.new(5127, {3902 => $qa_event})
  $game_player = Actor.new($qa_event)
  $player = Object.new
  $bag = Bag.new(2)
end

def check(ok, reason)
  raise reason unless ok
end

def claim
  BlueKalosRoute17Trail.rare_candy
end

def receipt
  $qa_flags["r17_ridge_rare_candy"]
end

def pending?
  receipt == BlueKalosRoute17Trail::RIDGE_PENDING
end

actual = JSON.parse(File.binread(ARGV.fetch(0))).fetch("maps").select do |row|
  row["symbol"] == "R17_TRILHA_BAIXA"
end
check(actual.size == 1 && actual[0]["id"] == BlueKalosRoute17Trail::RIDGE_MAP_ID,
      "wrong pinned map ownership")
event_source = File.read(File.expand_path("../scripts/regions/kalos_route17_trail.py", __dir__))
check(event_source.include?('(3902, (8, 4), "R17_RIDGELINE_FIND", "rare_candy")') &&
      event_source.include?('frente_neve_profunda=(30, 17)'), "existing event or snow cap changed")
cases = {
  "legitimate grant keeps the one-time receipt" => lambda do
    check(claim && receipt == true && $bag.count == 3, "no grant")
    check(!claim && $qa_calls == 1, "duplicate")
  end,
  "existing save receipt remains authoritative" => lambda do
    $qa_flags["r17_ridge_rare_candy"] = true
    check(!claim && $qa_calls == 0 && $bag.count == 2, "legacy duplicate")
  end,
  "wrong map or lookalike without contact cannot claim" => lambda do
    $game_map.map_id = $qa_event.map_id = 5126
    check(!claim && $qa_calls == 0, "wrong map")
    $game_map.map_id = $qa_event.map_id = 5127
    $game_player.facing = $qa_event.dup
    check(!claim && $qa_calls == 0 && receipt.nil?, "lookalike")
  end,
  "rescue guard and native item data are still necessary" => lambda do
    $qa_rescue = false
    check(!claim && $qa_calls == 0, "rescue bypass")
    $qa_rescue = true
    $qa_ready = false
    check(!claim && $qa_calls == 0, "marker bypass")
    $qa_ready = true
    $qa_item = nil
    check(!claim && $qa_calls == 0, "native data bypass")
  end,
  "true full-bag refusal remains retryable" => lambda do
    $qa_return = false
    $qa_increment = 0
    check(!claim && receipt.nil? && $bag.count == 2, "ordinary refusal stuck")
    $qa_return = true
    $qa_increment = 1
    check(claim && receipt == true && $qa_calls == 2, "retry after freeing space failed")
  end,
  "replacement event during native dialog cannot complete or duplicate" => lambda do
    $qa_hook = -> { $game_player.facing = $game_map.events[3902] = $qa_event.dup }
    check(!claim && pending? && $bag.count == 3, "ambiguous delivery incorrectly proved")
    check(!claim && $qa_calls == 1, "second delivery after event change")
  end,
  "replacement player or bag cannot receive progress credit" => lambda do
    $qa_hook = -> { $player = Object.new; $bag = Bag.new(0) }
    check(!claim && pending? && $bag.count == 0, "wrong holder credited")
    check(!claim && $qa_calls == 1, "extra copy after holder change")
  end,
  "bad native quantity delta stays held; reentrant offer does not grant" => lambda do
    $qa_increment = 2
    $qa_hook = -> { check(!claim, "nested claim") }
    check(!claim && pending? && $qa_calls == 1, "incorrect native delta")
  end
}
cases.each { |label, exercise| reset; exercise.call; puts label }
puts "KALOS_R17_RIDGELINE_PICKUP_CONTEXT_QA_OK cases=#{cases.length} deep_snow_closed=true map_activated=false gameplay_tested=false"
