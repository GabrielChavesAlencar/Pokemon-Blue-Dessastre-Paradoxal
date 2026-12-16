# Exercise progression and the two-stage battle adapter without loading or writing a save.
module PaldeaTreasureHunt
  module A
    STORE=:@blue_paldea_sv_opening_v1
    def self.current_state(g);g.instance_variable_get(STORE)||{};end
  end
  module F
    def self.owner?(map,event,id,label); map.events[id].equal?(event) && event.name==label;end
  end
  def self.briefed?(g);g.instance_variable_get(:@briefed);end
end
class Spriteset_Map;end
load ENV.fetch("MAPID_TITAN_TEST","Data/MapIDKlawf.rb")
K=PaldeaKlawfTrial
E=Struct.new(:name,:transparent,:through)
M=Struct.new(:map_id,:events)
def check(label,ok)
  raise label.to_s unless ok
  puts "OK #{label}"
end
[:Scarlet,:Violet].each do |edition|
  $PokemonGlobal=Object.new
  events={2=>E.new(K::LABELS[:cliff]),3=>E.new(K::LABELS[:chase])}
  map=M.new(8014,events)
  history=[]
  calls=->(step,outcome=1,variant=edition){
    id=step==:cliff ? 2 : 3
    K.on_step(global:$PokemonGlobal,map:map,id:id,event:events[id],step:step,
      battle:->(*args){history << args;outcome},reset:-> { history << :healed },
      feed:->(*){raise "No den in this build"},edition:variant)
  }
  check(:briefing,calls.call(:cliff)==:briefing_required)
  $PokemonGlobal.instance_variable_set(:@briefed,true)
  PaldeaKlawfOutdoors.update_map(map)
  check(:first_visible,!events[2].transparent && events[3].transparent)
  check(:wrong_phase,calls.call(:chase)==:earlier_phase_required)
  check(:no_edition,calls.call(:cliff,1,nil)==:wrong_edition)
  check(:loss,calls.call(:cliff,2)==:lost_retry && history.last==:healed)
  check(:no_advance,calls.call(:cliff,nil)==:unfinished && K.stage($PokemonGlobal).nil?)
  check(:first_win,calls.call(:cliff)==:pursuit)
  $PokemonGlobal=Marshal.load(Marshal.dump($PokemonGlobal))
  PaldeaKlawfOutdoors.update_map(map)
  check(:second_visible,events[2].transparent && !events[3].transparent)
  check(:no_replay,calls.call(:cliff)==:already_done)
  check(:second_loss,calls.call(:chase,2)==:lost_retry && K.stage($PokemonGlobal)==:pursuit)
  check(:second_win,calls.call(:chase)==:herba_room && history.last==[:chase,:KLAWF,:ARVEN])
  PaldeaKlawfOutdoors.update_map(map)
  check(:no_clones,events.values.all?(&:transparent) && calls.call(:chase)==:already_done)
  check(:no_early_dash,!K.dash_unlocked?($PokemonGlobal))
  if defined?(PaldeaKlawfDen)
    $game_map=map
    $game_player=Struct.new(:x,:y).new(42,13)
    events[4]=E.new(PaldeaKlawfDen::OWNER[:enter])
    events[5]=E.new(PaldeaKlawfDen::OWNER[:leave])
    events[6]=E.new(K::LABELS[:meal])
    check(:entry,PaldeaKlawfDen.guard?(4,events[4],:enter,42,13))
    check(:wrong_return,!PaldeaKlawfDen.guard?(5,events[5],:leave,86,18))
    $game_player.x,$game_player.y=86,18
    check(:return,PaldeaKlawfDen.guard?(5,events[5],:leave,86,18))
    meal=->(share){
      K.on_step(global:$PokemonGlobal,map:map,id:6,event:events[6],step: :meal,
        battle:->(*){raise "Meal started battle"},reset:-> {},edition:edition,
        feed:->(*args){history<<args;share})
    }
    check(:decline,meal.call(false)==:not_fed && !K.dash_unlocked?($PokemonGlobal))
    check(:meal,meal.call(true)==:dash_unlocked && K.dash_unlocked?($PokemonGlobal))
    dragon=edition==:Scarlet ? :KORAIDON : :MIRAIDON
    check(:companion,history.last==[dragon,:SWEET_HERBA_MYSTICA])
    $PokemonGlobal=Marshal.load(Marshal.dump($PokemonGlobal))
    check(:reward_once,meal.call(true)==:already_done && K.dash_unlocked?($PokemonGlobal))
  end
end
