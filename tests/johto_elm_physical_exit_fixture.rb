# frozen_string_literal: true
require_relative "../scripts/regions/JohtoElmMapIDPrologue"

Mon = Struct.new(:species, :level) { def fainted?; false; end }
Avatar = Struct.new(:x,:y,:direction)
Player = Struct.new(:party)
Map = Struct.new(:map_id,:events)
Temp = Struct.new(:player_transferring,:player_new_map_id,:player_new_x,:player_new_y,:player_new_direction)
Op = Struct.new(:code,:parameters)
Door = Struct.new(:id,:x,:y,:trigger,:list)

module BlueMapIDLabRegionalStart
  PROLOGUE = "mapid_physical_prologue"
  def self.prologue_in_progress?(_region)
    %w[pending starter_received].include?($state.dig(PROLOGUE,"phase"))
  end
  def self.prologue_pending?(_region)
    $state.dig(PROLOGUE,"phase") == "pending"
  end
  def self.finish_prologue!(_region)
    raise "called before native transfer" unless $game_map.map_id == 1002 && !$game_temp.player_transferring
    $finished += 1
    $state[PROLOGUE]["phase"] = "complete"
    true
  end
end
module BlueJohtoPilot
  def self.regional_state; $state; end
end
class InterpreterFixture
  def initialize(event, commands, index)
    @door,@list,@index = event,commands,index
  end
  def running?; !@list.nil?; end
  def get_self; @door; end
end
def pbMapInterpreter; $interpreter; end

class Scene_Map
  def transfer_player(cancel_swimming = true)
    raise "simulated engine failure" if $fail_do_transfer
    $game_temp.player_transferring = false
    $game_map = Map.new($game_temp.player_new_map_id,{})
    $game_player.x = $game_temp.player_new_x
    $game_player.y = $game_temp.player_new_y
    $game_player.direction = $game_temp.player_new_direction
    $game_player.x += 1 if $wrong_landing
    $player.party[0] = Mon.new(:CHIKORITA,5) if $swap_partner
    [:engine_result,cancel_swimming]
  end
end

START = BlueMapIDLabRegionalStart::PROLOGUE
A = BlueJohtoElmMapIDPrologue
def assert(value, message); raise message unless value; end
ids = {"JH_NPC_ELM"=>2,"JH_STARTER_CHIKORITA"=>3,"JH_STARTER_CYNDAQUIL"=>4,"JH_STARTER_TOTODILE"=>5}
assert(A.register(1074,ids) && A.register(1074,ids),"needs exact repeat-safe staging")
assert(Scene_Map.ancestors.count(A::PhysicalExit) == 1,"one physical hook only")
assert(!A.register(1075,ids),"conflicting staging changes the owner")

def reset
  $state = {START=>{"version"=>1,"region"=>"JOHTO","phase"=>"starter_received","starter"=>"CHIKORITA"},
            "johto_pilot"=>{"elm_intro"=>true,"starter_received"=>true,"starter"=>"CHIKORITA"}}
  $player = Player.new([Mon.new(:CHIKORITA,5)])
  $game_player = Avatar.new(9,11,2)
  $game_temp = Temp.new(true,1002,5,22,2)
  commands = [Op.new(201,[0,1002,5,22,2,0]),Op.new(0,[])]
  $door = Door.new(1,9,12,1,commands)
  $game_map = Map.new(1074,{1=>$door})
  $interpreter = InterpreterFixture.new($door,commands,1)
  $scene = Scene_Map.new
  $finished = 0
  $fail_do_transfer = $wrong_landing = $swap_partner = false
end

[0,1].each do |transition|
  reset
  $door.list[0].parameters[5] = transition
  $game_player.y = 12 if transition == 1
  before = $player.party.first
  assert($scene.transfer_player(false) == [:engine_result,false],"native argument/return changed")
  assert($finished == 1 && $state[START]["phase"] == "complete" && $player.party.first.equal?(before),
         "authored exit didn't close exactly once")
  $scene.transfer_player
  assert($finished == 1,"repeated transfer closed twice")
end

{
  wrong_origin: -> { $game_map.map_id = 1073 },
  wrong_destination: -> { $game_temp.player_new_y = 23 },
  wrong_landing: -> { $wrong_landing = true },
  swapped_partner: -> { $swap_partner = true },
  unqueued: -> { $game_temp.player_transferring = false },
  no_interpreter: -> { $interpreter = nil },
  unrelated_door: -> { $game_map.events = {1 => $door.dup} },
  not_at_door: -> { $game_player.x = 8 },
  wrong_facing: -> { $game_player.direction = 8 },
  non_native_command: -> { $door.list[0].code = 355 },
  indirect_warp: -> { $door.list[0].parameters[0] = 1 },
  wrong_native_command_index: -> { $interpreter = InterpreterFixture.new($door,$door.list,0) },
  changed_command_list: -> { $interpreter = InterpreterFixture.new($door,$door.list.dup,1) },
  legacy_or_visitor: -> { $state.delete(START) },
  no_partner: -> { $player.party.clear },
  wrong_partner: -> { $player.party[0] = Mon.new(:TOTODILE,5) },
  pending: -> { $state[START]["phase"] = "pending" },
  unrelated_johto_flag: -> { $state["johto_pilot"].delete("elm_intro") }
}.each do |label, mutate|
  reset
  mutate.call
  before = Marshal.dump($state)
  assert($scene.transfer_player == [:engine_result,true],"#{label}: transferred differently")
  assert($finished == 0 && Marshal.dump($state) == before,"#{label}: closed or rewrote state")
end

reset
$fail_do_transfer = true
begin
  $scene.transfer_player
  raise "native engine failure was swallowed"
rescue RuntimeError => error
  assert(error.message == "simulated engine failure","native engine error did not propagate")
end
assert($finished == 0 && $state[START]["phase"] == "starter_received","failed transfer closed the prologue")
puts "MAPID_JOHTO_ELM_EXIT_FIXTURE_OK authored_success=2 negatives=19 duplicate=2"
