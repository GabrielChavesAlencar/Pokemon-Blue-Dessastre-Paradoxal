module BlueUnovaNimbasaJuniper
  STAND=[20,3].freeze
  ITEM=:ULTRABALL
  COUNT=10
  DONE="ROUTE4_JUNIPER_NIMBASA_GATE_ULTRABALLS".freeze
  PREREQUISITES=%w[ROUTE4_BIANCA_CASTELIA_GATE_DEFEATED ROUTE4_CHEREN_DESERT_DEFEATED].freeze
  def self.local
    state=BlueUnovaFennelCut.regional_state
    return nil unless state && BlueRegions.local_achievements(state,"UNOVA").include?("INSECT")
    flags=state.fetch("field_events")
    flags if PREREQUISITES.all? { |key| flags.fetch("UNOVA",[]).include?(key) }
  end

  def self.at?(pos)
    return false unless $game_map && $game_map.map_id==4049 && $game_player
    [$game_player.x,$game_player.y]==pos
  end

  def self.gate_open?
    at?([21,0]) && local&.fetch("UNOVA",[])&.include?(DONE)
  end

  def self.play
    return false if @playing || $DEBUG || !at?(STAND) || $game_player.direction!=8 || !$bag ||
      !GameData::Item.exists?(ITEM)
    flags=local
    return false unless flags
    marks=flags.fetch("UNOVA",[])
    return false if marks.include?(DONE)
    @playing=true
    begin
      return false unless $bag.add_all(ITEM,COUNT)
      flags["UNOVA"]=marks+[DONE]
      pbMessage("Professora Juniper: Leve estas dez Ultra Balls. Elas vão ajudar nas próximas capturas.")
      true
    ensure
      @playing=false
    end
  end
end
