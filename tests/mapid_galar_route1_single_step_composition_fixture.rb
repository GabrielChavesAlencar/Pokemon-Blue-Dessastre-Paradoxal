require_relative "../scripts/regions/GalarRoute1EncounterSource"
module GameData
  class Encounter
    def self.get(*); DATA; end
    DATA=Struct.new(:map,:version,:types,:step_chances).new(7011,0,
      {Land: BlueGalarRoute1EncounterSource::HIDDEN.map{|s,w,l,h|[w,s,l,h]}},{Land:19})
  end
  class EncounterType
    def self.get(*); Struct.new(:trigger_chance).new(19); end
  end
end
module EventHandlers
  def self.add(*); end
end
class Game_Player
  attr_accessor :x,:y
  def initialize; @move_initial_x=1; @move_initial_y=2; @x=2; @y=2; @moved_this_frame=true; end
  def moving?; false; end
  def jumping?; false; end
  def update_event_triggering; pbOnStepTaken(false); end
  def move_route_forcing; false; end
  def turn_generic; pbBattleOnStepTaken(false); end
end
def pbOnStepTaken(_e)
  pbBattleOnStepTaken(false)
  pbBattleOnStepTaken(false) # Even an accidental second call must not roll twice.
end
def pbBattleOnStepTaken(flag)
  $hidden << [$game_map.map_id,flag]
  :stock
end
def pbEncounter(*); :stock_direct; end
class FixtureVisible
  attr_accessor :consume
  attr_reader :audit
  def initialize; @audit=[]; end
  def step(f)
    raise "not a native adjacent step" unless f.frozen? && f[:from]==[1,2] && f[:to]==[2,2]
    @audit << :contact
    @consume
  end
  def populate(_); @audit << :populate; end
  def clear!; @audit << :clear; end
end
require_relative "../scripts/regions/GalarRoute1VisibleRuntime"
require_relative "../scripts/regions/GalarRoute1EncounterNativeBinding"
def ck(v); raise "signed step composition failed" unless v; end
$hidden=[]
Terrain=Struct.new(:id,:id_number,:land_wild_encounters)
class FixtureMap < Struct.new(:map_id,:valid)
  def terrain_tag(*); Terrain.new(:TallGrass,10,true); end
end
class FixtureGlobal < Struct.new(:encounter_version)
  def forced_movement?; false; end
end
$game_map=FixtureMap.new(7011,true)
$game_player=Game_Player.new
$PokemonGlobal=FixtureGlobal.new(0)
$player=Object.new
$game_temp=Struct.new(:encounter_triggered).new(false)
m=BlueGalarRoute1EncounterNativeBinding
v=FixtureVisible.new
ck(!m.install!)
ck(m.configure!(pin:"f"*64,verify_map:->(map,_){map.valid},owner_ready:->(*_){true},visible:v))
ck(m.install!)
$game_player.turn_generic
$game_player.send(:pbOnStepTaken,false)
ck(!pbEncounter(:Land) && $hidden.empty? && v.audit.empty?)
v.consume=true
$game_player.update_event_triggering
ck($hidden.empty? && v.audit==[:contact])
v.consume=false
$game_player.update_event_triggering
ck($hidden==[[7011,false]] && v.audit==[:contact,:contact,:populate])
$game_map.valid=false
$game_player.update_event_triggering
ck($hidden==[[7011,false]])
$game_map.map_id=347
pbBattleOnStepTaken(true)
ck($hidden.last==[347,true] && v.audit.last==:populate && pbEncounter(:Land)==:stock_direct)
puts "MAPID_GALAR_G01B_ROUTE1_ENCOUNTER_COMPOSITION_SOURCE_OK native=false installer=false"
