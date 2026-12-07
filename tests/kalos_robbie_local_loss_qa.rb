# frozen_string_literal: true
require "json"
require "tmpdir"
require_relative "../scripts/regions/KalosVictoryRoad"
module BlueKalosOpening
  def self.has_partner?; true; end
end
module BattleCreationHelperMethods
  def self.skip_battle?; false; end
end
module TrainerBattle
  def self.start_core(*args)
    $fights << args
    flags = $game_temp.battle_rules.dup
    $game_temp.clear_battle_rules
    # Mirror only the pinned v21.1 native behavior under test.
    if [2, 5].include?($decision)
      if flags.include?("canlose")
        $recoveries += 1
      else
        $blackouts += 1
        $game_map = :unrelated_checkpoint
      end
    end
    $rule_log << flags
    $during_duel&.call
    $decision
  end
end
def _INTL(text); text; end
def pbMessage(*); end
def setBattleRule(*args); $game_temp.battle_rules.concat(args); end
def check(ok, message); raise message unless ok; end
Temp = Struct.new(:battle_rules) do
  def clear_battle_rules; battle_rules.clear; end
end
Meta = Struct.new(:partner)
Event = Struct.new(:id, :name, :map_id, :x, :y)
Board = Struct.new(:map_id, :events)
Actor = Struct.new(:event) do
  def pbFacingEvent(_); event; end
end
def BlueKalosVictoryRoad.flags; $progress; end
def BlueKalosVictoryRoad.badges_ready?; true; end
road = BlueKalosVictoryRoad
registry = JSON.parse(File.read(ARGV.fetch(0), encoding: "utf-8"))
id = registry.fetch("maps").find { |x| x.fetch("symbol") == "PORTICO_R21_R22" }.fetch("id")
npc = Event.new(5001, "VICTORY_PORTICO_ROBBIE", id, 14, 8)
$game_map = board = Board.new(id, {5001 => npc})
$game_player = Actor.new(npc)
$player = Object.new
$game_temp = Temp.new([])
$PokemonGlobal = Meta.new(nil)
$progress = {}
$blackouts = $recoveries = 0
$rule_log, $fights = [], []
$during_duel = nil
[2, 5].each do |result|
  $decision = result
  check(!road.robbie && !road.entry_open? && $game_map.equal?(board), "loss or draw advanced or left the gate")
end
check($recoveries == 2 && $blackouts == 0, "local recovery differs from native rule contract")
$PokemonGlobal.partner = :foreign_follower
check(!road.robbie && $fights.length == 2 && $PokemonGlobal.partner == :foreign_follower, "external ally consumed")
$PokemonGlobal.partner = nil
$decision = 1
$during_duel = -> { $PokemonGlobal = Meta.new(nil) }
check(!road.robbie && !road.entry_open?, "stale global accepted")
$during_duel = nil
check(road.robbie && road.entry_open? && !road.robbie, "once-only authentic win refused")
check($fights == Array.new(4, [:BLUE_KALOS_VICTORY_GATE, "Robbie", 0]), "unexpected battle trainer")
check($rule_log.uniq == [["single", "nopartner", "canlose", "cannotrun", "outcome", -1]], "Robbie retry rules wrong")
$decision = 1
check(road.native_win?(:BLUE_KALOS_VICTORY_ACE_F, "Alba") &&
      $rule_log.last == ["single", "nopartner", "cannotLose", "outcome", -1],
      "unrelated Victory Road trainer changed")
puts "KALOS_ROBBIE_LOCAL_LOSS_OK loss draw retry existing_gate foreign_ally stale_context actual_win other_duel_unchanged"
