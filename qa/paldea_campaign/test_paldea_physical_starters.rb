require_relative "test_paldea_opening_starter"
class PhysicalStarterTest < StarterTest
  def test_wrong_actor_cannot_award_another_species
    introduce
    e=Actor.new(A::ACTORS[1])
    @map.events[3]=e
    common={global:@world,player:@player,map:@map,event_id:3,event:e,kind: :physical,
            build: ->(s,l,_) { Pokemon.new(s,l) }}
    assert_equal :wrong_owner,A.select(**common,index:2)
    assert_empty @player.party
    assert_equal :granted,A.select(**common,index:1)
    assert_equal [:FUECOCO], @player.party.map(&:species)
  end
end
