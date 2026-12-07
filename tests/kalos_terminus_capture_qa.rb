# frozen_string_literal: true
require "json"
require "minitest/autorun"
require_relative "../scripts/regions/KalosTerminus"
pins = JSON.parse(File.read(ARGV.shift, encoding: "utf-8"))
raise "wrong Terminus identity" unless pins.fetch("maps").select { |r| r["id"] == 5149 }
                                         .map { |r| r["symbol"] } == ["TERMINUS_ZYGARDE"]
module Battle; end
load ARGV.shift # exact, hash-verified native Peer loaded with minimal fixture classes
module Settings
  HEAL_STORED_POKEMON = false
end
module BlueKalosLeagueHall
  def self.flags; $local; end
  def self.archive(_); $archive; end
  def self.ready?; true; end
end
module BlueKalosOpening
  def self.has_partner?; true; end
end
module BattleCreationHelperMethods
  def self.skip_battle?; false; end
end
module WildBattle
  def self.start_core(foe)
    $arg = foe
    $attempts += 1
    $in_battle&.call(foe)
    $game_temp.clear_battle_rules
    $decision
  end
end
def BlueKalosTerminus.ready?; true; end
def BlueKalosTerminus.foe; $wild; end
def _INTL(text); text; end
def pbMessage(*); end
def pbConfirmMessage(*); $confirmation.call; end
def setBattleRule(*args); $game_temp.battle_rules.concat(args); end

class TerminusCaptureTest < Minitest::Test
  H = BlueKalosTerminus
  Event = Struct.new(:id, :map_id, :name, :x, :y)
  Board = Struct.new(:map_id, :events)
  Actor = Struct.new(:npc) do
    def pbFacingEvent(ignore); raise unless ignore; npc; end
  end
  Trainer = Struct.new(:party, :full) do
    def party_full?; full; end
  end
  PC = Struct.new(:boxes, :currentBox) do
    def pbStoreCaught(foe); boxes[0] << foe; 0; end
  end
  Temp = Struct.new(:battle_rules) do
    def clear_battle_rules; battle_rules.clear; end
  end
  Mon = Struct.new(:species)
  def setup
    @npc = Event.new(6001, 5149, "KALOS_TERMINUS_ZYGARDE", 13, 6)
    $game_map = Board.new(5149, {6001 => @npc})
    $game_player = Actor.new(@npc)
    $player = Trainer.new([Mon.new(:CHESPIN)], false)
    $PokemonStorage = PC.new([[]], 0)
    $game_temp = Temp.new([])
    $wild = Mon.new(:ZYGARDE)
    $local = {}
    $archive = {}
    $attempts = 0
    $decision = 4
    $confirmation = -> { true }
    $in_battle = nil
  end
  def test_native_party_storage_witness_commits_once
    $in_battle = ->(pkmn) do
      assert_equal H::PENDING, $local[H::RECEIPT]
      Battle::Peer.new.pbStorePokemon($player, pkmn)
      refute H.interact
    end
    assert H.interact
    assert_same $wild, $arg
    assert_equal "caught", $local[H::RECEIPT]
    refute H.interact
    assert_equal 1, $attempts
  end
  def test_native_pc_storage_is_also_a_witness
    $player.full = true
    $in_battle = ->(pkmn) { Battle::Peer.new.pbStorePokemon($player, pkmn) }
    assert H.interact
    assert_same $wild, $PokemonStorage.boxes[0].first
    assert_equal "caught", $local[H::RECEIPT]
  end
  def test_same_species_is_not_the_caught_individual
    $player.party << $wild.dup
    refute H.interact
    assert_equal H::PENDING, $local[H::RECEIPT]
    refute H.interact
    assert_equal 1, $attempts
  end
  def test_missing_hall_or_contact_cannot_start_attempt
    $archive = nil
    H.interact
    assert_empty $local
    $archive = {}
    $game_map.map_id = @npc.map_id = 5150
    refute H.interact
    assert_equal 0, $attempts
  end
  def test_flee_lose_and_draw_release_only_pending_lock
    [3, 2, 5].each do |decision|
      $decision = decision
      refute H.interact
      refute $local.key?(H::RECEIPT)
    end
    assert_equal 3, $attempts
  end
  def test_true_ko_preserves_existing_review_policy
    $decision = 1
    assert H.interact
    assert_equal "ko_pending_policy", $local[H::RECEIPT]
    refute H.interact
  end
  def test_hall_replaced_after_capture_never_accepts_or_respawns
    $in_battle = ->(pkmn) { Battle::Peer.new.pbStorePokemon($player, pkmn); $archive = {} }
    refute H.interact
    assert_equal H::PENDING, $local[H::RECEIPT]
    refute H.interact
    assert_equal 1, $attempts
  end
  def test_prebattle_cancel_creates_no_lock
    $confirmation = -> { false }
    refute H.interact
    refute $local.key?(H::RECEIPT)
    assert_equal 0, $attempts
  end
end
