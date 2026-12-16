# Test the installed callbacks against the real opening and Geeta receipt logic.
# Inputs (map pages, methods and pins) are extracted by cove.py.
module EventHandlers
  def self.add(event, key, callback); @callback=callback; end
  def self.enter; @callback.call(8012); end
end
module PaldeaOpeningStarter
  STORE=:@story
  def self.current_state(w); w.instance_variable_get(STORE) || {}; end
end
module PaldeaOpeningFarewell
  def self.owner?(map,event,id,label); map.events[id].equal?(event) && event && event.name==label; end
end
module PaldeaOpeningCapture
  def self.finished?(world); PaldeaOpeningStarter.current_state(world)[:tutorial]; end
end
module PaldeaTreasureHunt
  A=PaldeaOpeningStarter
  F=PaldeaOpeningFarewell
  def self.briefed?(w); A.current_state(w)[:briefed]; end
end
module PaldeaGymBattleKit; end
module PaldeaLeagueRosters; end
%w[PaldeaCortondoKaty PaldeaArtazonBrassius PaldeaCascarrafaKofu PaldeaLevinciaIono PaldeaMedali PaldeaMontenevera PaldeaAlfornada PaldeaGlaseado].each do |key|
  owner=Object.const_set(key,Module.new)
  owner.define_singleton_method(:badge?) { |w| PaldeaOpeningStarter.current_state(w).fetch(:badges,[]).include?(key) }
end
module GameData
  module Species
    def self.exists?(s); [:KORAIDON,:MIRAIDON].include?(s); end
    def self.get(s); Struct.new(:name).new(s.to_s); end
  end
end
module BattleCreationHelperMethods
  def self.skip_battle?; false; end
end
Pokemon=Struct.new(:species,:level)
def pbBoxesFull?; $full; end
def pbConfirmMessage(msg); $consume.call if $consume; $accept; end
def pbMessage(*); end
def setBattleRule(*args); $rules<<args; end
module WildBattle
  def self.start_core(mon)
    $attempts<<mon
    $PokemonGlobal.instance_variable_set(:@story,PaldeaOpeningStarter.current_state($PokemonGlobal).merge(extra:42))
    $result
  end
end
# INJECT_RUNTIME
M=PaldeaCoveLegendaryPair
V=PaldeaOpeningCove
L=PaldeaVictoryRoad
Actor=Struct.new(:name,:x,:y)
Scene=Struct.new(:map_id,:events,:need_refresh)
Hero=Struct.new(:x,:y,:direction)
G=PaldeaOpeningStarter
$checks=0
def check(b, key)
  raise key unless b
  $checks+=1
end
def store(rows); $PokemonGlobal.instance_variable_set(G::STORE,rows.freeze); end
def story; G.current_state($PokemonGlobal); end
def attempt; PaldeaOpeningCovePath.contact(6,$game_map.events[6]); end
def switches; %w[A B].map { |ch| !!$game_self_switches[[8028,6,ch]] }; end
V::VARIANTS.each do |edition,mount|
  opposite=mount==:KORAIDON ? :MIRAIDON : :KORAIDON
  $PokemonGlobal=Object.new
  $game_player=Hero.new(11,58,6)
  $game_map=Scene.new(8028,{6=>Actor.new(V::NAME,12,58),3=>Actor.new(PaldeaOpeningCovePath::DESCENT,19,46)},false)
  $game_self_switches={}
  $player=Struct.new(:party).new([Struct.new(:able?).new(true)])
  $game_temp=Struct.new(:battle_rules).new({})
  $accept=true
  $full=false
  $consume=nil
  $attempts=[]
  $rules=[]
  $result=4
  store({tutorial:true})
  check(PaldeaOpeningCovePath.bind_edition($PokemonGlobal,edition,->(s){s==mount}),"edition")
  check(!PaldeaOpeningCovePath.bind_edition($PokemonGlobal,(edition=="scarlet" ? "violet" : "scarlet"),->(s){true}),"switch")
  check(PaldeaOpeningCovePath.descend?(3,$game_map.events[3]),"first descent")
  check(switches==[mount==:KORAIDON,mount==:MIRAIDON],"first sprite")
  base=story.merge(V::ACTOR=>mount.to_s,V::FED=>true,briefed:true,ride:[:swim,:dash],other_league:true,kitakami:true)
  store(base)
  check(attempt==:unavailable && switches==[false,false],"early encounter")
  win=base.merge(L::KEY=>6,L::LEAGUE_CLEAR=>true,badges:L::GYMS.values.map { |x| x[3].name })
  L::ORDER.first(5).each { |x| win[L.payout_key(x)]=true }
  [win.merge(L::KEY=>5),win.merge(L::LEAGUE_CLEAR=>false),win.merge(briefed:false),
   win.merge(V::ACTOR=>opposite.to_s),win.merge(:badges=>win[:badges].drop(1)),
   win.merge(M::CAPTURE=>nil),win.merge(V::FED=>false)].each do |broken|
    store(broken)
    check(M.available($PokemonGlobal).nil?,"wrong progression")
  end
  M::WINS.each do |key|
    store(win.reject { |k,_| k==key })
    check(attempt==:unavailable,"missing win")
  end
  store(win.reject { |k,_| k==L::LEAGUE_CLEAR })
  check(M.available($PokemonGlobal)==opposite,"verified legacy")
  store(win)
  EventHandlers.enter
  check(switches==[opposite==:KORAIDON,opposite==:MIRAIDON],"second sprite")
  check(PaldeaOpeningCovePath.descend?(3,$game_map.events[3]),"return on foot")
  check(switches==[opposite==:KORAIDON,opposite==:MIRAIDON],"retain after descent")
  $game_player.x=10
  check(attempt==:wrong_anchor,"position")
  $game_player.x=11
  $game_player.direction=8
  check(attempt==:wrong_anchor,"direction")
  $game_player.direction=6
  $consume=-> { $game_map.map_id=8000 }
  check(attempt==:state_changed,"map changed during prompt")
  $game_map.map_id=8028
  $consume=-> { check(attempt==:busy,"nested invocation") }
  $accept=false
  check(attempt==:declined,"decline")
  $consume=nil
  $accept=true
  $full=true
  check(attempt==:declined && $attempts.empty?,"storage full")
  $full=false
  [1,2,3,5].each do |outcome|
    $result=outcome
    check(attempt==:retry && !story.key?(M::CAPTURE),"no capture")
  end
  $result=4
  check(attempt==:caught && story[M::CAPTURE]==opposite.to_s,"native catch")
  check($attempts.length==5 && $attempts.all? { |m| m.species==opposite && m.level==72 },"opponent")
  check(story==win.merge(extra:42,M::CAPTURE=>opposite.to_s),"preserve world")
  $PokemonGlobal=Marshal.load(Marshal.dump($PokemonGlobal))
  EventHandlers.enter
  check(attempt==:unavailable && $attempts.length==5 && switches==[false,false],"unique across reload")
  check(V.companion($PokemonGlobal)==mount && story[:ride]==[:swim,:dash],"mount")
end
puts "COVE_PAIR_OK #{$checks}"
