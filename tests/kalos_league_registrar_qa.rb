# frozen_string_literal: true
require "json"
require "minitest/autorun"
require "tmpdir"
require_relative "../scripts/regions/KalosLeagueEntry"
pins = JSON.parse(File.read(ARGV.fetch(0), encoding: "utf-8"))
raise "vestibule identity changed" unless pins.fetch("maps").select { |x| x["id"] == 5086 }.map { |x| x["symbol"] } == ["LIGA_KALOS_VESTIBULO"]
def _INTL(text); text; end
def pbMessage(text, *args); $choice_hook&.call; $choice; end
def pbConfirmMessage(text); $prompt_count += 1; $confirm.call; end
module BlueKalosVictoryRoad
  def self.flags; $league_local; end
  def self.badges_ready?; true; end
  def self.upper_open?; true; end
end
module BlueKalosOpening
  def self.has_partner?; $party_ok; end
end
class LeagueRegistrarTest < Minitest::Test
  H = BlueKalosLeagueEntry
  Event = Struct.new(:id, :name, :map_id, :x, :y)
  Board = Struct.new(:map_id, :events)
  Actor = Struct.new(:event) do
    def pbFacingEvent(ignore_interpreter); raise unless ignore_interpreter; event; end
  end
  def setup
    @cwd = Dir.pwd
    @dir = Dir.mktmpdir
    Dir.chdir(@dir)
    Dir.mkdir("Data")
    File.write(H::READY_FILE, H::READY_VALUE)
    @desk = Event.new(5101, "LEAGUE_ATTEMPT_DESK", 5086, 13, 12)
    $game_map = Board.new(5086, {5101 => @desk})
    $game_player = Actor.new(@desk)
    $player = Object.new
    $league_local = {}
    $party_ok = true
    $choice = 1
    $choice_hook = nil
    $confirm = -> { true }
    $prompt_count = 0
  end
  def teardown
    Dir.chdir(@cwd)
    File.unlink(File.join(@dir, H::READY_FILE))
    Dir.rmdir(File.join(@dir, "Data"))
    Dir.rmdir(@dir)
  end
  def seed(status = "active", wins = {"malva" => true})
    H.replace_attempt($league_local, status)["wins"] = wins
    H.attempt
  end
  def test_new_attempt_is_registered_at_the_real_desk
    assert H.registrar
    assert_equal({"schema" => 1, "status" => "active", "wins" => {}}, H.attempt)
  end
  def test_wrong_room_or_wrong_event_cannot_reset
    saved = seed
    $game_map.map_id = 5087
    @desk.map_id = 5087
    refute H.registrar
    $game_map.map_id = @desk.map_id = 5086
    $game_player.event = @desk.dup
    refute H.registrar
    assert_same saved, H.attempt
    assert_equal 0, $prompt_count
  end
  def test_confirmed_restart_and_abandonment_are_still_available
    saved = seed
    assert H.registrar
    refute_same saved, H.attempt
    assert_empty H.attempt["wins"]
    $choice = 2
    $party_ok = false # existing abandonment does not require a usable partner
    assert H.registrar
    assert_equal "abandoned", H.attempt["status"]
  end
  def test_malformed_attempt_is_never_overwritten
    invalid = {"schema" => 1, "status" => "active", "wins" => {"invalid" => true}}
    $league_local[H::ATTEMPT] = invalid
    refute H.registrar
    assert_same invalid, $league_local[H::ATTEMPT]
    assert_equal 0, $prompt_count
  end
  def test_leaving_desk_during_confirmation_preserves_progress
    saved = seed
    $confirm = -> { $game_player.event = nil; true }
    refute H.registrar
    assert_same saved, H.attempt
  end
  def test_new_in_place_victory_before_or_during_confirmation_is_preserved
    saved = seed
    $choice_hook = -> { saved["wins"]["siebold"] = true }
    refute H.registrar
    assert_equal 0, $prompt_count
    $choice_hook = nil
    $confirm = -> { saved["wins"]["drasna"] = true }
    refute H.registrar
    assert_equal %w[malva siebold drasna], H.attempt["wins"].keys
  end
  def test_missing_record_cannot_be_replaced_if_one_appears_during_dialogue
    $confirm = -> { seed; true }
    refute H.registrar
    assert_equal({"malva" => true}, H.attempt["wins"])
  end
  def test_failed_attempt_can_be_reopened_but_cancel_does_not_change_it
    saved = seed("failed", {})
    $confirm = -> { false }
    refute H.registrar
    assert_same saved, H.attempt
    $confirm = -> { true }
    assert H.registrar
    assert_equal "active", H.attempt["status"]
  end
end
