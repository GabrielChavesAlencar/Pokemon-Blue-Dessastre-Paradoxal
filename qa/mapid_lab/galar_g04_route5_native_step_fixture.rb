require "digest"
require "json"
module BlueGalarRailEngineEnvelope
  def self.sha256(x);Digest::SHA256.hexdigest(x);end
end
module GameData
  module Species
    def self.try_get(k); k if k.is_a?(Symbol); end
  end
  module EncounterType
    def self.try_get(k); Struct.new(:trigger_chance).new(21) if k==:Land; end
  end
end
class PokemonEncounters
  def initialize
    @step_chances={}; @encounter_tables={}
    @step_count=73; @chance_accumulator=13
  end
end
class Game_Player
  attr_accessor :x,:y
  def moving?;false;end
  def jumping?;false;end
  def move_route_forcing;false;end
  def update_event_triggering(triggered=false);pbOnStepTaken(triggered);end
  def turn_generic;pbBattleOnStepTaken(false);end
  def advance_from(x,y)
    @moved_this_frame=true
    @move_initial_x,@move_initial_y=x,y
  end
end
def expect(v,s);raise s unless v;end
def pbOnStepTaken(triggered);pbBattleOnStepTaken(false) if !triggered;end
def pbBattleOnStepTaken(_)
  mgr=$PokemonEncounters
  table=mgr.instance_variable_get(:@encounter_tables)
  if !table.empty?
    $rolls<<table[:Land].map(&:dup)
    mgr.instance_variable_set(:@step_count,mgr.instance_variable_get(:@step_count)+1)
  end
end
def pbEncounter(*);:vanilla_direct;end
require_relative "../../scripts/regions/GalarRoute2HiddenEncounters"
path=ARGV.fetch(0);r=JSON.parse(File.binread(File.join(path,"receipt.json")))
src=File.binread(File.join(path,"GalarRoute5WildSource.rb"))
expect(Digest::SHA256.hexdigest(src)==r["script_sha256"]&&r["armed"]==false,"not sealed source")
eval(src,TOPLEVEL_BINDING,"GalarRoute5WildSource.rb",1)
Tag=Struct.new(:id,:id_number,:land_wild_encounters)
Map=Struct.new(:map_id,:tag) do
  def terrain_tag(*);tag;end
end
grass=Tag.new(:TallGrass,10,true)
$game_map=Map.new(7015,grass)
$PokemonGlobal=Object.new
def $PokemonGlobal.forced_movement?;false;end
$player=Object.new
$game_temp=Struct.new(:in_battle,:player_transferring).new(false,false)
$PokemonEncounters=PokemonEncounters.new
$game_player=Game_Player.new
$rolls=[]
edition=:sword
table=BlueGalarRoute5WildSource.prepare(revision:r["revision"],map_pin:r["map_pin"],grass:r["grass"],
  width:r["width"],height:r["height"],verify:->(m,id,p){m.map_id==id&&p==r["map_pin"]},eligible:->(*_){true},
  edition:->(_){edition},registered:->(*_){true})
driver=BlueGalarRoute2HiddenEncounters
expect(table&&driver.install!(table:table,isolated:->{true},map_id:7015),"missing prepared adapter")
expect(!driver.install!(table:table,isolated:->{true},map_id:7015),"duplicate installation")
expect(!driver.install!(table:table,isolated:->{true},map_id:7028),"unproved Outskirts admitted")
a=$game_player
a.x,a.y=r["grass"].first
a.advance_from(a.x-1,a.y)
a.turn_generic
expect(!a.send(:pbEncounter,:Land)&&$rolls.empty?,"turn/pbEncounter created a wild battle")
a.update_event_triggering(true)
expect($rolls.empty?,"a story action rolled wildlife")
a.update_event_triggering
expect($rolls.size==1 && $rolls.last.find{|row|row[1]==:NUZLEAF}==[20,:NUZLEAF,16,18],"Sword step had wrong table")
edition=:shield
a.update_event_triggering
expect($rolls.size==2&&$rolls.last.find{|row|row[1]==:LOMBRE}==[20,:LOMBRE,16,18]&&
  !$rolls.last.any?{|row|row[1]==:MINCCINO},"visible list leaked into hidden step")
$game_map.tag=Tag.new(:Bridge,15,false)
a.update_event_triggering
expect($rolls.size==2,"bridge rolled wildlife")
mgr=$PokemonEncounters
expect([:@step_chances,:@encounter_tables,:@step_count,:@chance_accumulator].map{|v|mgr.instance_variable_get(v)}==
  [{},{},73,13],"stock table or counters leaked after battle")
$game_map=Map.new(7004,grass)
expect(a.send(:pbEncounter,:Land)==:vanilla_direct,"engine changed outside Route 5")
puts "MAPID_GALAR_G04_ROUTE5_NATIVE_STEP_FIXTURE_OK hidden_only=true stock_rate=true restore=true native=false"
