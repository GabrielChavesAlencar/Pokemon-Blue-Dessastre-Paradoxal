# Three stock-format temporary maps; never change the registry or Map4040.
module BlueUnovaRoute5Bridge
  ROUTE=4050
  BRIDGE=4020
  DRIFTVEIL=4019
  LEVER=[2,13].freeze
  LOWERED="DRIFTVEIL_DRAWBRIDGE_LOWERED".freeze
  ARRIVED="DRIFTVEIL_ARRIVED_FROM_BRIDGE".freeze
  CITY_STAND=[39,14].freeze
  MOVES={
    route_to_bridge:[ROUTE,0,13,BRIDGE,42,7,4].freeze,
    bridge_to_route:[BRIDGE,43,7,ROUTE,1,13,6].freeze,
    bridge_to_city:[BRIDGE,0,7,DRIFTVEIL,40,14,4].freeze,
    city_to_bridge:[DRIFTVEIL,41,14,BRIDGE,1,7,6].freeze
  }.freeze
  LINES=["Elesa: Clay, pode baixar a ponte?","Clay: A ponte está liberada. Encontrem-me em Driftveil."].freeze

  def self.local
    state=BlueUnovaFennelCut.regional_state
    return nil unless state && BlueRegions.local_achievements(state,"UNOVA").include?("BOLT")
    state.fetch("field_events")
  end

  def self.lowered?
    events=local
    events && events.fetch("UNOVA",[]).include?(LOWERED)
  end

  def self.at?(mid,x,y)
    $game_map && $game_map.map_id==mid && $game_player && [$game_player.x,$game_player.y]==[x,y]
  end

  def self.lower
    return false if $DEBUG || @working || !at?(ROUTE,*LEVER) || $game_player.direction!=8
    events=local
    return false unless events
    marks=events.fetch("UNOVA",[])
    return false unless marks.include?(BlueUnovaRoute5Alder::DONE) && !marks.include?(LOWERED)
    @working=true
    begin
      LINES.each { |line| pbMessage(line) }
      events["UNOVA"]=marks+[LOWERED]
      true
    ensure
      @working=false
    end
  end

  def self.warp(key)
    return false if $DEBUG || @working || !$game_temp || $game_temp.player_transferring
    route=MOVES[key]
    return false unless route
    mid,x,y,dst,tx,ty,dir=route
    # A touch trigger already verified this boundary location. The arrival facing is independent.
    return false unless at?(mid,x,y)
    forward=[:route_to_bridge,:bridge_to_city].include?(key)
    return false if forward && !lowered?
    $game_temp.player_new_map_id=dst
    $game_temp.player_new_x=tx
    $game_temp.player_new_y=ty
    $game_temp.player_new_direction=dir
    $game_temp.player_transferring=true
    true
  end

  # Called only from the destination arrival event, never when merely requesting a warp.
  def self.confirm_city_arrival
    events=local
    return false unless !$DEBUG && events && lowered? && at?(DRIFTVEIL,*CITY_STAND) && $game_player.direction==8
    marks=events.fetch("UNOVA",[])
    return false if marks.include?(ARRIVED)
    @working=true
    begin
      pbMessage("Clay: Chegaram a Driftveil. A Equipe Plasma se escondeu por aqui.")
      events["UNOVA"]=marks+[ARRIVED]
    ensure
      @working=false
    end
    true
  end
end

module BlueUnovaBridgeAWalkable
  def setup(map_id)
    result=super
    if map_id==BlueUnovaRoute5Bridge::BRIDGE && BlueUnovaRoute5Bridge.lowered?
      @map.data[22,7,1]=0
    end
    result
  end
end
Game_Map.prepend(BlueUnovaBridgeAWalkable)
