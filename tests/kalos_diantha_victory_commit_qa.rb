# frozen_string_literal: true
require "json"
require "minitest/autorun"
require_relative "../scripts/regions/KalosLeagueDiantha"
pins = JSON.parse(File.read(ARGV.fetch(0), encoding: "utf-8"))
raise "arena identity changed" unless pins.fetch("maps").select { |x| x["id"] == 5080 }.map { |x| x["symbol"] } == ["LIGA_KALOS_DIANTHA"]
module Settings
  MAX_PARTY_SIZE = 6
end
module GameData
  module Species
    def self.try_get(id); Object.new if id == "GARDEVOIR"; end
  end
end
module BlueKalosLeagueEntry
  def self.flags; $progress; end
  def self.attempt(_); $attempt; end
  def self.native_result(type, name)
    $fights << [type, name]
    $during&.call
    $decision
  end
  def self.replace_attempt(_local, status)
    $attempt = {"status" => status, "wins" => {}}
  end
end
module BlueKalosLeagueHall
  def self.ready?; $hall_ready; end
end
def BlueKalosLeagueDiantha.arena_open?; true; end
def BlueKalosLeagueDiantha.mega_configured?; true; end
def _INTL(text); text; end
def pbMessage(*); end
def pbConfirmMessage(*); $prompts += 1; $confirm.call; end

class KalosChampionCommitTest < Minitest::Test
  H = BlueKalosLeagueDiantha
  Event = Struct.new(:id, :map_id, :name, :x, :y)
  Map = Struct.new(:map_id, :events)
  Actor = Struct.new(:event) do
    def pbFacingEvent(ignore); raise unless ignore; event; end
  end
  Mon = Struct.new(:species, :form, :level) do
    def egg?; false; end
  end
  Trainer = Struct.new(:party)
  def setup
    @npc = Event.new(5301, 5080, "LEAGUE_DIANTHA", 11, 6)
    $game_map = Map.new(5080, {5301 => @npc})
    $game_player = Actor.new(@npc)
    $player = Trainer.new([Mon.new(:GARDEVOIR, 0, 66)])
    $progress = {}
    $attempt = {"status" => "active"}
    $decision = 1
    $prompts = 0
    $fights = []
    $confirm = -> { true }
    $during = nil
    $hall_ready = true
  end
  def test_exact_victory_commits_original_team_and_receipt_together
    $during = -> { $player.party[0].level = 67 }
    assert H.battle
    assert_equal true, $attempt[H::RECEIPT]
    assert_equal [{"species" => "GARDEVOIR", "form" => 0, "level" => 66}], $attempt[H::PARTY_PROOF]
    refute H.battle
    assert_equal [[H::TYPE, "Diantha"]], $fights
  end
  def test_corrupt_team_cannot_create_a_hall_less_win
    $player.party = [Mon.new(:INVALID, 0, 66)]
    refute H.battle
    refute $attempt.key?(H::RECEIPT)
    refute $attempt.key?(H::PARTY_PROOF)
    assert_empty $fights
  end
  def test_player_party_replaced_during_battle_leaves_both_clear
    $during = -> { $player.party[0] = Mon.new(:GARDEVOIR, 0, 66) }
    refute H.battle
    refute $attempt.key?(H::RECEIPT)
    refute $attempt.key?(H::PARTY_PROOF)
  end
  def test_wrong_arena_and_same_slot_clone_are_refused
    $game_map.map_id = @npc.map_id = 5086
    refute H.battle
    $game_map.map_id = @npc.map_id = 5080
    $game_player.event = @npc.dup
    refute H.battle
    assert_equal 0, $prompts
  end
  def test_loss_in_correct_arena_still_ends_the_attempt
    $decision = 2
    refute H.battle
    assert_equal "failed", $attempt["status"]
    refute $attempt.key?(H::RECEIPT)
  end
  def test_loss_from_other_context_cannot_erase_active_attempt
    $decision = 2
    $during = -> { $game_player.event = nil }
    refute H.battle
    assert_equal "active", $attempt["status"]
  end
  def test_legacy_incomplete_victory_can_gain_proof_only_by_actual_rematch
    $attempt[H::RECEIPT] = true
    $hall_ready = false
    refute H.battle
    assert_empty $fights
    $hall_ready = true
    assert H.battle
    assert_equal true, $attempt[H::RECEIPT]
    assert_equal 1, $attempt[H::PARTY_PROOF].length
  end
  def test_nested_prompt_does_not_start_second_duel
    $confirm = -> { refute H.battle; true }
    assert H.battle
    assert_equal 1, $fights.length
  end
end
