# frozen_string_literal: true
require "tmpdir"
require "json"
require "minitest/autorun"
require_relative "../scripts/regions/KalosPokemonVillage"
require_relative "../scripts/regions/KalosSnowbelleGym"
PROOF = JSON.parse(File.read(ARGV.fetch(0), encoding: "utf-8"))
module BlueKalosSnowbelleApproach
  def self.flags; $progress; end
end
module BlueKalosOpening
  def self.regional_state; $region; end
end
module BlueRegions
  def self.known?(key); key == "KALOS"; end
  def self.unlocked(_); ["KALOS"]; end
  def self.info(_); {"milestones" => BlueKalosSnowbelleGym::PREVIOUS + ["ICEBERG"]}; end
end
def _INTL(text); text; end
def pbMessage(_)
  $dialogues += 1
  $dialogue_hook&.call
end
class WulfricProgressTest < Minitest::Test
  V = BlueKalosPokemonVillage
  G = BlueKalosSnowbelleGym
  E = Struct.new(:id, :name, :x, :y, :map_id)
  M = Struct.new(:map_id, :events)
  A = Struct.new(:x, :y, :direction, :npc) do
    def pbFacingEvent(ignore); raise unless ignore; npc; end
  end
  def setup
    @old_dir = Dir.pwd
    @dir = Dir.mktmpdir
    Dir.chdir(@dir)
    Dir.mkdir("Data")
    [V, G].each { |mod| File.write(mod::READY_FILE, mod::READY_VALUE) }
    id = PROOF.fetch("id")
    @npc = E.new(*PROOF.fetch("event"), id)
    $game_map = M.new(id, {@npc.id => @npc})
    $game_player = A.new(*PROOF.fetch("approach"), @npc)
    $player = Object.new
    $progress = {"anistar_olympia_won" => true}
    $region = {"achievements" => {"KALOS" => G::PREVIOUS.dup}}
    $dialogues = 0
    $dialogue_hook = nil
  end
  def teardown
    Dir.chdir(@old_dir)
    [V, G].each { |mod| File.unlink(File.join(@dir, mod::READY_FILE)) }
    Dir.rmdir(File.join(@dir, "Data"))
    Dir.rmdir(@dir)
  end
  def test_physical_complete_dialogue_opens_existing_gym_once
    refute G.gym_open?
    assert V.meet_wulfric
    assert G.gym_open?
    refute V.meet_wulfric
    assert_equal 3, $dialogues
  end
  def test_copy_in_other_map_does_not_unlock
    $game_map.map_id = @npc.map_id = 5159
    refute V.meet_wulfric
    refute G.gym_open?
    assert_equal 0, $dialogues
  end
  def test_facing_the_wrong_copy_or_from_afar_does_not_unlock
    $game_player.npc = @npc.dup
    refute V.meet_wulfric
    $game_player.npc = @npc
    $game_player.y += 2
    refute V.meet_wulfric
    refute G.gym_open?
  end
  def test_leaving_the_first_dialogue_does_not_commit_or_show_the_second
    $dialogue_hook = -> { $game_player.direction = 2 }
    refute V.meet_wulfric
    assert_equal 1, $dialogues
    refute $progress.key?(V::MET)
    refute G.gym_open?
  end
  def test_player_replacement_after_final_line_does_not_commit
    $dialogue_hook = -> { $player = Object.new if $dialogues == 2 }
    refute V.meet_wulfric
    assert_equal 2, $dialogues
    refute G.gym_open?
  end
  def test_meeting_alone_cannot_replace_required_badges
    $region["achievements"]["KALOS"].delete("BUG")
    assert V.meet_wulfric
    refute G.gym_open?
  end
end
