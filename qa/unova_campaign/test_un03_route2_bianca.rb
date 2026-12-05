require "json"
require_relative "un02_bianca_scene"
require_relative "un03_route2_bianca"

class Pokemon
  Move = Struct.new(:id)
  attr_reader :species, :level, :moves
  def initialize(species,level)
    @species,@level,@moves=species,level,[:BASE]
  end
end
class NPCTrainer
  attr_reader :name, :type, :party
  attr_accessor :items, :lose_text
  def initialize(name,type)
    @name,@type,@party=name,type,[]
  end
end
module BlueUnovaFirstN
  DONE="N"
end
module BlueUnovaStarterGift
  SPECIES_KEY="starter"
end
module TrainerBattle
  def self.start_core(foe)
    $foes << foe
    $decisions.shift
  end
end
def BlueUnovaRoute2Bianca.pbMessage(line)
  $lines << line
end
def BlueUnovaRoute2Bianca.setBattleRule(*rules)
  raise "test money or loss behavior changed" unless rules==["single","canlose","nomoney"]
end
def need(value,note)
  raise note unless value
end
trial=BlueUnovaRoute2Bianca
rows=JSON.parse(File.read(File.join(__dir__,"un03_bw1_exact_moves.json"))).fetch("rows")
$DEBUG=false
$game_map=Struct.new(:map_id).new(4047)
$game_player=Struct.new(:x,:y,:direction).new(12,2,8)
$player=Struct.new(:able_pokemon_count).new(1)
rows.select { |r| r.fetch("battle")=="BIANCA_ROUTE_2" }.each do |row|
  $PokemonGlobal=Object.new
  state={"starter"=>row.fetch("starter")}
  $PokemonGlobal.instance_variable_set(:@blue_unova_bw1_prologue,state)
  $foes=[]; $lines=[]; $decisions=[2,1]
  need(!trial.play && $foes.empty?,"encounter ran before N")
  state["N"]=true
  $game_map.map_id=4005
  need(!trial.play && $foes.empty?,"encounter ran on another map")
  $game_map.map_id=4047
  need(!trial.play && !state.key?(trial::DONE),"loss accepted")
  need(trial.play && state[trial::DONE]==true,"win not accepted")
  $PokemonGlobal=Marshal.load(Marshal.dump($PokemonGlobal))
  need(!trial.play && $foes.length==2 && $lines.length==2,"fight repeated after reload fixture")
  $foes.each do |foe|
    actual=foe.party.map { |mon| [mon.species.to_s,mon.level,mon.moves.map { |m| m.id.to_s }] }
    expected=row.fetch("party").map { |mon| mon.values_at("species","level","moves") }
    need(foe.name=="Bianca" && foe.type==trial::TYPE && actual==expected &&
         foe.items.map(&:to_s)==row.fetch("trainer_items"),"wrong pinned BW1 team")
  end
end
puts "UNOVA_UN03_ROUTE2_BIANCA_BATTLE_RULE_SOURCE_ONLY"
