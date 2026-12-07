# Isolated source contract, not Game.exe or a production item registration.
require "json"
require "ostruct"
require_relative "../scripts/regions/KalosKiloudeTrain"

module BlueKalosOpening
  def self.regional_state
    $qa_state
  end
end

module BlueKalosLeagueHall
  def self.ready?
    true
  end

  def self.archive(local)
    $qa_archive if $qa_state["kalos_opening"].equal?(local)
  end
end

module GameData
  module Item
    def self.try_get(_id)
      $qa_item
    end
  end
end

def BlueKalosKiloudeTrain.ready?
  true if $qa_ready == true
end

class TestBag
  attr_reader :count

  def initialize
    @count = 0
  end

  def has?(id)
    id == :TMVPASS && @count > 0
  end

  def add(id)
    raise "wrong native item" unless id == :TMVPASS
    @count += 1
  end
end

Event = Struct.new(:id, :name, :map_id, :x, :y)
Station = Struct.new(:map_id, :events)
Actor = Struct.new(:facing) do
  def pbFacingEvent(_ignore_through)
    facing
  end
end

def _INTL(message, *args)
  message
end

def pbMessage(_text)
end

def pbConfirmMessage(_text)
  $qa_confirms += 1
  $qa_before_grant&.call
  $qa_confirm
end

def pbReceiveItem(id)
  $qa_receive_count += 1
  return false if $qa_receive_fails
  $bag.add(id)
  $qa_after_grant&.call
  true
end

def start_issuer
  $qa_state = {"kalos_opening" => {}}
  $qa_archive = {}
  $qa_item = OpenStruct.new(id: :TMVPASS, is_key_item?: true)
  $qa_ready = true
  $qa_receive_count = 0
  $qa_confirms = 0
  $qa_receive_fails = false
  $qa_confirm = true
  $qa_before_grant = nil
  $qa_after_grant = nil
  $player = Object.new
  $qa_event = Event.new(6301, "KALOS_TMV_SYCAMORE", 5048, 9, 9)
  $game_map = Station.new(5048, {6301 => $qa_event})
  $game_player = Actor.new($qa_event)
  $bag = TestBag.new
end

def check(ok, label)
  raise label unless ok
end

def receipt
  $qa_state["kalos_opening"][BlueKalosKiloudeTrain::RECEIPT]
end

json_path = ARGV.fetch(0)
candidate = JSON.parse(File.binread(json_path)).fetch("maps").select do |row|
  row["symbol"] == "ESTACAO_LUMIOSE_TMV_ISOLADA"
end
check(candidate.size == 1 && candidate[0]["id"] == BlueKalosKiloudeTrain::ISSUER_MAP_ID,
      "issuer map does not agree with the existing Kalos catalog")
event_source = File.read(File.expand_path("../scripts/regions/kalos_kiloude_train.py", __dir__))
check(event_source.include?('STATION: ((6301, (9, 9), "KALOS_TMV_SYCAMORE", "offer_pass"),'),
      "issuer identity must match the authored event source")
check(BlueKalosKiloudeTrain::ISSUER_EVENT == [6301, "KALOS_TMV_SYCAMORE", 9, 9], "issuer binding differs")

tests = {
  "physical issuer grants once; keeps boarding's existing gate" => lambda do
    check(BlueKalosKiloudeTrain.offer_pass, "expected ticket")
    check(receipt == {"schema" => 1, "item" => "TMVPASS", "issuer" => "sycamore_isolated_station"},
          "issuance must use the existing receipt format")
    check(!BlueKalosKiloudeTrain.offer_pass && $bag.count == 1 && $qa_receive_count == 1, "duplicate")
    check(BlueKalosKiloudeTrain.board_confirm?, "boarding must retain existing ticket condition")
  end,
  "wrong map, event or facing cannot reach confirmation" => lambda do
    $game_map.map_id = 5047
    check(!BlueKalosKiloudeTrain.offer_pass, "other station accepted")
    $game_map.map_id = 5048
    $game_player.facing = $qa_event.dup
    check(!BlueKalosKiloudeTrain.offer_pass, "lookalike accepted")
    $game_player.facing = $qa_event
    $qa_event.y = 10
    check(!BlueKalosKiloudeTrain.offer_pass && $qa_confirms == 0 && $qa_receive_count == 0, "wrong coordinate accepted")
  end,
  "looks-identical event replacement during confirmation cannot grant" => lambda do
    $qa_before_grant = -> { $game_player.facing = $game_map.events[6301] = $qa_event.dup }
    check(!BlueKalosKiloudeTrain.offer_pass && $qa_receive_count == 0 && receipt.nil?, "stale event")
  end,
  "bag or protagonist replacement during confirmation cannot grant" => lambda do
    $qa_before_grant = -> { $bag = TestBag.new }
    check(!BlueKalosKiloudeTrain.offer_pass && $qa_receive_count == 0, "wrong bag")
    $qa_before_grant = -> { $player = Object.new }
    check(!BlueKalosKiloudeTrain.offer_pass && $qa_receive_count == 0 && receipt.nil?, "wrong protagonist")
  end,
  "Hall and compiled key item remain required" => lambda do
    archive = $qa_archive
    item = $qa_item
    $qa_archive = nil
    check(!BlueKalosKiloudeTrain.offer_pass, "Hall absence bypassed")
    $qa_archive = archive
    $qa_item = nil
    check(!BlueKalosKiloudeTrain.offer_pass, "unmounted key item bypassed")
    $qa_item = item
    $qa_before_grant = -> { $qa_archive = {} }
    check(!BlueKalosKiloudeTrain.offer_pass && $qa_receive_count == 0 && receipt.nil?, "stale archive")
  end,
  "native delivery failure and cancellation leave no receipt" => lambda do
    $qa_confirm = false
    check(!BlueKalosKiloudeTrain.offer_pass && $qa_receive_count == 0 && receipt.nil?, "cancel")
    $qa_confirm = true
    $qa_receive_fails = true
    check(!BlueKalosKiloudeTrain.offer_pass && $bag.count == 0 && receipt.nil?, "failed grant")
  end,
  "re-entrant offer is refused while native confirmation is running" => lambda do
    $qa_before_grant = -> { check(!BlueKalosKiloudeTrain.offer_pass, "nested offer") }
    check(BlueKalosKiloudeTrain.offer_pass && $qa_confirms == 1 && $qa_receive_count == 1, "outer grant")
  end,
  "context changed during delivery: no receipt or second copy" => lambda do
    original = $game_map
    $qa_after_grant = -> { $game_map = Station.new(5047, {}) }
    check(!BlueKalosKiloudeTrain.offer_pass && receipt.nil? && $bag.count == 1, "ambiguous grant")
    $game_map = original
    check(!BlueKalosKiloudeTrain.offer_pass && !BlueKalosKiloudeTrain.board_confirm? &&
          $qa_receive_count == 1 && receipt.nil?, "mismatch must stay closed")
  end
}
tests.each { |name, fn| start_issuer; fn.call; puts name }
puts "KALOS_TMV_SYCAMORE_ISSUER_CONTACT_QA_OK cases=#{tests.size} native_item_registered=false map_activated=false gameplay_tested=false"
