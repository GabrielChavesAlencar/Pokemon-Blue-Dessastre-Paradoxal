# Clay's gift is a separate BW1 event outside Chargestone; it never opens the cave.
module BlueUnovaDriftveilClayReward
  ROUTE=4051
  CITY=4019
  ITEM=:UNOVA_QA_TM_BULLDOZE
  CONTACT=[21,5].freeze
  PAID="DRIFTVEIL_CHARGESTONE_BULLDOZE_DELIVERED".freeze

  def self.at?(map,point)
    $game_map && $game_map.map_id==map && $game_player && [$game_player.x,$game_player.y]==point
  end

  def self.field
    return nil if @busy || $DEBUG
    state=BlueUnovaFennelCut.regional_state
    return nil unless state && BlueRegions.local_achievements(state,"UNOVA").include?("QUAKE")
    events=state.fetch("field_events")
    records=events.fetch("UNOVA",[])
    events if records.include?(BlueUnovaDriftveilClay::WON) &&
      records.include?(BlueUnovaDriftveilPlasmaClimax::RELEASED)
  end

  def self.route_open?
    at?(CITY,[0,14]) && !field.nil?
  end

  def self.play
    return false unless at?(ROUTE,CONTACT) && $game_player.direction==8 && $bag
    events=field
    return false unless events
    marks=events.fetch("UNOVA",[])
    item=GameData::Item.try_get(ITEM)
    return false if marks.include?(PAID) || !item || !item.is_TM? || item.move!=:BULLDOZE
    @busy=true
    begin
      return false unless $bag.quantity(ITEM)>0 || $bag.add_all(ITEM,1)
      events["UNOVA"]=marks+[PAID]
      pbMessage("Clay: Pegue esta máquina de Bulldoze. O caminho da caverna é outro assunto.")
      true
    ensure
      @busy=false
    end
  end
end
