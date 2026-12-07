# Execute only the exact, hash-verified GameData::Trainer extension against
# stand-in Pokemon records, not the entire game/AI, compiler or event system.
require "json"
require "minitest/autorun"

module GameData
  class Trainer
    SUB_SCHEMA = {}
    attr_reader :standins
    Pokemon = Struct.new(:species, :level, :dynamax_lvl, :gmax_factor, :dynamax_able, :form, :stats_calls) do
      def shadowPokemon?; false; end
      def calc_stats; self.stats_calls += 1; end
    end
    def initialize(input)
      @pokemon = input.map { |p| p.transform_keys(&:to_sym) }
    end
    def to_trainer
      @standins = @pokemon.map do |p|
        Pokemon.new(p.fetch(:species), p.fetch(:level), 10, false, true, 0, 0)
      end
      Struct.new(:party).new(@standins)
    end
  end
end

source = File.read(ARGV.fetch(0), encoding: "UTF-8").gsub("\r\n", "\n")
standin = source[/^module GameData\n  class Trainer\n.*?^  end\nend$/m]
raise "missing exact NPC trainer adapter" unless standin
eval(standin, TOPLEVEL_BINDING, "pinned-dbx-trainer-adapter.rb", 1)
PARTY = JSON.parse(File.read(ARGV.fetch(1), encoding: "UTF-8"))
ARGV.clear

class Contract < Minitest::Test
  def setup
    @party = GameData::Trainer.new(PARTY).to_trainer.party
  end
  def test_exact_native_schema_keys
    assert_equal [:no_dynamax,"b"], GameData::Trainer::SUB_SCHEMA.fetch("NoDynamax")
    assert_equal [:gmax_factor,"b"], GameData::Trainer::SUB_SCHEMA.fetch("Gigantamax")
  end
  def test_only_ace_gets_factor_and_no_pretransformation
    assert_equal [false,false,false,false,true], @party.map(&:gmax_factor)
    assert_equal [false,false,false,false,true], @party.map(&:dynamax_able)
    assert_equal [0,0,0,0,0], @party.map(&:form)
    assert_equal "DREDNAW", @party.last.species
  end
  def test_each_stats_callback_and_levels_unchanged
    assert_equal [1,1,1,1,1], @party.map(&:stats_calls)
    assert_equal [51,51,52,52,53], @party.map(&:level)
  end
end
