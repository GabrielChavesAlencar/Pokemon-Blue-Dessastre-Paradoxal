require_relative "test_paldea_artazon_sunflora"
require_relative "paldea_artazon_brassius"

class TestArtazonBrassius < TestArtazonSunflora
  B=PaldeaArtazonBrassius
  Money=Struct.new(:money,:healed)
  Bag=Struct.new(:pockets,:space) do
    def can_add?(*); space; end
    def quantity(key); pockets.first.fetch(key,0); end
    def add_all(key,n); pockets.first[key]=quantity(key)+n; true; end
  end

  def test_battle_and_tm_require_the_return_to_the_desk
    boss=Actor.new(B::NAME,*B::ACTOR)
    map=Map.new(B::MAP,{2=>boss})
    hero=Hero.new(*B::STAND,8)
    player=Money.new(25,0)
    bag=Bag.new([{}],false)
    invocations=[]
    match=lambda { |outcome| B.challenge(global:@world,map:map,event:boss,id:2,player:player,hero:hero,bag:bag,
      battle:->(team) { invocations<<team; outcome },heal:->(p) { p.healed+=1 },compatible:-> { true }) }
    assert_equal :trial_required,match.call(1)
    assert_equal :registered,call(:desk)
    (1..10).each { |n| assert_equal :found,call(n) }
    assert_equal :trial_required,match.call(1)
    assert_empty invocations
    assert_equal :complete,call(:desk)
    assert_equal :lost_retry,match.call(2)
    assert_equal 1,player.healed
    assert_equal 25,player.money
    assert_equal :tm_pending,match.call(1)
    assert_equal 3085,player.money
    assert B.badge?(@world)
    @world=Marshal.load(Marshal.dump(@world))
    bag.space=true
    assert_equal :tm_granted,match.call(1)
    assert_equal :already_claimed,match.call(1)
    assert_equal 1,bag.quantity(B::ITEM)
    assert_equal 2,invocations.length
    assert_equal [[:PETILIL,16,nil],[:SMOLIV,16,nil],[:SUDOWOODO,17,:GRASS]],
                 invocations.last.map { |row| [row[0],row[1],row[-1]] }
    assert_equal [B::Q::KEY,B::WON,B::TM].sort,B::A.current_state(@world).keys.sort
  end
end
