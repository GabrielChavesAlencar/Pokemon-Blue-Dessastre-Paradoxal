# frozen_string_literal: true
require "json"
require "minitest/autorun"
module BlueRegionData
  REGISTRY = JSON.parse(File.read(File.expand_path("../site/public/data/regions.json", __dir__)))
end
require_relative "../scripts/battle_polish/Regions"
require_relative "../scripts/regions/KalosPrismTower"
CLEMONT_SOURCE = JSON.parse(File.read(ARGV.fetch(0), encoding: "utf-8"))
module BlueKalosOpening
  def self.regional_state; $region; end
  def self.has_partner?; true; end
end
module BlueKalosPowerGenerator
  def self.flags; $progress; end
  def self.power_online?; $power; end
end
def BlueKalosPrismTower.ready?; true; end
module TrainerBattle
  def self.start_core(*args)
    $battles << args
    $game_temp.battle_rules.clear
    $on_battle&.call
    $result
  end
end
module BattleCreationHelperMethods
  def self.skip_battle?; false; end
end
module GameData
  module Item
    def self.try_get(id); Struct.new(:move).new(:THUNDERBOLT) if id == :TM24; end
  end
end
def _INTL(text); text; end
def pbMessage(text); $dialogue&.call(text); end
def pbReceiveItem(id)
  return false unless $room
  $bag << id
  true
end
def setBattleRule(*args); $game_temp.battle_rules.concat(args); end
class ClemontCommitTest < Minitest::Test
  H = BlueKalosPrismTower
  Event = Struct.new(:map_id, :id, :name, :x, :y)
  Board = Struct.new(:map_id, :events)
  Actor = Struct.new(:event) do
    def pbFacingEvent(ignore); raise unless ignore; event; end
  end
  Temp = Struct.new(:battle_rules)
  def setup
    @leader = Event.new(*CLEMONT_SOURCE)
    $game_map = Board.new(@leader.map_id, {@leader.id => @leader})
    $game_player = Actor.new(@leader)
    $player = Object.new
    $bag = []
    $region = BlueRegions.new_state("KALOS")
    $progress = H::CORRECT.each_index.to_h { |i| [H.key(i), true] }
    $power = $room = true
    $game_temp = Temp.new([])
    $battles = []
    $on_battle = $dialogue = nil
    $result = 1
  end
  def badge?
    BlueRegions.local_achievements($region, "KALOS").include?("VOLTAGE")
  end
  def test_actual_clemont_win_sets_regional_badge_and_native_item_once
    assert H.clemont
    assert badge?
    assert H.voltage_open?
    assert_equal [:TM24], $bag
    refute H.clemont
    assert_equal [[:BLUE_KALOS_PRISM_LEADER, "Clemont", 0]], $battles
  end
  def test_quiz_floor_copy_and_false_contact_cannot_award
    $game_map.map_id = @leader.map_id = 5155
    refute H.clemont
    $game_map.map_id = @leader.map_id = 5153
    $game_player.event = @leader.dup
    refute H.clemont
    assert_empty $battles
    refute badge?
  end
  def test_power_and_quiz_requirements_left_unchanged
    $power = false
    refute H.clemont
    $power = true
    $progress.delete(H.key(3))
    refute H.clemont
    assert_empty $battles
  end
  def test_loss_or_disappearing_leader_before_result_does_not_award
    $result = 2
    refute H.clemont
    $result = 1
    $on_battle = -> { $game_player.event = nil }
    refute H.clemont
    refute badge?
    refute $progress.key?("prism_clemont_won")
    assert_empty $bag
  end
  def test_win_into_replaced_badge_ledger_is_not_committed
    $on_battle = -> { $region["achievements"] = $region["achievements"].dup }
    refute H.clemont
    refute badge?
  end
  def test_full_bag_does_not_erase_badge_and_reward_is_retriable_in_place
    $room = false
    assert H.clemont
    assert badge?
    refute $progress.key?("prism_tm24_received")
    $room = true
    assert H.clemont
    assert_equal [:TM24], $bag
    assert_equal 1, $battles.size
  end
  def test_transfer_during_victory_dialogue_cannot_grant_item_to_new_bag
    $dialogue = ->(text) { $bag = [] if text.include?("conquistou") }
    assert H.clemont
    assert badge?
    assert_empty $bag
    refute $progress.key?("prism_tm24_received")
  end
end
