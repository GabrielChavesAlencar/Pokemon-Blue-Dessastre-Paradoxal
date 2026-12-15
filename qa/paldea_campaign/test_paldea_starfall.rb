# frozen_string_literal: true
require "minitest/autorun"

module PaldeaTreasureHunt
  module A
    STORE=:@starfall_test
    def self.current_state(global); global.instance_variable_get(STORE) || {}; end
  end
  module F
    def self.owner?(map,event,id,expected)
      map.events[id].equal?(event) && event.name==expected
    end
  end
  def self.briefed?(global); A.current_state(global)[:briefing]==true; end
end
require_relative "paldea_area_zero_story_gate"
require_relative "paldea_starfall_battles"
require_relative "paldea_starfall"

ST=PaldeaStarfall
DataEvent=Struct.new(:name,:x,:y)
DataMap=Struct.new(:map_id,:events)
Position=Struct.new(:x,:y)
ENTRIES=ST::MAPS.flat_map do |crew,mid|
  [:guard,:bell,:boss].each_with_index.map do |role,i|
    [role,crew,(role==:guard ? ST::FRONTAGES.fetch(crew) : mid),1+i,[10+i,9],"Paldea: Starfall #{crew} #{role} [QA]"]
  end
end+[
  [:camp_door,:navi,8038,10,[12,12],"Paldea: Starfall navi camp_door [QA]"],
  [:camp_exit,:navi,8060,10,[9,10],"Paldea: Starfall navi camp_exit [QA]"]
]+ST::FINALE_MAP.each_with_index.map { |(role,mid),i| [role,nil,mid,1+i,[50+i,19],"Paldea: Starfall #{role} [QA]"] }
ST.bind!(ENTRIES)
State=Struct.new(:unused)
class GiftBag
  attr_reader :pockets
  def initialize
    @pockets=[Hash.new(0)]
    @space=true
  end
  attr_writer :space
  def can_add?(*); @space; end
  def quantity(item); @pockets[0][item]; end
  def add_all(item,n); @pockets[0][item]+=n; true; end
end

