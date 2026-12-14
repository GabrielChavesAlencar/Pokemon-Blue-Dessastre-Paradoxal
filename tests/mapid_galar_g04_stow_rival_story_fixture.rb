require_relative "../scripts/regions/GalarStowRivalStory"
M=BlueGalarStowRivalStory
def ck(v);raise "Stow rival sequence invalid" unless v;end
player_type=Struct.new(:id)
[:sword,:shield].each do |edition|
  M::COUNTER.each do |starter,foe|
    road=false
    $PokemonGlobal=Object.new
    $player=player_type.new(6)
    own=-> {[$PokemonGlobal,$player,$player.id,14,starter,edition]}
    s=M.bind(owner:own,route6_done:->(_){road},verify:->(_,p,_){p[:confirmed]==true})
    team=M.party(starter)
    ck(team.size==4&&team.last==[foe,0,33,0]&&team.first[0]==:CRAMORANT)
    b={owner:6,starter:14,kind: :native_trainer_win,result:1,team:team,confirmed:true}
    card={owner:6,starter:14,kind: :native_dialogue,complete:true,card:M::CARD[edition],confirmed:true}
    ck(!s.challenge_open?&&!s.win!(b))
    road=true
    ck(s.challenge_open?&&!s.opal_card!(card)&&!s.win!(b.merge(result:2)))
    ck(!s.win!(b.merge(team:team.take(3)))&&s.win!(b)&&!s.challenge_open?&&!s.gym_open?)
    $PokemonGlobal=Marshal.load(Marshal.dump($PokemonGlobal))
    ck(!s.opal_card!(card.merge(card:edition==:sword ? :ALLISTER : :BEA)))
    ck(s.opal_card!(card)&&s.gym_open?&&!s.opal_card!(card))
    $player=player_type.new(88)
    ck(!s.gym_open?)
  end
end
puts "MAPID_GALAR_G04_STOW_RIVAL_STORY_SOURCE_OK editions=2 starter_variants=3 native=false"
