# frozen_string_literal: true
require "digest"
require "json"
require "minitest/autorun"
require "tmpdir"

module BlueRegionData
  REGISTRY={"regions"=>{"KANTO"=>{},"HOENN"=>{}}.freeze}.freeze
end
module BlueRegions
  def self.snapshot; $PokemonGlobal.region; end
end
module BlueRegionalPolicy
  def self.field_result(*); $field_result; end
  def self.with_field(_); yield; end
end

def pbCanFly?(*); $native_destination_possible; end

def pbFlyToNewLocation(*)
  $transfers << $game_temp.fly_destination.dup
  $game_temp.fly_destination=nil
  yield if block_given?
  true
end

class PokemonRegionMap_Scene
  def pbGetHealingSpot(_x,_y); @point; end
  def pbMapScene; pbGetHealingSpot(0,0); end
  def initialize(point); @point=point; end
end
module HiddenMoveHandlers
  def self.triggerUseMove(move,*)
    pbFlyToNewLocation if move==:FLY
    true
  end
end
module Game
  def self.load(_); :vanilla_continue; end
  def self.start_new; :vanilla_start; end
end
require_relative "RegionalFly"

class RegionalFlyTest < Minitest::Test
  F=BlueMapIDLocalFly
  CELL_K=[372,4,5].freeze
  CELL_H=[2001,8,8].freeze
  POS=Struct.new(:map_id)
  TEMP=Struct.new(:fly_destination)
  GLOBAL=Struct.new(:region,:visitedMaps)
  def self.manifest
    {owners:[[372,"KANTO"],[369,"KANTO"],[2001,"HOENN"],[2004,"HOENN"]],
     spots:[["KANTO",CELL_K],["HOENN",CELL_H]]}
  end
  Crypto=Object.new
  def Crypto.sha256(bytes); Digest::SHA256.hexdigest(bytes); end
  Dir.mktmpdir do |dir|
    f=File.join(dir,"maps.json")
    File.binwrite(f,JSON.generate(manifest))
    abort "Accepted wrong manifest seal" if F.install!(f,"a"*64,Crypto)
    abort "Fly fixture install failed" unless F.install!(f,Digest::SHA256.file(f).hexdigest,Crypto)
  end
  def setup
    $game_temp=TEMP.new(nil)
    $PokemonGlobal=GLOBAL.new({"current"=>"KANTO","travel_history"=>[]},{372=>true,2001=>true})
    $game_map=POS.new(369)
    $transfers=[]
    $field_result=:allowed
    $native_destination_possible=true
    F.invalidate
  end
  def selected(point)
    $game_temp.fly_destination=PokemonRegionMap_Scene.new(point).pbMapScene
  end
  def test_cross_region_is_not_offered_and_forgery_never_transfers
    assert_nil PokemonRegionMap_Scene.new(CELL_H).pbGetHealingSpot(0,0)
    assert_nil selected(CELL_H)
    $game_temp.fly_destination=CELL_H.dup
    snapshot=Marshal.dump([$PokemonGlobal,$game_map,$game_temp])
    refute HiddenMoveHandlers.triggerUseMove(:FLY,nil)
    refute HiddenMoveHandlers.triggerUseMove("FLY",nil)
    refute pbFlyToNewLocation(nil,"FLY")
    refute pbFlyToNewLocation
    assert_equal snapshot,Marshal.dump([$PokemonGlobal,$game_map,$game_temp])
    assert_empty $transfers
  end
  def test_same_region_visited_native_field_guards_and_one_time_accept
    assert_equal CELL_K,selected(CELL_K)
    $field_result=:badge
    refute pbFlyToNewLocation
    $field_result=:allowed
    $native_destination_possible=false
    refute pbFlyToNewLocation
    $native_destination_possible=true
    assert pbFlyToNewLocation
    assert_equal [CELL_K],$transfers
    $game_temp.fly_destination=CELL_K.dup
    refute pbFlyToNewLocation
  end
  def test_agent_changes_region_normally_and_does_not_reuse_old_queue
    selected(CELL_K)
    $PokemonGlobal.region["travel_history"] << ["KANTO","HOENN"]
    $PokemonGlobal.region["current"]="HOENN"
    $game_map.map_id=2004
    assert_equal "HOENN",F.current_region
    refute pbFlyToNewLocation
    assert_equal CELL_H,selected(CELL_H)
    assert pbFlyToNewLocation
    assert_equal [CELL_H],$transfers
  end
  def test_arm_adapter_requires_selection_and_old_history_is_not_reusable
    $game_temp.fly_destination=CELL_K.dup
    assert_equal CELL_K,F.visible(CELL_K)
    refute pbFlyToNewLocation
    assert_equal CELL_K,F.selection(CELL_K)
    assert F.permitted?($game_temp.fly_destination)
    $PokemonGlobal.region["travel_history"].concat([["KANTO","HOENN"],["HOENN","KANTO"]])
    refute pbFlyToNewLocation
    assert_empty $transfers
  end
  def test_unvisited_unlisted_fake_coordinate_and_atlas_spoof_fail
    assert_nil selected([372,99,99])
    $PokemonGlobal.visitedMaps[372]=false
    assert_nil selected(CELL_K)
    $PokemonGlobal.visitedMaps[372]=true
    $game_map.map_id=2004
    assert_nil F.current_region
    assert_nil selected(CELL_K)
  end
  def test_arm_native_renderer_preserves_4th_hint_but_ignores_it_for_ownership
    raw=[*CELL_K,19]
    assert_same raw,PokemonRegionMap_Scene.new(raw).pbGetHealingSpot(0,0)
    assert_nil PokemonRegionMap_Scene.new([*CELL_H,0]).pbGetHealingSpot(0,0)
    assert_nil PokemonRegionMap_Scene.new([*CELL_K,0,0]).pbGetHealingSpot(0,0)
    assert_nil F.selection(raw)
    assert_equal CELL_K,F.selection(raw.first(3))
  end
  def test_resume_same_region_same_map_rejects_stale_process_local_selection
    selected(CELL_K)
    assert_equal :vanilla_continue,Game.load({})
    refute pbFlyToNewLocation
    assert_empty $transfers
  end
  def test_compiler_manifest_rejects_ambiguous_owners_and_mismatched_spots
    rows=JSON.parse(JSON.generate(self.class.manifest))
    rows["owners"] << [372,"HOENN"]
    assert_raises(ArgumentError) { F::Authority.new(rows,BlueRegionData::REGISTRY["regions"]) }
    rows=JSON.parse(JSON.generate(self.class.manifest))
    rows["spots"] << ["HOENN",CELL_K]
    assert_raises(ArgumentError) { F::Authority.new(rows,BlueRegionData::REGISTRY["regions"]) }
  end
end
