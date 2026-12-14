require_relative "../scripts/regions/GalarFirstThreeGyms"
m=BlueGalarFirstThreeGyms
class StoryHero
  attr_reader :id
  def initialize
    @id=3
  end
end
$PokemonGlobal,$player=Object.new,StoryHero.new
owner=lambda{[$PokemonGlobal,$player,3,7]}
witness=Object.new
proof=lambda{|**row|{owner:3,starter:7,signed:witness}.merge(row)}
x=m.attach(owner:owner,prereq:lambda{|_,_|true},witness:lambda{|_,_,r,_|r[:signed].equal?(witness)})
def ck(b)
  raise "Galar early badge source fixture failed" unless b
end
def full_gym(x,m,gym,proof)
  ck(!x.observe(:badge,gym,proof.call(received:m::BADGES[gym])))
  ck(!x.observe(:battle,gym,proof.call(result:2,trainer:m::TRAINERS[gym],roster:m::TEAMS[gym])))
  ck(x.observe(:battle,gym,proof.call(result:1,trainer:m::TRAINERS[gym],roster:m::TEAMS[gym])))
  ck(!x.badge?(gym))
  ck(x.observe(:badge,gym,proof.call(received:m::BADGES[gym])))
  ck(x.badge?(gym))
  ck(!x.observe(:tm_reward,gym,proof.call(received: :TM10)))
  ck(x.observe(:tm_reward,gym,proof.call(received:m::REWARDS[gym])))
  ck(!x.observe(:tm_reward,gym,proof.call(received:m::REWARDS[gym])))
end
sheep=(1..20).to_a
ck(!x.observe(:mission,:nessa,proof.call(complete:true,lighthouse_contact:true,exact_circuit_solved:true)))
ck(!x.observe(:mission,:milo,proof.call(complete:true,passes:[sheep,sheep,sheep,(21..40).to_a])))
ck(x.observe(:mission,:milo,proof.call(complete:true,passes:[sheep,sheep.reverse,sheep,sheep])))
full_gym(x,m,:milo,proof)
ck(!x.observe(:mission,:nessa,proof.call(complete:true,lighthouse_contact:false,exact_circuit_solved:true)))
ck(x.observe(:mission,:nessa,proof.call(complete:true,lighthouse_contact:true,exact_circuit_solved:true)))
full_gym(x,m,:nessa,proof)
scores=[[:litwick,:LITWICK,:captured,1],[:vulpix,:VULPIX,:captured,2]]
ck(!x.observe(:mission,:kabu,proof.call(complete:true,captures_and_player_knockouts:scores+[[:sizzlipede,:SIZZLIPEDE,:npc_ko,3]])))
ck(!x.observe(:mission,:kabu,proof.call(complete:true,captures_and_player_knockouts:scores)))
five=[[:litwick,:LITWICK,:player_ko,1],[:vulpix,:VULPIX,:player_ko,2],[:litwick,:LITWICK,:player_ko,3],
      [:sizzlipede,:SIZZLIPEDE,:player_ko,4],[:litwick,:LITWICK,:player_ko,5]]
ck(!x.observe(:mission,:kabu,proof.call(complete:true,captures_and_player_knockouts:five[0...-1])))
ck(!x.observe(:mission,:kabu,proof.call(complete:true,captures_and_player_knockouts:five[0...-1]+[five[2]])))
ck(x.observe(:mission,:kabu,proof.call(complete:true,captures_and_player_knockouts:five)))
full_gym(x,m,:kabu,proof)
puts "MAPID_GALAR_G03_FIRST_THREE_BADGES_SOURCE_ONLY_OK native=false installer=false"
