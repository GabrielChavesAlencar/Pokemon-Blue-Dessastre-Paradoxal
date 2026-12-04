require "minitest/autorun"
require "minitest/mock"
require_relative "paldea_a04p_los_platos_center"

class LosPlatosCenterSourceTest < Minitest::Test
  C=PaldeaLosPlatosCenter
  Node=Struct.new(:id,:x,:y,:trigger,:character_name,:list)
  Command=Struct.new(:code,:parameters)
  Map=Struct.new(:map_id,:events)
  Hero=Struct.new(:x,:y,:direction,:through)
  Interpreter=Struct.new(:get_self,:active) do
    def running?; active; end
  end
  Temp=Struct.new(:in_battle,:player_transferring)
  Player=Struct.new(:party,:heals,:money) do
    def heal_party; self.heals+=1; end
  end
  def setup
    @old=[$game_map,$game_player,$player,$game_temp,$paldea_center_test_interp]
    commands=[Command.new(355,[C::CALL]),Command.new(0,[])]
    @nurse=Node.new(201,27,10,0,"NPC_SV_Nurse",commands)
    $game_map=Map.new(8001,{201=>@nurse})
    $game_player=Hero.new(27,11,8,false)
    $game_temp=Temp.new(false,false)
    $player=Player.new([Object.new],0,500)
    $paldea_center_test_interp=Interpreter.new(@nurse,true)
  end
  def teardown
    $game_map,$game_player,$player,$game_temp,$paldea_center_test_interp=@old
  end
  def test_free_native_recovery_only_after_confirmation
    C.stub(:ask,false) do
      C.stub(:pbMapInterpreter,$paldea_center_test_interp) do
        assert_equal(:declined,C.interact)
      end
    end
    assert_equal(0,$player.heals)
    C.stub(:ask,true) do
      C.stub(:thanks,nil) do
        C.stub(:pbMapInterpreter,$paldea_center_test_interp) do
          assert_equal(:healed,C.interact)
        end
      end
    end
    assert_equal(1,$player.heals)
    assert_equal(500,$player.money)
    assert_equal(1,$player.party.length)
  end
  def test_wrong_input_or_other_counter_does_not_get_to_confirm_dialog
    C.stub(:ask,-> { flunk "service reached from wrong location" }) do
      C.stub(:pbMapInterpreter,$paldea_center_test_interp) do
        $game_player.x=25
        assert_equal(:wrong_event,C.interact)
        $game_player.x=29
        assert_equal(:wrong_event,C.interact)
        $game_player.x=27
        $game_player.direction=6
        assert_equal(:wrong_event,C.interact)
        $game_player.direction=8
        $game_temp.player_transferring=true
        assert_equal(:wrong_event,C.interact)
        $game_temp.player_transferring=false
        @nurse.trigger=1
        assert_equal(:wrong_event,C.interact)
        @nurse.trigger=0
        @nurse.character_name="Portrayed by someone else"
        assert_equal(:wrong_event,C.interact)
      end
    end
    assert_equal(0,$player.heals)
  end
  def test_rechecks_same_nurse_and_pose_after_menu_and_never_heals_empty_team
    C.stub(:pbMapInterpreter,$paldea_center_test_interp) do
      C.stub(:ask,-> { $game_player.x=29; true }) do
        assert_equal(:wrong_event,C.interact)
      end
      $game_player.x=27
      $player.party.clear
      C.stub(:ask,-> { flunk "empty party cannot use service" }) do
        assert_equal(:empty_team,C.interact)
      end
    end
    assert_equal(0,$player.heals)
  end
end

# Native Essentials supplies this method. The source unit runs with no game loaded.
def pbMapInterpreter; $paldea_center_test_interp; end
