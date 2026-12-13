require_relative "../scripts/regions/GalarRoute1EncounterSource"
require_relative "../scripts/regions/GalarRoute1EncounterNativeBinding"
class RouteStepMetadata
  attr_accessor :forced
  def encounter_version;0;end
  def forced_movement?;@forced==true;end
end
RouteStepTerrain=Struct.new(:id,:id_number,:land_wild_encounters)
class RouteStepMap
  attr_accessor :map_id,:grass
  def terrain_tag(*); @grass ? RouteStepTerrain.new(:TallGrass,10,true) : RouteStepTerrain.new(:None,0,false);end
end
module GameData
  class EncounterType
    def self.get(k);Struct.new(:trigger_chance).new(21);end
  end
  class Encounter
    def self.get(m,v)
      return nil unless [m,v]==[7011,0]
      hidden=BlueGalarRoute1EncounterSource::HIDDEN.map{|s,w,a,b|[w,s,a,b]}
      Struct.new(:map,:version,:types,:step_chances).new(m,v,{Land:hidden},{Land:21})
    end
  end
end
class Object
  private
  def pbOnStepTaken(had_touch)
    pbBattleOnStepTaken(false)
    pbBattleOnStepTaken(false) # a nested duplicate cannot consume a second chance
  end
  def pbBattleOnStepTaken(repel=false)
    $rolls+=1
  end
  def pbEncounter(*)
    $direct_rolls+=1
    true
  end
end
class Game_Player
  attr_accessor :x,:y,:move_route_forcing,:touch
  def moving?;false;end
  def jumping?;false;end
  def moved(value); @moved_this_frame=value;end
  def init(x,y);@move_initial_x,@move_initial_y=x,y;end
  def update_event_triggering
    pbOnStepTaken(@touch)
  end
  def turn_generic(*)
    pbBattleOnStepTaken(false)
  end
end
def ck(v);raise "unexpected Route 1 encounter ticket scope" unless v;end
$game_map=RouteStepMap.new
$game_map.map_id=7011
$game_map.grass=true
$game_player=Game_Player.new
$game_player.init(18,6)
$game_player.x,$game_player.y=19,6
$game_player.moved(true)
$game_player.touch=false
$PokemonGlobal=RouteStepMetadata.new
$game_temp=Object.new
$player=Object.new
$rolls=$direct_rolls=0
known=true
ready=true
binding=BlueGalarRoute1EncounterNativeBinding
ck(binding.configure!(pin:"a"*64,verify_map:->(map,p){known&&map.equal?($game_map)&&p=="a"*64},
  owner_ready:->(m,p,xy){ready&&m.equal?($PokemonGlobal)&&p.equal?($player)&&xy==[19,6]}))
ck(binding.install!)
# Same coordinate and even stale valid distance do not authenticate a generic call.
$game_player.send(:pbOnStepTaken,false)
$game_player.turn_generic(8)
ck(!$game_player.send(:pbEncounter,:Land)&&$rolls==0&&$direct_rolls==0)
$game_player.touch=true
$game_player.update_event_triggering
$game_player.touch=false
$game_player.moved(false)
$game_player.update_event_triggering
$game_player.moved(true)
ready=false
$game_player.update_event_triggering
ready=true
$game_map.grass=false
$game_player.update_event_triggering
$game_map.grass=true
$PokemonGlobal.forced=true
$game_player.update_event_triggering
$PokemonGlobal.forced=false
$game_player.move_route_forcing=true
$game_player.update_event_triggering
$game_player.move_route_forcing=false
known=false
$game_player.update_event_triggering
ck($rolls==0)
known=true
$game_player.update_event_triggering
ck($rolls==1)
$game_player.turn_generic(6)
$game_player.send(:pbOnStepTaken,false)
ck($rolls==1)
$game_map.map_id=7012
$game_player.send(:pbOnStepTaken,false)
ck($game_player.send(:pbEncounter,:Land)&&$rolls==3&&$direct_rolls==1)
puts "MAPID_GALAR_G01B_ROUTE1_COMPLETED_STEP_SCOPE_OK real_game=false stock_other_maps=true once=true"
