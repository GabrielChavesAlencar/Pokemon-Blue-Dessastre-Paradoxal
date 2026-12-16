# Use the actual mounted event IDs and trigger coordinates.
art=PaldeaArtazonSunflora
town=load_data("Data/Map8004.rxdata")
town_map=MapStub.new(8004,town.width,town.height,town.events)
world=Object.new
challenge=->(step,result=1) {
 id=(step==:desk ? 2 : step+2)
 actor=town.events.fetch(id)
 hero=Struct.new(:x,:y,:direction).new(actor.x,actor.y+1,8)
 art.interact(world:world,map:town_map,event:actor,id:id,hero:hero,step:step,
   battle:-> {result},reset:-> {})
}
$announced=false
verify("Artazon before briefing",challenge.call(:desk)!=:registered && !art.state(world))
$announced=true
verify("Artazon desk",challenge.call(:desk)==:registered)
verify("Sunflora loss",challenge.call(3,2)==:lost_retry && art.state(world)[:found].empty?)
(1..10).each { |n| verify("Sunflora #{n}",challenge.call(n)==:found) }
verify("Require return",!art.complete?(world))
verify("Artazon complete",challenge.call(:desk)==:complete)
wallet=Struct.new(:money).new(0)
trial_bag=Struct.new(:pockets) do
 def can_add?(*);true;end
 def quantity(k);pockets[0].fetch(k,0);end
 def add_all(k,n);pockets[0][k]=quantity(k)+n;true;end
end.new([{}])
gym=PaldeaArtazonBrassius
go=->(outcome) {
 gym.challenge(global:world,map:town_map,event:town.events[14],id:14,player:wallet,
   hero:Struct.new(:x,:y,:direction).new(33,35,8),bag:trial_bag,
   battle:->(team){raise "Brassius" unless team.last.values_at(0,1,5)==[:SUDOWOODO,17,:GRASS];outcome},
   heal:->(*){},compatible:-> {true})
}
verify("Brassius retry",go.call(2)==:lost_retry && !gym.badge?(world))
verify("Brassius TM020",go.call(1)==:tm_granted && gym.badge?(world))
world=Marshal.load(Marshal.dump(world))
verify("Brassius reload",go.call(1)==:already_claimed && wallet.money==3060 && trial_bag.quantity(gym::ITEM)==1)
