# Exact native method bodies and Journey overrides; in-memory world/authority fixtures only.
require File.expand_path("../../scripts/regions/GalarRoute01PostWealdSourceGate",__dir__)
require File.expand_path("../../scripts/regions/GalarRoute01EncounterScope",__dir__)
load ARGV.fetch(0)
load ARGV.fetch(1)

def need(v,why); raise why unless v; end
class Pokemon
  attr_accessor :species,:level,:form,:item,:personalID
  alias item_id item
  def initialize(s,l);@species,@level,@form,@item=s,l,0,nil;end
  def wildHoldItems; [[]]*3; end
  def reset_moves; end
  def calc_stats; end
  def heal; end
end
module Settings
  HIGHER_SHINY_CHANCES_WITH_NUMBER_BATTLED=false
  POKERUS_CHANCE=0
end
module EventHandlers
  def self.trigger(key,pkmn)
    raise "unexpected source callback" unless key==:on_wild_pokemon_created
    pkmn.level=21 if $force_stock_scale
    $generated += 1
  end
end
module GameData
  S=Struct.new(:id,:species,:form)
  module Species
    def self.get(id);S.new(id,id,0);end
  end
  module Item
    def self.each;end
  end
  module GrowthRate
    def self.max_level;100;end
  end
end
class Battle
  Peer=Class.new
  ActiveField=Class.new
  ActiveSide=Class.new
  AI=Struct.new(:battle)
  module Move
    Struggle=Struct.new(:battle,:id)
  end
end
module BlueCampaign
  def self.active?;true;end
  def self.wild_level;37;end
end
module BlueStory
  def self.enabled?;true;end
  def self.cap;:fixture;end
  def self.replacement(*);GameData::Species.get(:CATERPIE);end
  def self.adjust(source,_);Pokemon.new(:NICKIT,source.level);end
end
module BlueRegions
  def self.snapshot;{"current"=>"GALAR"};end
end
module BlueGalarApprovedOpening
  def self.phase; :granted;end
  def self.starter_receipt;{owner_id:$player.id,personal_id:777};end
end
module BlueGalarWealdChapter
  def self.read_weald(_);{schema:1,milestone:"galar.story.initial-weald-return.v1",owner_id:23,starter_personal_id:777};end
  def self.read_mom(_);{schema:1,milestone:"galar.story.post-weald-mom-balls.v1",owner_id:23,starter_personal_id:777} if $mom;end
end
G=BlueGalarRoute01EncounterScope
Player=Struct.new(:id) do
  def first_pokemon;nil;end
end
Terrain=Struct.new(:id,:id_number,:land_wild_encounters)
World=Struct.new(:map_id,:width,:height,:terrain) do
  def terrain_tag(x,y);terrain;end
end
At=Struct.new(:x,:y)
BAG=Object.new
def BAG.has?(_);false;end
$bag=BAG
$game_player=At.new(19,6)
$PokemonGlobal,$game_temp=Object.new,Object.new
$player=Player.new(23)
$mom=true
$game_map=$signed=World.new(7011,30,26,Terrain.new(:TallGrass,10,true))
$generated=0
KEYS={hidden_grass:Object.new,visible_grass:Object.new}.freeze
SH="a"*64

Object.prepend(BlueJourney::Wild)
Battle.prepend(BlueJourney::WildTeams)
need(G.active.nil? && G::PINS.empty?,"detached scope is active")
begin
  G.configure!(revision:SH,manifest:"b"*64,verify_map:proc{},verify_producer:proc{})
  raise "unsigned live API accepted fixture"
rescue ArgumentError
end
contract=G.const_get(:Contract).new(SH,proc{|map,r| map.equal?($signed) && r==SH},
  proc{|m,_,_,_,source,token| KEYS[m].equal?(source) && token[:map].equal?($signed)})
G.instance_variable_set(:@bound,contract) # explicit headless-only injection

def simulate(method:,species: :SKWOVET,level:3,evidence:KEYS[method],edition: :sword,&block)
  G.active.with_selected(method:method,edition:edition,species:species,level:level,evidence:evidence,&block)
end
def foe(s,l)
  WildBattle.generate_foes([s,l]).fetch(0)
