require "minitest/autorun"

module PaldeaTreasureHunt
  module A
    STORE=:@ledger
    def self.current_state(g); g.instance_variable_get(STORE) || {}; end
  end
  module F
    def self.owner?(m,e,id,n); e && m.events[id].equal?(e) && e.name==n; end
  end
  def self.announced?(g); A.current_state(g)[:announced]==true; end
end
module GameData
  class Species
    Spec=Struct.new(:form)
    def self.get_species_form(species, form); Spec.new(species==:MUK ? 0 : form); end
  end
end
BLUE_PALDEA_BB_COASTAL_LOCATIONS={teacher:[8083,[24,43],"Coastal instructor"]}.freeze
require_relative "paldea_expansion_gate"
require_relative "paldea_blueberry_opening"
require_relative "paldea_blueberry_coastal_class"

class CoastalClassTest < Minitest::Test
  C=PaldeaBlueberryCoastalClass
  B=PaldeaBlueberryOpening
  G=PaldeaExpansionGate
  Event=Struct.new(:name)
  Map=Struct.new(:map_id,:events)
  Pos=Struct.new(:x,:y)
  Owner=Struct.new(:id)
  Mon=Struct.new(:species,:form,:obtain_map,:obtain_method,:timeReceived,:personalID,:owner,:is_egg) do
    def egg?; is_egg; end
  end
  Player=Struct.new(:id,:party)
  Bag=Struct.new(:items) do
    def has?(id); items.include?(id); end
  end

  def setup
    @global=Object.new
    @player=Player.new(251,[])
    @bag=Bag.new([B::CARD])
    @teacher=Event.new("Coastal instructor")
    @map=Map.new(8083,{2=>@teacher})
    prior={announced:true,G::BASE_ENDING=>true,G::TEAL_MASK_ENDING=>true,B::STATE=>:oriented,other:16}
    @global.instance_variable_set(B::A::STORE,prior.freeze)
  end

  def mon(**changes)
    entry={species: :GRIMER,form:1,obtain_map:8083,obtain_method:0,timeReceived:501,personalID:8,
           owner:Owner.new(251),is_egg:false}
    Mon.new(*entry.merge(changes).values)
  end

  def talk(**changes,&choices)
    base={global:@global,map:@map,event:@teacher,id:2,hero:Pos.new(24,43),player:@player,bag:@bag,
          now:500,present:->(step,found) { choices ? choices.call(step,found) : true },still_here:-> { true }}
    C.interact(**base.merge(changes))
  end

  def test_requires_native_teacher_and_exchange_access
    assert_equal :wrong_owner,talk(id:9)
    assert_equal :wrong_owner,talk(hero:Pos.new(24,44))
    assert_equal :wrong_owner,talk(still_here:-> { false })
    @bag.items.clear
    assert_equal :locked,talk
    refute C.lesson(@global)
  end

  def test_only_a_new_correctly_compiled_alolan_form_from_here
    @player.party<<mon(timeReceived:500,personalID:7)
    assert_equal :assigned,talk
    assert_equal :still_searching,talk
    @player.party+= [
        mon(form:0), mon(obtain_map:6010), mon(obtain_method:2), mon(timeReceived:480),
        mon(owner:Owner.new(7)), mon(is_egg:true), mon(species: :GRAVELER), mon(species: :MUK),
    ]
    assert_equal :still_searching,talk
    candidate=mon(species: :EXEGGCUTOR,personalID:11)
    @player.party<<candidate
    assert_equal :declined,talk { |stage,found| assert_equal :credit,stage; assert_equal candidate,found; false }
    refute C.lesson(@global)[:completed]
    assert_equal :credited,talk
    assert C.lesson(@global)[:completed]
    @global=Marshal.load(Marshal.dump(@global))
    assert_equal :already_done,talk
    assert_equal 16,B::A.current_state(@global)[:other]
    refute G.blueberry_ending?(@global)
  end
end
