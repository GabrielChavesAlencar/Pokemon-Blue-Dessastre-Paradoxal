module BlueUnovaNacreneTheft
  WITNESS="NACRENE_DRAGON_SKULL_THEFT_WITNESSED".freeze
  BURGH="NACRENE_BURGH_PURSUIT_PLAN".freeze
  LENORA="NACRENE_LENORA_DEFEATED".freeze
  EXHIBIT=4
  MUSEUM=4037
  CITY=4035
  EXHIBIT_APPROACH=[15,15].freeze
  BURGH_APPROACH=[23,9].freeze

  def self.local
    state=BlueUnovaFennelCut.regional_state
    return nil unless state && BlueRegions.local_achievements(state,"UNOVA").include?("BASIC")
    state.fetch("field_events")
  end

  def self.at?(map,point)
    !$DEBUG && $game_map && $game_map.map_id==map && $game_player &&
      [$game_player.x,$game_player.y]==point && $game_player.direction==8
  end

  def self.witness
    return false if @running || !at?(MUSEUM,EXHIBIT_APPROACH)
    records=local
    return false unless records
    flags=records.fetch("UNOVA",[])
    exhibit=$game_map.events[EXHIBIT]
    return false unless exhibit && flags.include?(LENORA) && !flags.include?(WITNESS)
    @running=true
    begin
      pbMessage("Recruta Plasma: Levem a caveira. Não deixem ninguém passar!")
      pbMessage("Hawes: Roubaram a caveira de dragão! Precisamos avisar quem está lá fora.")
      exhibit.erase
      records["UNOVA"]=flags+[WITNESS]
      true
    ensure
      @running=false
    end
  end

  def self.plan
    return false if @running || !at?(CITY,BURGH_APPROACH)
    records=local
    return false unless records
    flags=records.fetch("UNOVA",[])
    return false unless flags.include?(LENORA) && flags.include?(WITNESS) && !flags.include?(BURGH)
    @running=true
    begin
      pbMessage("Burgh: Eles seguiram para a Floresta Pinwheel. Vou vigiar a saída enquanto você procura pela trilha.")
      records["UNOVA"]=flags+[BURGH]
      true
    ensure
      @running=false
    end
  end

  module ScratchMapHook
    def setup(*args)
      result=super
      records=BlueUnovaNacreneTheft.local
      if map_id==BlueUnovaNacreneTheft::MUSEUM && records &&
         records.fetch("UNOVA",[]).include?(BlueUnovaNacreneTheft::WITNESS)
        events[BlueUnovaNacreneTheft::EXHIBIT]&.erase
      end
      result
    end
  end
end
