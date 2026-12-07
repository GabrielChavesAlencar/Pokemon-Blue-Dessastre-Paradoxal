# frozen_string_literal: true
require "json"
require "minitest/autorun"
require_relative "../scripts/regions/KalosKiloudeTrain"
require_relative "../scripts/regions/KalosMaisonSingles"
PROOF = JSON.parse(File.read(ARGV.fetch(0), encoding: "utf-8"))
module BlueKalosOpening
  def self.regional_state; {"kalos_opening" => $progress}; end
end
module BlueKalosLeagueHall
  def self.archive(_); $hall; end
end
module GameData
  module Item
    Record = Struct.new(:id) do
      def is_key_item?; true; end
    end
    def self.try_get(id); Record.new(id) if id == :TMVPASS && $native_ticket; end
  end
end
def BlueKalosKiloudeTrain.ready?; true; end
def _INTL(text); text; end
def pbMessage(*); end
class KiloudeArrivalTest < Minitest::Test
  H = BlueKalosMaisonSingles
  Event = Struct.new(:map_id, :id, :name, :x, :y)
  Board = Struct.new(:map_id, :events)
  Actor = Struct.new(:desk) do
    def pbFacingEvent(ignore); raise unless ignore; desk; end
  end
  Bag = Struct.new(:items) do
    def has?(id); items.include?(id); end
  end
  def setup
    @event = Event.new(*PROOF)
    $game_map = Board.new(@event.map_id, {@event.id => @event})
    $game_player = Actor.new(@event)
    $hall = {}
    $native_ticket = true
    $bag = Bag.new([:TMVPASS])
    $progress = {BlueKalosKiloudeTrain::RECEIPT => {"schema" => 1, "item" => "TMVPASS",
                 "issuer" => BlueKalosKiloudeTrain::ISSUER}}
  end
  def test_exact_terminal_writes_versioned_admission_once
    refute H.admitted?
    assert H.confirm_arrival
    original = $progress[H::ARRIVAL]
    assert_equal({"schema" => 2, "station" => "kiloude_tmv_terminal", "map" => 5047, "event" => 6401}, original)
    assert H.admitted?
    assert H.confirm_arrival
    assert_same original, $progress[H::ARRIVAL]
  end
  def test_matching_event_outside_kiloude_cannot_admit
    $game_map.map_id = @event.map_id = 5048
    refute H.confirm_arrival
    refute H.admitted?
    refute $progress.key?(H::ARRIVAL)
  end
  def test_wrong_facings_and_replaced_event_cannot_admit
    $game_player.desk = @event.dup
    refute H.confirm_arrival
    $game_map.events.clear
    $game_player.desk = @event
    refute H.confirm_arrival
    refute H.admitted?
  end
  def test_ticket_and_hall_remain_independently_required
    hall = $hall
    $hall = nil
    refute H.confirm_arrival
    $hall = hall
    $bag.items.clear
    refute H.confirm_arrival
    $bag.items << :TMVPASS
    $native_ticket = false
    refute H.confirm_arrival
    refute $progress.key?(H::ARRIVAL)
  end
  def test_exact_legacy_receipt_reattests_without_touching_series
    legacy = H::LEGACY_ARRIVAL.dup
    run = {"wins" => 3, "best" => 7}
    $progress[H::ARRIVAL] = legacy
    $progress[H::RUN] = run
    refute H.admitted?
    assert H.confirm_arrival
    assert H.admitted?
    assert_same run, $progress[H::RUN]
    assert_equal({"wins" => 3, "best" => 7}, run)
  end
  def test_malformed_legacy_receipt_is_not_overwritten
    old = H::LEGACY_ARRIVAL.merge("fake" => true)
    $progress[H::ARRIVAL] = old
    refute H.confirm_arrival
    refute H.admitted?
    assert_same old, $progress[H::ARRIVAL]
  end
end
