# frozen_string_literal: true
require "minitest/autorun"
module PaldeaTreasureHunt
  module A; end
end
require_relative "paldea_area_zero_story_gate"
require_relative "paldea_area_zero_finale"
require_relative "paldea_area_zero_native_battle"

module GameData
  class Species
    def self.exists?(_id); true; end
  end
  Move = Item = Ability = Species
end
module PaldeaGymBattleKit
  def self.register(*); true; end
end
class Pokemon
  attr_reader :species,:level,:moves,:ability_id
  attr_accessor :item,:tera_type
  def initialize(species,level)
    @species,@level,@moves=species,level,[]
  end
  def ability=(ability); @ability_id=ability; end
  def learn_move(move); @moves << Struct.new(:id).new(move); end
end
class NPCTrainer
  attr_accessor :party,:items
  def initialize(*); end
end
class GameTemp
  attr_reader :battle_rules
  def initialize; @battle_rules={}; end
  def clear_battle_rules; @battle_rules.clear; end
end
class Battle
  attr_accessor :party1starts,:party2starts,:ally_items,:items
  def initialize(scene,party,opponents,players,_trainers)
    $witness=[$player.party,party,opponents,players,scene]
  end
  def pbStartBattle
    raise "battle exception fixture" if $fixture_error
    $fixture_result
  end
end
module BattleCreationHelperMethods
  def self.skip_battle?; false; end
  def self.create_battle_scene
    Class.new do
      attr_reader :last_message
      def pbItemMenu(*); true; end
      def pbDisplay(message); @last_message=message; end
    end.new
  end
  def self.prepare_battle(_fight); $witness_rules=$game_temp.battle_rules.dup; end
end
module Input
  def self.update; end
end
def pbResolveBitmap(path); !$block_art && path; end
def setBattleRule(rule); $game_temp.battle_rules[rule]=true; end
def pbGetTrainerBattleBGM(_trainers); "fixture"; end
def pbBattleAnimation(*); yield; end
def pbSceneStandby; yield; end

class NativeProtocolRosterTest < Minitest::Test
  def setup
    @bridge=PaldeaAreaZeroFinale::NativeBridge.new(arrival:->(_version) { :retry })
    $game_temp=GameTemp.new
    $game_map=Struct.new(:map_id).new(8056)
    @original=[Pokemon.new(:PIKACHU,40),Pokemon.new(:EEVEE,40)]
    $player=Struct.new(:party).new(@original)
    $block_art=$fixture_error=false
    $fixture_result=1
    $witness=nil
  end

  def test_companion_is_battle_local_and_locked_bag
    before=Marshal.dump(@original)
    assert_equal :won,@bridge.protocol(:Scarlet,:KORAIDON,:ORICHALCUMPULSE,72,68)
    assert_same @original,$player.party
    assert_equal before,Marshal.dump($player.party)
    assert_same @original,$witness[0]
    assert_equal [[:KORAIDON,68]],$witness[1].map { |m| [m.species,m.level] }
    assert_equal [[:KORAIDON,72]],$witness[2].map { |m| [m.species,m.level] }
    refute_same $witness[1][0],$witness[2][0]
    refute $witness[4].pbItemMenu(0,true)
    assert $witness_rules["noExp"]
    assert $witness_rules["disablePokeballs"] || $witness_rules["disablePokeBalls"]
    assert_empty $game_temp.battle_rules
  end

  def test_wrong_edition_assets_and_engine_failure_are_not_wins
    assert_equal :unavailable,@bridge.protocol(:Violet,:KORAIDON,:ORICHALCUMPULSE,72,68)
    $block_art=true
    assert_equal :unavailable,@bridge.protocol(:Violet,:MIRAIDON,:HADRONENGINE,72,68)
    assert_nil $witness
    $block_art=false
    $fixture_error=true
    assert_raises(RuntimeError) { @bridge.protocol(:Violet,:MIRAIDON,:HADRONENGINE,72,68) }
    assert_same @original,$player.party
    assert_empty $game_temp.battle_rules
    $fixture_error=false
    $fixture_result=2
    assert_equal :retry,@bridge.protocol(:Violet,:MIRAIDON,:HADRONENGINE,72,68)
  end
end
