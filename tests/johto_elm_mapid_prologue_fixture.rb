require ARGV.fetch(0)
M=BlueJohtoElmMapIDPrologue
require ARGV.fetch(1) if ARGV[1]
unless defined?(BlueJohtoPilot)
  module BlueJohtoPilot
    def self.regional_state; $state; end
    def self.elm
      $state["johto_pilot"] ||= {}
      $state["johto_pilot"]["elm_intro"] = true
    end
  end
end
module BlueMapIDLabRegionalStart
  def self.prologue_pending?(r); $pending && r=="JOHTO"; end
  def self.record_prologue_starter!(r, mon)
    return false unless $record && prologue_pending?(r) && $player.party == [mon]
    $pending=false
    $recorded=mon
    true
  end
end
module GameData
  module Species
    def self.try_get(id); Struct.new(:id,:name).new(id,id.to_s); end
  end
end
Pokemon=Struct.new(:species,:level,:owner)
def pbMessage(*); true; end
def pbAddToPartySilent(mon); $player.party << mon; $add; end
def _INTL(s,*); s; end
def pbConfirmMessage(*); $prompt_effect&.call; $confirm; end
def check(condition,message); raise message unless condition; end
Event=Struct.new(:name,:character_name,:x,:y,:trigger)
Avatar=Struct.new(:x,:y,:direction)
def face(key)
  x,y=M::ACTORS[key].first
  $game_player=Avatar.new(x,y+1,8)
end
ids=M::ACTORS.keys.each_with_index.to_h { |k,i| [k,i+2] }
check(!M.register(676,ids) && !M.register(1002,ids) && M.register(1074,ids), "not isolated")
M::STARTERS.each do |species|
  $state={"version"=>1,"initial"=>"JOHTO","current"=>"JOHTO"}
  $PokemonGlobal=Struct.new(:blue_regions).new($state)
  $player=Struct.new(:party).new([])
  $bag={"POKEGEAR"=>1}.freeze
  $confirm=$record=$add=true
  $pending=false
  $prompt_effect=nil
  $game_map=Struct.new(:map_id,:events).new(1074, (M::ACTORS.to_h do |key,(at,sprite)|
    [ids[key],Event.new(key,sprite,*at,0)]
  end))
  # Legacy save can have no positive marker while already carrying a starter.
  $player.party << Pokemon.new(:CYNDAQUIL,5,$player)
  face("JH_NPC_ELM")
  check(!M.elm(ids["JH_NPC_ELM"]), "legacy state wrote intro")
  $player.party.clear
  $pending=true
  $state["initial"]="KANTO"
  check(!M.elm(ids["JH_NPC_ELM"]), "visiting state wrote intro")
  $state["initial"]="JOHTO"
  $state["johto_pilot"]={"starter"=>"TOTODILE"}
  check(!M.elm(ids["JH_NPC_ELM"]), "inconsistent positive marker reopened old story reward")
  $state.delete("johto_pilot")
  $game_map.map_id=1002
  check(!M.elm(ids["JH_NPC_ELM"]), "Elm introduction triggered before entering lab")
  $game_map.map_id=1074
  check(M.elm(ids["JH_NPC_ELM"]), "canonical Elm")
  key="JH_STARTER_#{species}"
  face(key)
  id=ids[key]
  check(!M.ball(species,ids["JH_NPC_ELM"]), "wrong actor")
  $confirm=false
  check(!M.ball(species,id) && $player.party.empty?, "cancel granted")
  $confirm=true
  $record=false
  check(!M.ball(species,id) && $player.party.empty? && !$state["johto_pilot"].key?("starter"), "rollback incomplete")
  $record=true
  $prompt_effect=-> { $game_map.map_id=1002 }
  check(!M.ball(species,id) && $player.party.empty?, "map switched in menu then granted")
  $prompt_effect=nil
  $game_map.map_id=1074
  check(M.ball(species,id) && $player.party == [$recorded] && $recorded.species==species &&
        $recorded.level==5 && $bag=={"POKEGEAR"=>1}, "physical canonical grant invalid")
  $game_map.map_id=1002 # Model the return; the fixture never finishes the prologue.
  check(!M.elm(ids["JH_NPC_ELM"]) && !M.ball(species,id) && $player.party == [$recorded], "return or replay changed party")
end
puts "JOHTO_ELM_PHYSICAL_PROLOGUE_FIXTURE_OK species=3 writes=0 legacy_affected=0"
