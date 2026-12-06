# BW1 QA only. Call from Fennel once a physical event is independently approved.
module BlueUnovaFennelCut
  REGION="UNOVA".freeze
  CITY=4066
  YARD=4018
  FENNEL_POINT=[8,15].freeze
  WEST_TREE=[17,12].freeze
  HM=:HM01
  LOCAL_EVENT="CUT_LOCAL".freeze

  def self.regional_state
    return nil unless $PokemonGlobal && defined?(BlueRegions)
    state=$PokemonGlobal.blue_regions
    return nil unless state.is_a?(Hash) && state["version"]==1 && state["current"]==REGION &&
      state["achievements"].is_a?(Hash) && state["field_events"].is_a?(Hash)
    badges=state["achievements"].fetch(REGION,[])
    local=state["field_events"].fetch(REGION,[])
    return nil unless badges.is_a?(Array) && local.is_a?(Array)
    state
  end

  def self.at?(map,point)
    $game_map && $game_map.map_id==map && $game_player &&
      [$game_player.x,$game_player.y]==point
  end

  def self.fennel_receive
    return false if @running || !at?(CITY,FENNEL_POINT) || !$bag
    state=regional_state
    return false unless state && BlueRegions.local_achievements(state,REGION).include?("TRIO")
    events=state.fetch("field_events")
    old=events.fetch(REGION,[])
    item=GameData::Item.try_get(HM)
    return false if old.include?(LOCAL_EVENT) || !item || item.move!=:CUT
    count=$bag.quantity(HM)
    return false unless [0,1].include?(count)
    @running=true
    begin
      # A prior copy remains a single item; only this local conversation
      # grants Unova's saved permission. A failed bag insertion grants nothing.
      return false if count==0 && !$bag.add(HM,1)
      events[REGION]=old+[LOCAL_EVENT]
      true
    ensure
      @running=false
    end
  end

  def self.tree_allowed?(mon)
    return false unless at?(YARD,WEST_TREE) && $game_player.direction==6 && $bag
    state=regional_state
    return false unless state && BlueRegions.local_achievements(state,REGION).include?("TRIO") &&
      BlueRegions.field_access(state,REGION,"CUT",$bag.quantity(HM)==1)==:allowed
    mon && $player && $player.party.any? { |member| member.equal?(mon) } &&
      !mon.egg? && !mon.fainted? && mon.compatible_with_move?(:CUT)
  end
end
