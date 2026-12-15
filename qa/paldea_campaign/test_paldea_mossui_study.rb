require "minitest/autorun"

module PaldeaTreasureHunt
  module A
    STORE=:@ledger
    def self.current_state(global); global.instance_variable_get(STORE) || {}; end
  end
  module F
    def self.owner?(map,event,id,label)
      event && map.events[id].equal?(event) && event.name==label
    end
  end
  def self.announced?(global); A.current_state(global)[:announced]==true; end
end

require_relative "paldea_expansion_gate"
require_relative "paldea_kitakami_visit"
require_relative "paldea_mossui_opening"
require_relative "paldea_mossui_runtime"
require_relative "paldea_mossui_study"

class MossuiStudyTest < Minitest::Test
  S=PaldeaMossuiStudy
  G=PaldeaExpansionGate
  V=PaldeaKitakamiVisit
  M=PaldeaMossuiOpening
  Map=Struct.new(:map_id,:events)
  Position=Struct.new(:x,:y)
  Event=Struct.new(:name)
  Party=Struct.new(:party,:healed) do
    def heal_party; self.healed+=1; end
  end
  Bag=Struct.new(:items,:space,:writes) do
    def has?(item); items.include?(item); end
    def add(item)
      return false unless space
      self.writes+=1
      items<<item
      true
    end
  end

  def setup
    @save=Object.new
    @ledger={announced:true,V::STATE=>:sent_to_mossui,M::STATE=>:lost,unrelated:42}.freeze
    @save.instance_variable_set(S::A::STORE,@ledger)
    @event=Event.new(S::R::DOORS.fetch(:caretaker).last)
    @map=Map.new(M::MAP,{7=>@event})
    @pos=Position.new(44,10)
    @party=Party.new([Object.new],0)
    @bag=Bag.new([],true,0)
  end

  def step(**kwargs)
    default={global:@save,map:@map,event:@event,id:7,character:@pos,healer:@party,bag:@bag,
             present:->(_) { true },still_here:-> { true },item_available:-> { true }}
    S.progress(**default.merge(kwargs))
  end

  def go(which,accept=true,available=true)
    where=which==:road ? :invitation : :briefing
    mid,label,stance=V::LOCATIONS.fetch(where)
    event=Event.new(label)
    S.confirm_transfer(which,global:@save,map:Map.new(mid,{9=>event}),event:event,id:9,
      player:Position.new(*stance),bag:@bag,choose:->(line) {
        assert_equal which==:road ? S::REVISIT : S::BACK,line
        accept
      },still_here:-> { available })
  end

  def test_exact_caretaker_and_carmine_required
    assert_equal :wrong_owner,step(id:8)
    assert_equal :wrong_owner,step(character:Position.new(44,11))
    assert_equal :wrong_owner,step(event:Event.new(@event.name))
    assert_equal :wrong_owner,step(still_here:-> { false })
    @save.instance_variable_set(S::A::STORE,@ledger.merge(M::STATE=>nil).freeze)
    assert_equal :locked,step
    assert_nil S.phase(@save)
    refute go(:home)
    assert_equal 0,@bag.writes
  end

  def test_rest_and_accessory_once_fail_closed_and_save
    assert_equal :checked_in,step
    assert_equal :declined,step(present:->(_) { false })
    assert_equal :checked_in,S.phase(@save)
    assert_equal 0,@party.healed
    assert_equal :party_unavailable,step(healer:Party.new([],0))
    refute go(:home)
    assert_equal :rested,step
    assert_equal 1,@party.healed
    assert_equal :bag_unavailable,step(item_available:-> { false })
    @bag.space=false
    assert_equal :bag_unavailable,step
    assert_equal :rested,S.phase(@save)
    assert_equal 0,@bag.writes
    @bag.space=true
    assert_equal :briefed,step
    assert @bag.has?(S::ITEM)
    @save,@bag=Marshal.load(Marshal.dump([@save,@bag]))
    assert_equal :complete,step
    assert_equal 1,@bag.writes
    assert_equal 42,S::A.current_state(@save)[:unrelated]
    assert_equal :lost,M.outcome(@save)
    assert go(:home)
    assert go(:road)
    refute go(:road,false)
    refute go(:home,true,false)
    refute G.kitakami_ending?(@save)
    refute G.blueberry_story?(@save)
  end

  def test_interrupted_scene_does_not_grant_the_item
    step
    step
    marker=S::A.current_state(@save).merge(unrelated:43).freeze
    assert_equal :wrong_owner,step(present:->(_) { @save.instance_variable_set(S::A::STORE,marker); true })
    assert_equal :rested,S.phase(@save)
    assert_equal 43,S::A.current_state(@save)[:unrelated]
    refute @bag.has?(S::ITEM)
  end
end
