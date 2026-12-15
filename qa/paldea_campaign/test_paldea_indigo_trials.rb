# This separate fixture loads the real trial contracts instead of the League stub.
require "ostruct"
require "minitest/autorun"
module PaldeaBlueberryCampus
  STATE=:campus
  module A
    STORE=:@story
    def self.current_state(g); g.instance_variable_get(STORE); end
  end
  module F
    def self.owner?(map,event,i,label); map.events[i].equal?(event) && event.id==i && event.name==label; end
  end
  def self.open?(g,b); g.member && b==:card; end
  def self.state(g); A.current_state(g).fetch(STATE); end
end
require_relative "paldea_blueberry_elite_roster"
require_relative "paldea_blueberry_elite_league"
require_relative "paldea_blueberry_elite_trials"
require_relative "paldea_blueberry_walk_bbq"
T=PaldeaBlueberryEliteTrials
W=PaldeaBlueberryWalkBBQ
BLUE_PALDEA_BB_TRIALS={
  [:bbq,:walk]=>[8086,[0,0],"walk"],[:crispin,:sandwich]=>[8082,[0,0],"sandwich"],
  [:amarys,:flight_start]=>[8084,[0,0],"start"],
  [:amarys,:first]=>[8084,[0,0],"first"],[:amarys,:second]=>[8084,[0,0],"second"],
  [:amarys,:finish]=>[8084,[0,0],"finish"]
}
T::TRIALS.each { |k,m| BLUE_PALDEA_BB_TRIALS[[k,:reception]]=[m,[0,0],"reception"] }
T::TRADES.each_key { |k| BLUE_PALDEA_BB_TRIALS[[:crispin,k]]=[8082,[0,0],k.to_s] }
T::STUDENTS.each { |k| BLUE_PALDEA_BB_TRIALS[[:drayton,k]]=[8085,[0,0],k.to_s] }

class TestBBTrials < Minitest::Test
  def setup
    @g=OpenStruct.new(member:true)
    @g.instance_variable_set(:@story,{campus:{step: :member,bp:100}.freeze,base_flag:true}.freeze)
    @yes=->(*_) {true}
  end
  def ctx(key)
    m,_,label=BLUE_PALDEA_BB_TRIALS.fetch(key)
    e=OpenStruct.new(id:3,name:label)
    {global:@g,bag: :card,map:OpenStruct.new(map_id:m,events:{3=>e}),event:e,id:3,
     hero:OpenStruct.new(x:0,y:0),still_here:-> {true}}
  end
  def test_trade_chain_and_bp_not_granted_for_losing
    assert_equal :locked,T.trade(:potato_battle,ctx([:crispin,:potato_battle]),perform:@yes)
    assert_equal :enrolled,T.enrol(:crispin,ctx([:crispin,:reception]),confirm:@yes)
    assert_equal :already_paid,T.enrol(:crispin,ctx([:crispin,:reception]),confirm:@yes)
    assert_equal 50,T::C.state(@g)[:bp]
    assert_equal :insufficient,T.trade(:egg_trade,ctx([:crispin,:egg_trade]),perform:@yes)
    assert_equal :unfinished,T.trade(:potato_battle,ctx([:crispin,:potato_battle]),perform:->(*_) {2})
    T::TRADES.each do |k,(_,__,win)|
      assert_equal :exchanged,T.trade(k,ctx([:crispin,k]),perform:->(*_) {win ? 1 : true})
    end
    assert_equal :not_spicy,T.sandwich(ctx([:crispin,:sandwich]),assemble:->(_) {{chorizo:1}})
    refute T.cleared?(:crispin,@g,:card)
    assert_equal :cleared,T.sandwich(ctx([:crispin,:sandwich]),assemble:->(_) {T::RECIPE})
    assert T.cleared?(:crispin,@g,:card)
    assert_equal 50,T::C.state(@g)[:bp]
  end
  def test_flight_requires_order_time_and_mount
    assert_equal :enrolled,T.enrol(:amarys,ctx([:amarys,:reception]),confirm:@yes)
    t=0
    spec={clock:-> {t},mounted:@yes,course:{hoops:[:first,:second],seconds:90,finish: :finish}}
    go=-> (x) { T.fly_through(ctx([:amarys,x]),x,mounted:@yes,observed:@yes) }
    assert_equal :started,T.begin_flight(ctx([:amarys,:flight_start]),**spec)
    assert_equal :out_of_order,go.call(:finish)
    assert_equal :out_of_order,go.call(:second)
    assert_equal :next,go.call(:first)
    t=91
    assert_equal :reset,go.call(:second)
    refute T.cleared?(:amarys,@g,:card)
    assert_equal :started,T.begin_flight(ctx([:amarys,:flight_start]),**spec)
    assert_equal :next,go.call(:first)
    assert_equal :next,go.call(:second)
    assert_equal :cleared,go.call(:finish)
    assert T.cleared?(:amarys,@g,:card)
  end
  def test_school_duels_require_own_terarium_party_and_true_victory
    assert_equal :enrolled,T.enrol(:drayton,ctx([:drayton,:reception]),confirm:@yes)
    assert_equal 100,T::C.state(@g)[:bp]
    p=OpenStruct.new(party:[OpenStruct.new(able?:true),OpenStruct.new(able?:true)])
    duel=-> (who,code,origin) { T.school_duel(who,ctx([:drayton,who]),player:p,caught_here:origin,battle:->(*_) {code}) }
    assert_equal :need_terarium_team,duel.call(:ray,1,->(_) {false})
    assert_equal :lost,duel.call(:ray,2,@yes)
    refute T.cleared?(:drayton,@g,:card)
    assert_equal :won,duel.call(:ray,1,@yes)
    assert_equal :already,duel.call(:ray,1,@yes)
    assert_equal :won,duel.call(:winter,1,@yes)
    assert_equal :cleared,duel.call(:craig,1,@yes)
    assert T.cleared?(:drayton,@g,:card)
  end
  def test_walk_earnings_require_500_certified_steps
    c=ctx([:bbq,:walk])
    assert_equal :started,W.start(c,confirm:@yes)
    assert_equal :active,W.start(c,confirm:@yes)
    a=[8083,1,1]
    b=[8083,2,1]
    fake=[8083,5,1]
    cells={8083=>[[1,1],[2,1]]}
    move=->(o,n,normal) {W.witness(@g,:card,o,n,cells:cells,normal_step:normal)}
    assert_equal :ignored,move.call(a,b,false)
    assert_equal :ignored,move.call(a,fake,true)
    assert_equal :counted,move.call(a,b,true)
    assert_equal :ignored,move.call(a,b,true)
    498.times { |i| assert_equal :counted, i.even? ? move.call(b,a,true) : move.call(a,b,true) }
    assert_equal 100,T::C.state(@g)[:bp]
    assert_equal :paid,move.call(b,a,true)
    assert_equal 120,T::C.state(@g)[:bp]
    assert_equal :ignored,move.call(a,b,true)
    assert T::A.current_state(@g)[:base_flag]
  end
end
