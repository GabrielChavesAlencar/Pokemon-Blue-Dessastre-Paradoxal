require_relative "test_paldea_kofu_quest"
require_relative "paldea_gym_battle_kit"
require_relative "paldea_league_rosters"

# Test the League contract against fake badge modules only in this isolated unit
# process. The mounted game resolves the actual authoritative modules.
[
 [:PaldeaCortondoKaty,:cortondo],[:PaldeaArtazonBrassius,:artazon],
 [:PaldeaCascarrafaKofu,:cascarrafa],[:PaldeaLevinciaIono,:levincia],
 [:PaldeaMedali,:medali],[:PaldeaMontenevera,:montenevera],
 [:PaldeaAlfornada,:alfornada],[:PaldeaGlaseado,:glaseado],
].each do |constant,key|
  mod=Module.new
  mod.define_singleton_method(:badge?) { |world| world.instance_variable_get(:@badges).include?(key) }
  Object.const_set(constant,mod)
end
require_relative "paldea_league_victory"

class TestPaldeaVictoryRoad < Minitest::Test
  Q=PaldeaVictoryRoad
  P=Struct.new(:money)
  E=Struct.new(:name,:x,:y)
  M=Struct.new(:map_id,:events)
  def setup
    @world=Object.new
    @world.instance_variable_set(:@briefed,true)
    @world.instance_variable_set(:@badges,Q::GYMS.keys)
    @player=P.new(100)
    @heals=0
    @seen=[]
  end

  def row(key,mid=(key==:nemona ? 8002 : 8033))
    actor=E.new("Paldea: #{Q::LABELS.fetch(key)} [QA]",1,2)
    [M.new(mid,{2=>actor}),actor]
  end

  def interview(school="Naranja",starter="SPRIGATITO",result=nil)
    result||=[:walk,school,:champion,:nemona,:glaseado,"Grusha","Gelo",Q::CATEGORY.fetch(starter),:nemona,true]
    map,event=row(:interview)
    Q.assess(world:@world,map:map,event:event,id:2,school:school,starter:starter,choose:-> { result })
  end

  def fight(key,outcome=1,starter="SPRIGATITO",mid=(key==:nemona ? 8002 : 8033))
    map,event=row(key,mid)
    Q.challenge(world:@world,map:map,event:event,id:2,role:key,player:@player,starter:starter,
      battle:->(key,name,team,gender) { @seen<<[key,name,team,gender]; outcome },heal:-> { @heals+=1 })
  end

  def test_requires_the_eight_badges_and_context_aware_interview_answers
    @world.instance_variable_set(:@badges,Q::GYMS.keys-[ :glaseado ])
    assert_equal :badges_required,interview
    @world.instance_variable_set(:@badges,Q::GYMS.keys)
    assert_equal :did_not_pass,interview("Uva","QUAXLY",
      [:fly,"Naranja",:champion,:nemona,:medali,"Larry","Normal","Patinho",:nemona,true])
    assert_equal :did_not_pass,interview("Uva","QUAXLY",
      [:fly,"Uva",:champion,:nemona,:medali,"Larry","Fantasma","Patinho",:nemona,true])
    assert_equal :did_not_pass,interview("Uva","QUAXLY",
      [:fly,"Uva",:champion,:nemona,:medali,"Larry","Normal","Patinho",:treasure,true])
    assert_equal :passed,interview("Uva","QUAXLY")
    assert_equal :out_of_order,fight(:nemona)
    assert_equal :already_passed,interview
  end

  def test_all_actual_wins_required_and_nemona_exact_city_own_species
    assert_equal :passed,interview
    assert_equal :out_of_order,fight(:poppy)
    assert_equal :won,fight(:rika)
    a=@player.money
    assert_equal :defeat,fight(:poppy,2)
    assert_equal 1,Q.stage(@world)
    assert_equal a,@player.money
    assert_equal :won,fight(:rika)
    assert_equal a,@player.money
    [:poppy,:larry,:hassel,:geeta].each { |key| assert_equal :won,fight(key) }
    assert_equal 6,Q.stage(@world)
    refute Q.complete?(@world)
    assert_equal :wrong_owner,fight(:nemona,1,"SPRIGATITO",8033)
    assert_equal :starter_required,fight(:nemona,1,"NOT_A_STARTER")
    assert_equal :defeat,fight(:nemona,2,"FUECOCO")
    assert_equal 6,Q.stage(@world)
    assert_equal :won,fight(:nemona,1,"FUECOCO")
    assert_equal :MEOWSCARADA,@seen.last[2].last[0]
    assert Q.complete?(@world)
    assert Q::A.current_state(@world)["paldea.story.victory.nemona_final.v1"]
    assert_equal :already_complete,fight(:nemona)
    assert_equal 3,@heals
  end
end
