module PaldeaTreasureHunt
  module A
    STORE=:@story
    def self.current_state(world); world.instance_variable_get(STORE) || {}; end
  end
  def self.briefed?(world); A.current_state(world)[:briefed]; end
end
module EventHandlers
  def self.add(*args); end
end
# Story contract only. No map, runtime event or saved progress is written here.
module PaldeaAreaZeroStoryGate
  H=PaldeaTreasureHunt
  A=H::A
  ARCS={
    victory_road:"paldea.story.victory.nemona_final.v1",
    path_of_legends:"paldea.story.legends.arven_final.v1",
    starfall_street:"paldea.story.starfall.penny_final.v1",
  }.freeze
  STATIONS=(1..4).map { |n| "paldea.story.area_zero.station_#{n}.v1".freeze }.freeze
  AI_CLEARED="paldea.story.area_zero.professor_won.v1".freeze
  PROTOCOL_CLEARED="paldea.story.area_zero.protocol_won.v1".freeze
  TEAM={
    Scarlet:{professor: :SADA,guardian: :KORAIDON}.freeze,
    Violet:{professor: :TURO,guardian: :MIRAIDON}.freeze,
  }.freeze

  def self.available?(global)
    H.briefed?(global) && ARCS.values.all? { |k| A.current_state(global)[k]==true }
  end

  def self.station_allowed?(global,n)
    return false unless available?(global) && n.is_a?(Integer) && n.between?(1,4)
    state=A.current_state(global)
    STATIONS.first(n-1).all? { |key| state[key]==true }
  end

  def self.lab_allowed?(global)
    available?(global) && STATIONS.all? { |k| A.current_state(global)[k]==true }
  end

  def self.guardian_allowed?(global,edition)
    expected=TEAM[edition]
    !!(expected && lab_allowed?(global) &&
       A.current_state(global)[AI_CLEARED]==expected[:professor])
  end

  def self.credits_allowed?(global,edition)
    guardian_allowed?(global,edition) &&
      A.current_state(global)[PROTOCOL_CLEARED]==TEAM.fetch(edition)[:guardian]
  end
end


# INSERT Data/MapIDZero.rb
G=PaldeaAreaZeroStoryGate
Z=PaldeaAreaZeroPhysical
F=PaldeaAreaZeroFinale
R=PaldeaAreaZeroReturn
Actor=Struct.new(:name,:x,:y)
Zone=Struct.new(:map_id,:events)
Bridge=Struct.new(:outcome) do
  def professor(edition,team)
    raise unless team.map(&:first)==F::EDITIONS.fetch(edition)[:team] && team.map{|r| r[1]}==[66]*5+[67]
    outcome
  end
  def protocol(edition,species,ability,level,ally)
    raise unless species==G::TEAM.fetch(edition)[:guardian] && level==72 && ally==68 &&
      ability==F::EDITIONS.fetch(edition)[:ability]
    outcome
  end
end
$checks=0
def eq(want,got)
  raise "#{caller.first}: expected #{want.inspect} got #{got.inspect}" unless want==got
  $checks+=1
end
[:Scarlet,:Violet].each do |edition|
  world=Object.new
  state={briefed:true,old:true}
  world.instance_variable_set(:@story,state)
  bindings=Z.instance_variable_get(:@bindings)
  G::ARCS.values.each do |key|
    eq(false, Z.allowed?(:entry,bindings[:entry],world))
    eq(true, Z.allowed?(:gate_exit,bindings[:gate_exit],world))
    state[key]=true
  end
  eq(true,Z.allowed?(:entry,bindings[:entry],world))
  panel=lambda do |n|
    key=:"station_#{n}_terminal"
    mid,id,label,x,y=bindings.fetch(key)
    actor=Actor.new(label,x,y)
    map=Zone.new(mid,{id=>actor})
    eq(:wrong_panel,Z.record_station(key,id,actor.dup,map,actor,world))
    Z.record_station(key,id,actor,map,Actor.new(nil,x,y-1),world)
  end
  (1..4).each do |n|
    eq(false,G.lab_allowed?(world))
    eq(:locked,panel.call(n+1)) if n<4
    eq(:recorded,panel.call(n))
    eq(:already_recorded,panel.call(n))
  end
  eq(true,G.lab_allowed?(world))
  lab=Zone.new(8056,{})
  bridge=Bridge.new(:lost)
  action=lambda do |role|
    id,name,x,y=F.instance_variable_get(:@actors).fetch(role)
    actor=lab.events[id]=Actor.new(name,x,y)
    F.activate(world:world,role:role,id:id,event:actor,subject:lab,player:Actor.new(nil,x-1,y),
               edition:edition,bridge:bridge)
  end
  eq(:locked,action.call(:protocol))
  eq(:retry,action.call(:professor))
  eq(:locked,action.call(:farewell))
  bridge.outcome=:won
  eq(:professor_won,action.call(:professor))
  eq(:already_won,action.call(:professor))
  bridge.outcome=:lost
  eq(:retry,action.call(:protocol))
  eq(:locked,action.call(:farewell))
  bridge.outcome=:won
  eq(:protocol_won,action.call(:protocol))
  eq(:already_won,action.call(:protocol))
  eq(:outro_ready,action.call(:farewell))
  eq(false,G.credits_allowed?(world,edition==:Scarlet ? :Violet : :Scarlet))
  home=Actor.new("Paldea: The Way Home arrival [QA]",49,70)
  args={world:world,id:18,event:home,map:Zone.new(8002,{18=>home}),player:Actor.new(nil,49,69),
        edition:edition,roll_credits:->(_){:retry}}
  eq(:locked,R.finish(**args))
  eq(:ready,R.begin_return(world:world,id:6,event:lab.events[6],lab:lab,player:Actor.new(nil,65,22),edition:edition))
  eq(:wrong_arrival,R.finish(**args.merge(event:home.dup)))
  eq(:retry,R.finish(**args))
  eq(nil,G::A.current_state(world)[F::ENDING])
  eq(:ended,R.finish(**args.merge(roll_credits:->(e){ eq(edition,e); :complete })))
  eq(:ended,R.finish(**args.merge(roll_credits:->(_){ raise "Repeated credits" })))
  eq(nil,G::A.current_state(world)[R::PENDING])
  eq(true,G::A.current_state(world)[:old])
end
puts "ZERO_RULES_OK #{$checks}"
