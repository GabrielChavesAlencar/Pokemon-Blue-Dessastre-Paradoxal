require "minitest/autorun"
require_relative "alola_seam_iki_windows"

class TestAlolaUnrelatedNativeCaps < Minitest::Test
  Map=Struct.new(:map_id,:events)
  Event=Struct.new(:x,:y)
  Temp=Struct.new(:player_transferring)
  class Player
    attr_accessor :x,:y,:through,:passable,:calls
    def initialize
      @x,@y,@through,@passable,@calls=7,2,false,false,[]
    end
    def passable?(*args)
      @calls << args
      @passable
    end
    def move_generic(*)
      raise "the independent replay must not walk"
    end
  end
  def pbMapInterpreter
    Struct.new(:running) { define_method(:running?) { running } }.new(false)
  end
  def setup
    $scene=Object.new
    $map_factory=Object.new
    $game_map=Map.new(6010,{2=>Event.new(8,5)})
    $game_player=Player.new
    $game_temp=Temp.new(false)
    @probe=AlolaIkiSeamNative::Witness.new($scene,"not used in these controls")
    host=self
    @probe.define_singleton_method(:pbMapInterpreter) { host.pbMapInterpreter }
  end
  def test_east_cap_demands_engine_collision_without_steps_or_occupancy
    @probe.outer_route_cap!
    assert_equal [[32,24,6]],$game_player.calls
    assert_equal [6010,7,2],@probe.position
    assert_equal 1,@probe.untouched_caps
  end
  def test_iki_north_cap_requires_the_exact_map
    assert_raises(RuntimeError) { @probe.remote_cap!(6000,[14,1],[14,0],8) }
    assert_empty $game_player.calls
    $game_map=Map.new(6000,{})
    @probe.remote_cap!(6000,[14,1],[14,0],8)
    assert_equal [[14,1,8]],$game_player.calls
    assert_equal 1,@probe.untouched_caps
  end
  def test_passable_or_occupied_unrelated_port_fails_closed
    $game_player.passable=true
    assert_raises(RuntimeError) { @probe.outer_route_cap! }
    $game_player.passable=false
    $game_map.events[3]=Event.new(33,24)
    assert_raises(RuntimeError) { @probe.outer_route_cap! }
    assert_equal 0,@probe.untouched_caps
  end
  def test_pending_transfer_is_not_a_sealed_cap_proof
    $game_temp.player_transferring=true
    assert_raises(RuntimeError) { @probe.outer_route_cap! }
    assert_empty $game_player.calls
  end
end
