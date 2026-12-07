# frozen_string_literal: true
require "json"
require "minitest/autorun"
require "tmpdir"
require "digest"
require_relative "../scripts/regions/KalosKiloudeRival"
pin = JSON.parse(File.read(ARGV.fetch(0), encoding: "utf-8"))
raise "wrong North Pond identity" unless pin.fetch("maps").select { |r| r["id"] == 5064 }
                                          .map { |r| r["symbol"] } == ["KILOUDE_LAGO_NORTE"]
module BlueKalosMaisonSingles
  def self.local; $progress; end
  def self.native_participation_proof(_); $maison; end
end
module BlueKalosOpening
  def self.regional_state; {"initial" => "KALOS", "kalos_opening" => $progress}; end
end
def BlueKalosKiloudeRival.native_team?(role, variants)
  $fixture_compiled && variants.key?("#{role[1]}:#{role[2]}")
end
def BlueKalosKiloudeRival.native_result(roles)
  $battles += 1
  $while_battling&.call
  $decision
end
def _INTL(text, *); text; end
def pbMessage(*); end
def pbConfirmMessage(*); $confirmation.call; end

class NorthPondRosterTest < Minitest::Test
  R = BlueKalosKiloudeRival
  E = Struct.new(:id, :map_id, :name, :x, :y)
  M = Struct.new(:map_id, :events)
  A = Struct.new(:npc) do
    def pbFacingEvent(ignore); raise unless ignore; npc; end
  end
  P = Struct.new(:is_female) do
    def female?; is_female; end
  end
  def setup
    @cwd = Dir.pwd
    @tmp = Dir.mktmpdir
    Dir.chdir(@tmp)
    Dir.mkdir("Data")
    @npc = E.new(6501, 5064, "KALOS_KILOUDE_RIVAL", 16, 7)
    $game_map = M.new(5064, {6501 => @npc})
    $game_player = A.new(@npc)
    $player = P.new(true)
    $progress = {"starter" => "CHESPIN"} # Existing recorded choice only; no starter event runs.
    $maison = {"profile" => "c" * 64}
    $confirmation = -> { true }
    $decision = 1
    $battles = 0
    $fixture_compiled = true
    $while_battling = nil
    @initial_hash = fixture("revision-a")
  end
  def teardown
    Dir.chdir(@cwd)
    [R::READY, R::PROFILE].each do |file|
      File.unlink(File.join(@tmp, file)) if File.file?(File.join(@tmp, file))
    end
    Dir.rmdir(File.join(@tmp, "Data"))
    Dir.rmdir(@tmp)
  end
  def fixture(revision)
    # A temporary proof-shape test only: no actual roster is invented or installed.
    raw = JSON.generate({"schema" => 1, "region" => "KALOS", "event" => "KILOUDE_RIVAL",
                         "source_ref" => "QA fixture #{revision}", "source_sha256" => "a" * 64,
                         "variants" => {"Calem:0" => nil}})
    d = Digest::SHA256.hexdigest(raw)
    File.write(R::PROFILE, raw)
    File.write(R::READY, d)
    d
  end
  def test_exact_map_and_same_profile_native_win_is_recorded_once
    assert R.challenge
    assert_equal @initial_hash, $progress[R::RECEIPT]["rival_profile"]
    refute R.challenge
    assert_equal 1, $battles
  end
  def test_replacement_of_both_valid_profile_and_marker_during_battle_cannot_pin_a_stale_win
    $while_battling = -> { fixture("revision-b") }
    refute R.challenge
    refute $progress.key?(R::RECEIPT)
    $while_battling = nil
    assert R.challenge
    refute_equal @initial_hash, $progress[R::RECEIPT]["rival_profile"]
  end
  def test_compiled_roster_change_without_profile_drift_is_not_a_victory_receipt
    $while_battling = -> { $fixture_compiled = false }
    refute R.challenge
    refute $progress.key?(R::RECEIPT)
  end
  def test_roster_drift_in_prompt_prevents_native_duel
    $confirmation = -> { fixture("revision-b"); true }
    refute R.challenge
    assert_equal 0, $battles
  end
  def test_foreign_lake_and_wrong_clone_are_refused
    $game_map.map_id = @npc.map_id = 5063
    refute R.challenge
    $game_map.map_id = @npc.map_id = 5064
    $game_player.npc = @npc.dup
    refute R.challenge
    assert_equal 0, $battles
  end
  def test_missing_profile_or_maison_proof_remains_a_blocker
    File.unlink(R::READY)
    refute R.challenge
    assert_equal 0, $battles
    fixture("revision-a")
    $maison = nil
    refute R.challenge
    assert_equal 0, $battles
  end
end
