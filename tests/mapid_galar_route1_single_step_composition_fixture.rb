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
  def initialize; @move_initial_x=1; @move_initial_y=2; @x=2; @y=2; end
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
$game_map=Struct.new(:map_id,:valid).new(7011,true)
$game_player=Game_Player.new
$PokemonGlobal=Struct.new(:encounter_version).new(0)
$player=Object.new
$game_temp=Struct.new(:encounter_triggered).new(false)
m=BlueGalarRoute1EncounterNativeBinding
v=FixtureVisible.new
ck(!m.install!)
ck(m.configure!(pin:"f"*64,verify_map:->(map,_){map.valid},owner_ready:->(*_){true},visible:v))
ck(m.install!)
$game_player.turn_generic
ck($hidden.empty? && v.audit.empty?)
v.consume=true
pbOnStepTaken(false)
ck($hidden.empty? && v.audit==[:contact])
v.consume=false
pbOnStepTaken(false)
ck($hidden==[[7011,false]] && v.audit==[:contact,:contact,:populate])
$game_map.valid=false
pbOnStepTaken(false)
ck($hidden==[[7011,false]])
$game_map.map_id=347
pbBattleOnStepTaken(true)
ck($hidden.last==[347,true] && v.audit.last==:populate)
puts "MAPID_GALAR_G01B_ROUTE1_ENCOUNTER_COMPOSITION_SOURCE_OK native=false installer=false"