end
def battle(*foes,opponent:nil)
  Battle.new(Object.new,[Pokemon.new(:SCORBUNNY,5)],foes,$player,opponent)
end
def letter(b); b.instance_variable_get(:@party2).first;end

need(G::COMPONENTS.values.map(&:length)==[8,11,10,13] &&
     G::COMPONENTS.values.flatten(1).uniq.length==42,"staged ground graph is not unique")
[[:hidden_grass,:sword,2],[:visible_grass,:shield,6]].each do |method,edition,lv|
  rec=simulate(method:method,edition:edition,level:lv) do
    f=foe(:SKWOVET,lv)
    need([f.species,f.level,f.form]==[:SKWOVET,lv,0],"stock generator rewrote the scoped candidate")
    # Outside this one ticket, same-species calls obey unmodified Journey.
    other=foe(:SKWOVET,lv)
    need([other.species,other.level]==[:CATERPIE,37],"nested same species escaped scope")
    clone=letter(battle(f.clone))
    need([clone.species,clone.level]==[:NICKIT,37],"same-species clone escaped initializer")
    double=letter(battle(f,other))
    need([double.species,double.level]==[:NICKIT,37],"same species in double escaped initializer")
    b=battle(f)
    need(letter(b).equal?(f),"exact foe not passed through original initializer")
    again=letter(battle(f))
    need([again.species,again.level]==[:NICKIT,37],"second initializer consumed the same ticket")
  end
  need(rec && rec[:owner_id]==23 && rec[:starter_personal_id]==777 && rec[:species]==:SKWOVET &&
       rec[:method]==method && rec[:edition]==edition && rec[:level]==lv &&
       rec[:xy]==[19,6] && rec[:component]==:north_inner,"wrong dual-hook receipt")
end
def unauthorized
  simulate(method: :hidden_grass){raise "unauthorized source entered protected block"}
end
$mom=false;need(unauthorized.nil?,"pre-Mom scope accepted");$mom=true
$player=Player.new(24);need(unauthorized.nil?,"foreign owner accepted");$player=Player.new(23)
$game_player=At.new(14,17);need(unauthorized.nil?,"dry route accepted");$game_player=At.new(19,6)
$signed.terrain=Terrain.new(:TallGrass,2,true);need(unauthorized.nil?,"signed x/y wrong runtime tiles accepted")
$signed.terrain=Terrain.new(:TallGrass,10,true)
$game_map=World.new(7011,30,26,$signed.terrain);need(unauthorized.nil?,"lookalike map escaped signed binding")
$game_map=World.new(332,30,26,$signed.terrain);need(unauthorized.nil?,"other route tag accepted")
f=foe(:SKWOVET,3);n=letter(battle(f))
need([f.species,f.level,n.species,n.level]==[:CATERPIE,37,:NICKIT,37],"ordinary same-species other map altered")
$game_map=$signed
need(simulate(method: :visible_grass,level:2){raise "visible level 2 accepted"}.nil?,"out-of-level pool")
need(simulate(method: :hidden_grass,species: :ROOKIDEE){raise "visible species leaked"}.nil?,"out-of-method species")
need(simulate(method: :visible_grass,evidence:KEYS[:hidden_grass]){raise "wrong producer accepted"}.nil?,"method alias")
need(simulate(method: :hidden_grass){battle(Pokemon.new(:SKWOVET,3))}.nil?,"generator bypass minted receipt")
need(simulate(method: :hidden_grass){foe(:SKWOVET,3)}.nil?,"partial run minted receipt")
begin
  $force_stock_scale=true
  simulate(method: :hidden_grass){battle(foe(:SKWOVET,3))}
  raise "suppressed stock mutated candidate"
rescue RuntimeError => e
  need(e.message=="Galar R01 generated candidate changed","unauthenticated generation failure")
ensure
  $force_stock_scale=false
end
need(G.active.begin_generator(:SKWOVET,3,false).nil? && $generated==7,"snapshot leaked after exception")
puts "MAPID_GALAR_G01Z_NATIVE_INTERFACES_HEADLESS_OK generator=true initializer=true pools=2 same_species_controls=true stock_mutator_rejected=true fixture_producer=true engine_ui=false spawn_enabled=false start_rate=unset"
