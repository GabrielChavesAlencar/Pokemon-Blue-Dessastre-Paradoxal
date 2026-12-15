require "minitest/autorun"
require_relative "paldea_academy_ace_rosters"

R=PaldeaAcademyAceRosters
class TeraMon
  def initialize(kind); @kind=kind; @allowed=true; end
  def terastal_able=(value); @allowed=value; end
  def tera_type; @kind; end
  def terastal_able?; @allowed; end
end
AdapterTrainer=Struct.new(:trainer_type,:items,:party)
Flags=Struct.new(:flags) do
  def has_flag?(n); flags.include?(n); end
end
module GameData
  module Type
    def self.exists?(x); %i[BUG GRASS ELECTRIC WATER NORMAL GHOST PSYCHIC ICE DARK FIGHTING ROCK].include?(x); end
  end
  module Item
    def self.try_get(id); Flags.new(["TeraOrb"]) if id==:TERAORB; end
  end
  module TrainerType
    def self.try_get(id); Flags.new(id==:TEST_ACE ? ["ReserveLastPokemon"] : []); end
  end
end
module PaldeaAreaZeroFinale
  def self.opening_edition(g); g[:edition]; end
end
module PaldeaIndigoUnderdepths
  def self.state(g); {caught:g[:terapagos]}; end
end

class TestAcademyAceRosters < Minitest::Test
  def test_local_antifallback
    R::EDITIONS.each do |edition|
      ctx={global:{edition:edition}}
      assert_equal [edition,:inspection],R.selector(:katy,ctx)
      assert_equal [edition,:first],R.selector(:geeta,ctx)
      assert_equal [edition,:after_terapagos],R.selector(:geeta,{global:{edition:edition,terapagos:427}})
      (%i[katy brassius iono kofu larry ryme tulip grusha]+R::FIRST).each do |role|
        %i[inspection first after_terapagos].each { |v| assert_nil R.profile(role,edition,v) }
      end
    end
    assert_nil R.selector(:geeta,{global:{edition: :Kanto}})
    assert_nil R.selector(:geeta,{global:{}})
  end

  def test_only_native_last_mon_tera_and_only_its_exact_type
    t=AdapterTrainer.new(:TEST_ACE,[:TERAORB],[TeraMon.new(:DARK),TeraMon.new(:NORMAL),TeraMon.new(:ROCK)])
    unrelated=TeraMon.new(:ROCK)
    refute R.prepare_tera!(t,{tera: :FIGHTING})
    assert t.party.all?(&:terastal_able?)
    assert R.prepare_tera!(t,{tera: :ROCK})
    refute t.party.first.terastal_able?
    refute t.party[1].terastal_able?
    assert t.party.last.terastal_able?
    assert unrelated.terastal_able?
    t.items=[]
    refute R.prepare_tera!(t,{tera: :ROCK})
    t.items=[:TERAORB,:POTION]
    refute R.prepare_tera!(t,{tera: :ROCK})
    t.items=[:TERAORB]
    t.trainer_type=:OTHER
    refute R.prepare_tera!(t,{tera: :ROCK})
  end
end
