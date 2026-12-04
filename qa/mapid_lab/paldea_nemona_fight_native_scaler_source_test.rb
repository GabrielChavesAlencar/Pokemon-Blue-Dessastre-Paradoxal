# In-memory source semantics only: no Game.exe, no map or battle activation.
# Exercise actual Campaign+Story initializer/prepare bodies against minimal QA doubles.
require "minitest/autorun"

module PaldeaA04nSourceContract
  ROOT=File.expand_path("../..",__dir__)
  def self.exact_body(file, name, follows)
    source=File.binread(File.join(ROOT,"scripts","battle_polish",file)).gsub("\r\n","\n")
    anchor="  module #{name}\n"
    raise "source anchor drift: #{file} #{name}" unless source.scan(anchor).size==1
    start=source.index(anchor)
    last=source.index(follows,start)
    raise "closing source anchor drift: #{file} #{name}" unless last
    text=source[start...last]
    text+="\n  end\n" if file=="Story.rb"
    space=Module.new
    space.module_eval(text,"#{file}:#{name}",1)
    space.const_get(name)
  end
end

module BlueCampaign
  def self.active?; true; end
  def self.trainer_level(*); 24; end
  def self.boss?(_); false; end
  def self.expand_master_teams(trainers,_level); trainers; end
end
module BlueStory
  def self.regional_first_boss?(_); false; end
  def self.context; nil; end
  def self.cap; 350; end
  def self.enabled?; true; end
  def self.adjust(pokemon,cap)
    raise "unexpected cap" unless cap==350
    Marshal.load(Marshal.dump(pokemon))
  end
end
module BlueBattleOptions
  def self.snapshot(mode); [:observed,mode]; end
end
module BlueTrainerMoves
  def self.apply(battle); battle.pokemon.first.moves=[:STOCK_SCALER]; end
end
module BlueEvolutionScaling
  def self.upgrade_trainer!(pokemon); pokemon.species=:FLORAGATO if pokemon.species==:SPRIGATITO; end
  def self.legitimate_trainer_form?(_); true; end
end
class PaldeaA04nPokemon < Struct.new(:species,:level,:ability,:moves,:no_tera,:tera)
  def calc_stats; end
  def heal; end
end
class PaldeaA04nFoe < Struct.new(:party); end
class PaldeaA04nBattle
  attr_accessor :pokemon,:moneyGain,:internalBattle
  attr_reader :opponents
  def initialize(_scene,_player_party,pokemon,_owner,opponents)
    @pokemon=pokemon
    @opponents=opponents
  end
  def trainerBattle?; true; end
end

class PaldeaA04nJourneySourceTest < Minitest::Test
  C=PaldeaA04nSourceContract
  def test_both_real_stock_layers_rewrite_nemona_but_do_not_change_author_data
    campaign=C.exact_body("Campaign.rb","Teams","\n  module Preparation\n")
    story=C.exact_body("Story.rb","Teams","\n    def pbCanMegaEvolve?")
    first=PaldeaA04nPokemon.new(:SPRIGATITO,8,:OVERGROW,[:SCRATCH,:TAILWHIP,:LEAFAGE,:BITE],true,nil)
    second=PaldeaA04nPokemon.new(:PAWMI,9,:STATIC,[:THUNDERSHOCK],false,:ELECTRIC)
    original=[first,second].map(&:to_a)
    [[:campaign_first,[story,campaign]],[:story_first,[campaign,story]]].each do |label,list|
      klass=Class.new(PaldeaA04nBattle)
      list.each { |q| klass.prepend(q) }
      battle=klass.new(nil,[],[first,second],[],[PaldeaA04nFoe.new([first,second])])
      assert_equal([[:FLORAGATO,24],[:PAWMI,24]],battle.pokemon.map { |p| [p.species,p.level] },label)
      assert_equal([:STOCK_SCALER],battle.pokemon.first.moves,label)
      assert_equal(:ELECTRIC,battle.pokemon.last.tera,label)
      assert_equal(original,[first,second].map(&:to_a),label)
      refute_same(first,battle.pokemon.first,label)
    end
  end

  def test_stock_prepare_overrides_a_no_money_battle_in_journey
    preparation=C.exact_body("Campaign.rb","Preparation","\n  module TrainerMoney\n")
    base=Class.new do
      def prepare_battle(battle)
        battle.moneyGain=false
        battle.internalBattle=false
      end
    end
    prep=Class.new(base)
    prep.prepend(preparation)
    fight=PaldeaA04nBattle.new(nil,[],[],[],[])
    prep.new.prepare_battle(fight)
    assert_equal(true,fight.moneyGain)
    assert_equal(true,fight.internalBattle)
  end
end
