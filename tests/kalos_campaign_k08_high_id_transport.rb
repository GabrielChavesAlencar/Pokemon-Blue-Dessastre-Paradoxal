# Descriptor/ineligible-dispatch proof only. No engine, map bytes, travel or saves.
require "json"
require "tmpdir"
require "fileutils"
class PokemonGlobalMetadata
  attr_accessor :blue_regions
end
require_relative "../scripts/regions/KalosOpeningStory"
module BlueKalosCoumarineGym
  def self.flags; BlueKalosOpening.flags; end
  def self.plant_open?; $badge && !!flags; end
end
module BlueKalosPowerGenerator
  def self.power_online?; $grid; end
end
require_relative "../scripts/regions/KalosRoute13Fly"
require_relative "../scripts/regions/KalosLumioseNorth"
%w[fly cab].each { |side| load File.join(ENV.fetch("KALOS_BINDINGS_DIR"),side+".rb") }
auth=JSON.parse(File.read(File.join(ENV.fetch("KALOS_BINDINGS_DIR"),"metadata.json")))
class Scene_Map
  def transfer_player; raise "source-only fixture must never travel"; end
end
Map=Struct.new(:map_id,:events)
Event=Struct.new(:id,:name,:map_id,:x,:y)
Actor=Struct.new(:facing) do
  def pbFacingEvent(_); facing; end
  def can_map_transfer_with_follower?; true; end
end
def _INTL(text,*); text; end
def pbMessage(*); nil; end
def pbConfirmMessage(*)
  hook,$on_confirm=$on_confirm,nil
  hook.call if hook
  $confirm
end
def pbFadeOutIn
  raise "ineligible fixture may not reach transfer"
end
def assign(mod, name, data)
  mod.send(:remove_const,name)
  mod.const_set(name,data)
end
def check(ok,label); raise label unless ok; end
fly=BlueKalosRoute13Fly
cab=BlueKalosLumioseNorth
fly_bind=BlueKalosFlyBindings
cab_bind=BlueKalosLumioseCabBindings
real_landings=fly_bind::LANDINGS
real_lines=cab_bind::LINES
check(real_landings.to_h { |k,_,*v| [k,v] }==fly::MAPID_LAB_LANDINGS,"generated ledger Fly rows differ")
check(real_lines==cab::MAPID_LAB_LINES,"generated ledger cab rows differ")
auth.fetch("visits").each do |clinic,(event,name,key)|
  check(fly::MAPID_LAB_CLINICS[key][0,3]==[auth["ids"][clinic], event, name],
        "clinic ID or authored nurse mismatch")
end
auth.fetch("cab").each do |callback,(event,(x,y),name)|
  direction=callback[/:(\w+)/,1].to_sym
  check(cab::MAPID_LAB_STOPS[direction]==[event,name,x,y],"cab event differs from source")
end
Dir.mktmpdir("kalos-k08-high-transport-source") do |fixture|
  Dir.chdir(fixture) do
    $PokemonGlobal=PokemonGlobalMetadata.new
    $PokemonGlobal.blue_regions={"version"=>1,"current"=>"KALOS"}
    $badge=false; $grid=false; $confirm=false; $on_confirm=nil
    $player=Struct.new(:money).new(2000)
    $game_temp=Struct.new(:player_transferring).new(false)
    $scene=Scene_Map.new
    FileUtils.mkdir_p("Data")
    check(!fly.policy_enabled? && !cab.north_open?, "ledger alone activated features")
    File.write(fly::READY_FILE,fly::READY_VALUE)
    check(!fly.policy_enabled?, "Fly missing opt-in accepted")
    File.write(fly::POLICY_FILE,fly::POLICY_VALUE)
    File.write(cab::READY_FILE,cab::READY_VALUE)
    check(fly.policy_enabled? && !fly.route_open? && fly.field_result==:badge &&
          !cab.north_open?,"recognized tuples bypassed story")
    $badge=true
    check(fly.route_open? && fly.field_result==:hm && fly.destinations.empty?,
          "recognized tuples bypassed HM or visit")
    broken=real_landings.map(&:dup)
    [[23,26,7],[5097,26,7],[5140,27,7],[5140,26,8]].each do |row|
      broken[0][2,3]=row
      assign(fly_bind,:LANDINGS,broken)
      check(!fly.policy_enabled?,"mixed, alternate, or shifted high landing was accepted")
    end
    assign(fly_bind,:LANDINGS,[["SHALOUR","Shalour",23,1,1],["COUMARINE_ALTA","Coumarine",24,1,1]])
    check(fly.policy_enabled?, "low-ID test compatibility changed")
    assign(fly_bind,:LANDINGS,real_landings)
    fly::MAPID_LAB_CLINICS.each do |key,(clinic,n,nm,x,y)|
      nurse=Event.new(n,nm,clinic,x,y)
      $game_map=Map.new(clinic,{n=>nurse})
      $game_player=Actor.new(nurse.dup)
      check(!fly.register(key,clinic),"wrong exact nurse accepted")
      $game_player.facing=nurse
      check(fly.register(key,clinic), "actual authored nurse descriptor denied")
      other=fly::LANDING_KEYS.find { |name| name!=key }
      check(!fly.register(other,clinic),"clinic could enter other visit")
    end
    check(cab.line(:north)==real_lines[:north] && cab.line(:south)==real_lines[:south],
          "exact two high lines refused")
    wrong=[real_lines[:north].rotate(1), [5099,5098,21,27], [5099,22,21,27], [5099,5097,21,28]]
    wrong.each do |row|
      assign(cab_bind,:LINES,real_lines.merge(north:row))
      check(!cab.line(:north),"wrong cab descriptor passed")
    end
    assign(cab_bind,:LINES,{north:[31,32,8,7]})
    check(cab.line(:north)==[31,32,8,7],"legacy cab descriptor changed")
    assign(cab_bind,:LINES,real_lines)
    source=real_lines.fetch(:north).first
    fixture_stop=Event.new(2801,"KALOS_LUMIOSE_SOUTH_CAB",source,23,9)
    $game_map=Map.new(source,{2801=>fixture_stop})
    $game_player=Actor.new(fixture_stop)
    check(!cab.taxi(:north) && $player.money==2000,"blackout did not prevent charge")
    $grid=true
    $game_player.facing=fixture_stop.dup
    $confirm=true
    check(!cab.taxi(:north) && $player.money==2000,"wrong cab contact did not deny")
    $game_player.facing=fixture_stop
    $confirm=false
    check(!cab.taxi(:north) && $player.money==2000,"cancel charged passenger")
    $confirm=true
    $on_confirm=-> { assign(cab_bind,:LINES,real_lines.merge(north:[5099,5097,21,28])) }
    check(!cab.taxi(:north) && $player.money==2000,"stale edited cab descriptor permitted charge")
    assign(cab_bind,:LINES,real_lines)
    $on_confirm=-> { $grid=false }
    check(!cab.taxi(:north) && $player.money==2000,"blackout during consent permitted charge")
  end
end
puts "KALOS_K08_SOURCE_TRANSPORT_MAPID_OK fly=exact_2_and_real_clinics cab=exact_2 ledger=canonical gates_and_fare=preserved native_travel=not_run"
