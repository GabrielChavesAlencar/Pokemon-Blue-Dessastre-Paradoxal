# frozen_string_literal: true
require "minitest/autorun"
module PaldeaTreasureHunt
  module A
    STORE = :@quest
    def self.current_state(global)
      global.instance_variable_get(STORE) || {}
    end
  end
  def self.briefed?(global)
    A.current_state(global)[:brief] == true
  end
end
require_relative "paldea_area_zero_story_gate"
require_relative "paldea_area_zero_physical"
G = PaldeaAreaZeroStoryGate
Z = PaldeaAreaZeroPhysical
MapStub = Struct.new(:map_id,:events)
PointStub = Struct.new(:x,:y)
EventStub = Struct.new(:name,:x,:y)
BINDINGS = (Z::GATES.map { |k,m| [k,m,:portal,nil] } + (1..4).flat_map do |n|
  [["in#{n}".to_sym,8051,:station_in,n],
   ["out#{n}".to_sym,8051+n,:station_out,n],
   ["panel#{n}".to_sym,8051+n,:station_terminal,n]]
end).each_with_index.map do |(k,m,kind,n),i|
  [k,m,i+1,"Paldea: Area Zero #{k} [QA]",i+1,1,kind,n]
end
Z.bind!(BINDINGS)

class PhysicalStations < Minitest::Test
  def setup
    @global=Object.new
    @global.instance_variable_set(PaldeaTreasureHunt::A::STORE,{brief:true})
  end

  def fixture(key, x_delta = 1)
    _,m,id,name,x,y,=BINDINGS.find { |r| r[0]==key }
    ev=EventStub.new(name,x,y)
    [id,ev,MapStub.new(m,{id=>ev}),PointStub.new(x+x_delta,y)]
  end

  def record(key, distance = 1)
    Z.record_station(key,*fixture(key, distance),@global)
  end

  def open?(key)
    Z.allowed?(key,Z.owned(key,*fixture(key)),@global)
  end

  def prime
    @global.instance_variable_set(:@quest,G::ARCS.values.to_h { |key| [key,true] }.merge(brief:true))
  end

  def test_gate_checks_all_campaign_arcs_and_allows_exit
    refute open?(:entry)
    refute open?(:descent)
    refute open?(:lab_in)
    assert open?(:gate_exit)
    assert open?(:gate_out)
    assert open?(:lab_out)
    assert open?(:out1)
    assert_equal :locked, record(:panel1)
    prime
    assert open?(:entry)
    assert open?(:descent)
    refute open?(:lab_in)
    assert open?(:in1)
    refute open?(:in2)
  end

  def test_panels_are_local_ordered_and_idempotent
    prime
    assert_equal :wrong_panel, record(:panel1,3)
    assert_equal :locked, record(:panel2)
    assert_equal :wrong_panel, record(:in1)
    id,event,map,player=fixture(:panel1)
    assert_equal :wrong_panel, Z.record_station(:panel1,id,event.dup,map,player,@global)
    assert_equal :recorded, record(:panel1)
    assert_equal :already_recorded, record(:panel1)
    assert open?(:in2)
    assert_equal :recorded, record(:panel2)
    assert_equal :recorded, record(:panel3)
    refute open?(:lab_in)
    assert_equal :recorded, record(:panel4)
    assert open?(:lab_in)
    refute G.credits_allowed?(@global,:Scarlet)
    refute G.credits_allowed?(@global,:Violet)
  end
end