class StarfallTest < Minitest::Test
  def setup
    @global=State.new
    @global.instance_variable_set(PaldeaTreasureHunt::A::STORE,{briefing:true})
    @calls=[]
    @heals=[]
    @clock=-> { 100 }
    @battle=->(tag,party) { @calls << [tag,party.length]; 1 }
  end

  def scene(role,crew)
    _,_,map,id,(x,y),label=ENTRIES.find { |r| r[0,2]==[role,crew] }
    ev=DataEvent.new(label,x,y)
    {global:@global,map:DataMap.new(map,{id=>ev}),event:ev,id:id,player:Position.new(x+1,y)}
  end

  def encounter(role,crew=nil,**kw)
    ST.challenge(role,crew,**scene(role,crew).merge({subject:self,battle:@battle,clock:@clock,
      heal:->(subject){ @heals << subject },starter: :FUECOCO}.merge(kw)))
  end

  def close(role)
    ST.close_scene(role,**scene(role,nil),present:->(_) { true })
  end

  def mark
    PaldeaTreasureHunt::A.current_state(@global)
  end

  def test_no_out_of_order_replay_or_remote_event
    assert_equal :all_bases_required, encounter(:clavell)
    assert_equal :all_bases_required, close(:thanks)
    assert_equal :guard_required, encounter(:bell,:segin)
    assert_equal :wrong_owner, encounter(:guard,:segin,player:Position.new(11,11))
    assert_equal :wrong_owner, encounter(:guard,:segin,event:DataEvent.new("Impostor",10,9))
    assert_equal :won, encounter(:guard,:segin)
    assert_equal :already_won, encounter(:guard,:segin)
    assert_equal :barrage_required, encounter(:boss,:segin)
    refute mark.key?(ST::ENDING)
  end

  def test_round_trip_authenticates_guard_and_native_event
    door=scene(:camp_door,:navi)
    exit_event=scene(:camp_exit,:navi)
    refute ST.camp_transfer?(:camp_door,:navi,**door)
    assert ST.camp_transfer?(:camp_exit,:navi,**exit_event.merge(global:nil))
    assert_equal :won, encounter(:guard,:navi)
    assert ST.camp_transfer?(:camp_door,:navi,**door)
    refute ST.camp_transfer?(:camp_door,:navi,**door.merge(player:Position.new(18,16)))
    refute ST.camp_transfer?(:camp_door,:navi,**door.merge(event:DataEvent.new("Impostor",12,12)))
    refute mark[ST.key(:navi,:barrage)]
    refute mark[ST::ENDING]
  end

  def test_death_timeout_and_battle_abort_do_not_set_a_victory
    assert_equal :lost_retry, encounter(:guard,:segin,battle:->(*) { 2 })
    assert_equal [self], @heals
    assert_equal :unfinished, encounter(:guard,:segin,battle:->(*) { 0 })
    assert_equal :won, encounter(:guard,:segin)
    seconds=[0,1,2,600]
    assert_equal :time_over, encounter(:bell,:segin,clock:-> { seconds.shift || 600 })
    refute mark.key?(ST.key(:segin,:barrage))
    assert_equal :won, encounter(:bell,:segin)
    assert_equal 30,@calls.select { |t,_| t==:wave }.last(5).sum(&:last)
  end

  def test_five_real_fixture_boss_results_unlock_only_sequential_finale
    ST::MAPS.keys.reverse_each do |crew|
      [:guard,:bell,:boss].each { |r| assert_equal :won,encounter(r,crew) }
    end
    assert ST.ready_for_finale?(@global)
    assert_equal :clavell_required, encounter(:penny)
    assert_equal :won, encounter(:clavell)
    assert_equal :won, encounter(:penny)
    refute mark.key?(ST::ENDING)
    assert_equal :office_required, close(:thanks)
    assert_equal :recorded, close(:office)
    assert_equal :recorded, close(:thanks)
    assert_equal true,mark[PaldeaAreaZeroStoryGate::ARCS[:starfall_street]]
    assert_equal :already_seen, close(:thanks)
    refute PaldeaAreaZeroStoryGate.available?(@global)
    bag=GiftBag.new
    assert_equal :tm_unavailable,ST.reward(@global,bag,-> { false })
    bag.space=false
    assert_equal :bag_full,ST.reward(@global,bag,-> { true })
    bag.space=true
    assert_equal :granted,ST.reward(@global,bag,-> { true })
    assert_equal :already_received,ST.reward(@global,bag,-> { true })
    assert_equal 1,bag.quantity(:TM169)
  end

  def test_scoped_base_reward_and_edition_safe_tm
    row=Struct.new(:id,:field_use,:move)
    exact=row.new(:TM062,3,:FOULPLAY)
    wrong=row.new(:TM062,3,:BULLDOZE)
    alias_tm=row.new(:TM099,3,:FOULPLAY)
    tr=row.new(:TR900,4,:FOULPLAY)
    menu=Struct.new(:rows) do
      def each(&block); rows.each(&block); end
      def try_get(key); rows.find { |record| record.id==key }; end
    end
    assert_equal :TM062, ST.machine(menu.new([exact,alias_tm]),:TM062,:FOULPLAY)
    assert_equal :TM099, ST.machine(menu.new([wrong,alias_tm,tr]),:TM062,:FOULPLAY)
    assert_nil ST.machine(menu.new([wrong,tr]),:TM062,:FOULPLAY)
    assert_nil ST.machine(menu.new([wrong,alias_tm,row.new(:TM199,3,:FOULPLAY)]),:TM062,:FOULPLAY)
    bag=GiftBag.new
    assert_equal :unavailable, ST.reward(@global,bag,-> { true },crew: :segin,item: :TM099)
    [:guard,:bell,:boss].each { |r| assert_equal :won, encounter(r,:segin) }
    bag.space=false
    assert_equal :bag_full, ST.reward(@global,bag,-> { true },crew: :segin,item: :TM099)
    assert ST.visible?(:boss,:segin,@global)
    bag.space=true
    assert_equal :granted, ST.reward(@global,bag,-> { true },crew: :segin,item: :TM099)
    refute ST.visible?(:boss,:segin,@global)
    assert_equal :already_received, ST.reward(@global,bag,-> { true },crew: :segin,item: :TM099)
    assert_equal 1, bag.quantity(:TM099)
    assert_equal 0, bag.quantity(:TM062)
    refute mark[ST::ENDING]
  end

  def test_rosters_match_starter_advantages_and_temporary_type_identity
    decks=PaldeaStarfallBattles::CLAVELL
    assert_equal [:SKELEDIRGE,:QUAQUAVAL,:MEOWSCARADA],
      %i[SPRIGATITO FUECOCO QUAXLY].map { |id| decks[id].last.first }
    assert_equal :FAIRY,PaldeaStarfallBattles::PENNY.last[4]
    assert_equal 5,PaldeaStarfallBattles::BASES.values.map { |party| party.last[5] }.uniq.length
    enemy=String.new("Revavroom")
    unrelated=String.new("Revavroom")
    before=Marshal.dump(enemy)
    sh=PaldeaStarfallBattles
    sh.instance_variable_set(:@owned,[[enemy,:POISON,nil]])
    assert_equal :POISON,sh.active_type(enemy)
    assert_nil sh.active_type(unrelated)
    assert_equal before,Marshal.dump(enemy)
    sh.instance_variable_set(:@owned,nil)
    assert_nil sh.active_type(enemy)
  end
end
