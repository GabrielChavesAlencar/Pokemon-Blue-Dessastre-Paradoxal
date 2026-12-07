# frozen_string_literal: true
require "json"
require "minitest/autorun"
module EventHandlers
  @hooks = Hash.new { |h,k| h[k] = {} }
  def self.add(event, key, block); @hooks[event][key] = block; end
  def self.trigger(event, *args); @hooks[event].each_value { |f| f.call(*args) }; end
end
class Game_Player < Struct.new(:x, :y, :move_route_forcing)
end
class Scene_Map; end
module BlueKalosPowerPlant
  def self.flags; $progress; end
end
def pbMapInterpreterRunning?; $interpreter; end
def pbBattleOnStepTaken(*); end
proof = JSON.parse(File.read(ARGV.shift, encoding: "utf-8"))
module BlueKalosR13DustBindings; end
BlueKalosR13DustBindings.const_set(:ZONES, proof.fetch("zones").transform_keys(&:to_i))
BlueKalosR13DustBindings.const_set(:DIRTS, proof.fetch("table").map { |weight, mon, first, last| [weight, mon.to_sym, first, last] })
stock = File.read(ARGV.shift, encoding: "utf-8")
dispatch, = stock.scan(/^def pbOnStepTaken\(eventTriggered\)\n.*?^end$/m)
raise "native step contract absent" unless dispatch
TOPLEVEL_BINDING.eval(dispatch, "verified native pbOnStepTaken")
require_relative "../scripts/regions/KalosR13Dust"
def BlueKalosR13Dust.ready?; true; end
class DustStepOwnershipTest < Minitest::Test
  D = BlueKalosR13Dust
  Globe = Struct.new(:stepcount, :repel, :forced) do
    def forced_movement?; forced; end
  end
  Map = Struct.new(:map_id, :events)
  Temp = Struct.new(:in_menu, :encounter_triggered)
  def setup
    $game_player = Game_Player.new(8, 9, false)
    $game_map = Map.new(5121, {})
    $PokemonGlobal = Globe.new(0, 0, false)
    $game_temp = Temp.new(false, false)
    $progress = {}
    $interpreter = false
    assert D.install
    D.reset(D.route_map)
  end
  def emit_step(x, y, forced: false)
    $game_player.x = x
    $game_player.y = y
    $game_player.move_route_forcing = forced
    # Game_Character's low-level step completion fires even on forced routes.
    EventHandlers.trigger(:on_step_taken, $game_player)
    pbOnStepTaken(false)
  end
  def with_five
    [[8,10],[9,10],[10,10],[11,10],[12,10]]
  end
  def mound
    D.instance_variable_get(:@mound)
  end
  def test_five_ordinary_native_steps_make_one_mound_at_original_zone
    with_five.each_with_index do |(x,y), i|
      emit_step(x,y)
      assert_nil mound if i < 4
    end
    assert_equal [8,10,12,12], mound[:rect]
    assert_equal 5, $PokemonGlobal.stepcount
  end
  def test_forced_movement_and_interpreter_do_not_produce_mounds
    with_five.each { |x,y| emit_step(x,y, forced: true) }
    assert_nil mound
    assert_equal 0, $PokemonGlobal.stepcount
    D.reset(D.route_map)
    $game_player.x, $game_player.y = 8, 9
    D.reset(D.route_map)
    $interpreter = true
    with_five.each { |x,y| emit_step(x,y) }
    assert_nil mound
    assert_equal 0, $PokemonGlobal.stepcount
  end
  def test_script_that_starts_before_render_cancels_pending_contact
    D.instance_variable_set(:@pending, [8,9])
    $game_player.move_route_forcing = true
    D.frame
    assert_nil D.instance_variable_get(:@pending)
    assert_nil mound
  end
  def test_unnotified_tile_gap_does_not_reuse_prior_partial_walk
    with_five.take(4).each { |x,y| emit_step(x,y) }
    assert_equal 4, D.instance_variable_get(:@steps)
    # Only subsequent legitimate steps continue; do not carry the first four.
    emit_step(8,12)
    assert_nil mound
    assert_equal 0, D.instance_variable_get(:@steps)
  end
  def test_native_global_forced_movement_is_conservative_even_in_custom_dispatch
    $PokemonGlobal.forced = true
    with_five.each { |x,y| emit_step(x,y) }
    assert_nil mound
    assert_equal 0, D.instance_variable_get(:@steps)
  end
end
