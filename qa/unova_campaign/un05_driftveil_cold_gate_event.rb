# Driftveil dock entrance and safe out of Cold Storage; no release in this slice.
module BlueUnovaDriftveilColdGate
  CITY=4019
  STORAGE=4015
  CLAY_STAND=[39,14].freeze
  CITY_DOOR=[15,31].freeze
  STORAGE_DOOR=[17,28].freeze
  CITY_RETURN=[15,30].freeze
  STORAGE_ARRIVAL=[17,27].freeze
  ARRIVED="DRIFTVEIL_ARRIVED_FROM_BRIDGE".freeze
  ASSIGNED="DRIFTVEIL_COLD_STORAGE_ASSIGNED".freeze
  ENTERED="DRIFTVEIL_COLD_STORAGE_ENTERED".freeze

  def self.at?(mid,pos)
    $game_map && $game_map.map_id==mid && $game_player && [$game_player.x,$game_player.y]==pos
  end

  def self.field
    return nil if $DEBUG || @dialogue
    state=BlueUnovaFennelCut.regional_state
    return nil unless state && BlueRegions.local_achievements(state,"UNOVA").include?("BOLT")
    all=state.fetch("field_events")
    all if all.fetch("UNOVA",[]).include?(ARRIVED)
  end

  def self.assign
    return false unless at?(CITY,CLAY_STAND) && $game_player.direction==8
    all=field
    return false unless all
    local=all.fetch("UNOVA",[])
    return false if local.include?(ASSIGNED)
    @dialogue=true
    begin
      pbMessage("Clay: Procurem a Equipe Plasma no Cold Storage, no fim da passagem dos armazéns.")
      all["UNOVA"]=local+[ASSIGNED]
      true
    ensure
      @dialogue=false
    end
  end

  def self.entry_open?
    return false unless at?(CITY,CITY_DOOR)
    all=field
    all && all.fetch("UNOVA",[]).include?(ASSIGNED)
  end

  # The last mark is only set at the actual arrival position after native transfer.
  def self.confirm
    return false unless at?(STORAGE,STORAGE_ARRIVAL)
    all=field
    return false unless all
    local=all.fetch("UNOVA",[])
    return false unless local.include?(ASSIGNED) && !local.include?(ENTERED)
    all["UNOVA"]=local+[ENTERED]
    true
  end
end
