require_relative "../scripts/regions/GalarRoute6Story"
m=BlueGalarRoute6Story
P=Struct.new(:id)
$PokemonGlobal=Object.new
$player=P.new(4)
starter=9
vault=false
verified=true
who=-> {[$PokemonGlobal,$player,$player.id,starter]}
s=m.bind(owner:who,vault_done:->(_){vault},verify:->(_,p,_){verified&&p[:map]==7016})
def ck(v);raise "Route 6 story accepted an invalid state" unless v;end
battle=->(k,n=1){ {map:7016,owner:4,starter:9,kind: :native_trainer_win,result:n,roster:m::TEAMS[k]}.freeze }
talk={map:7016,owner:4,starter:9,kind: :native_dialogue,complete:true}.freeze
ck(!s.allow_entry?&&!s.record!(:yell_one,battle.call(:yell_one)))
vault=true
ck(s.allow_entry?&&!s.record!(:opal,talk)&&!s.record!(:yell_two,battle.call(:yell_two)))
ck(!s.record!(:yell_one,battle.call(:yell_one,2)))
verified=false
ck(!s.record!(:yell_one,battle.call(:yell_one)))
verified=true
ck(s.record!(:yell_one,battle.call(:yell_one))&&!s.road_open?)
$PokemonGlobal=Marshal.load(Marshal.dump($PokemonGlobal))
ck(s.record!(:yell_two,battle.call(:yell_two))&&!s.record!(:opal,talk)&&s.record!(:hop,talk))
ck(!s.road_open?&&s.record!(:opal,talk)&&s.road_open?)
starter=7
ck(!s.road_open?)
[:sword,:shield].each do |edition|
  [:hidden,:visible].each do |method|
    track=m.land(edition,method)
    ck(track[:rows].sum{|x|x[2]}==100)
  end
end
ck(m.land(:sword,:hidden)[:rows].assoc(:DURANT).last==20)
ck(m.land(:shield,:visible)[:rows].assoc(:AXEW).last==1)
ck(m.land(:sword,:visible)[:rows].assoc(:YAMASK)[1]==1)
ck(m.land(:sword,:fishing).nil?)
puts "MAPID_GALAR_G04_ROUTE6_STORY_SOURCE_OK ordered=4 land_methods=2 native=false"
