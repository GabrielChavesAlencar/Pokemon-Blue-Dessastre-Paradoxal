# BW1 Cold Storage ending and Driftveil parley. No doors or badge granted here.
module BlueUnovaDriftveilPlasmaClimax
  CHEREN_POINT=[27,5].freeze
  CLAY_POINT=[29,5].freeze
  GHETSIS_POINT=[29,9].freeze
  REPORTED="COLD_STORAGE_CHEREN_FOUR_REPORTED".freeze
  CUSTODY="COLD_STORAGE_CLAY_TOOK_CUSTODY".freeze
  RELEASED="DRIFTVEIL_GHETSIS_RELEASED_TEAM".freeze

  def self.field(mid,where)
    return nil if @working || $DEBUG || !$game_map || $game_map.map_id!=mid ||
      !$game_player || [$game_player.x,$game_player.y]!=where || $game_player.direction!=8
    state=BlueUnovaFennelCut.regional_state
    return nil unless state && BlueRegions.local_achievements(state,"UNOVA").include?("BOLT")
    events=state.fetch("field_events")
    local=events.fetch("UNOVA",[])
    events if [BlueUnovaDriftveilColdGate::ENTERED,BlueUnovaColdStorageContainer::FOUND].all? { |f| local.include?(f) }
  end

  def self.add(events,required,mark,lines)
    return false unless events
    marks=events.fetch("UNOVA",[])
    return false unless required.all? { |f| marks.include?(f) } && !marks.include?(mark)
    @working=true
    begin
      lines.each { |line| pbMessage(line) }
      events["UNOVA"]=marks+[mark]
      true
    ensure
      @working=false
    end
  end

  def self.report
    needed=[BlueUnovaColdStorageContainer::CLEARED]+BlueUnovaColdStorageBW1::PARTIES.keys.map do |key|
      BlueUnovaColdStorageContainer.flag(key)
    end
    add(field(4015,CHEREN_POINT),needed,REPORTED,
      ["Cheren: Você venceu quatro e eu venci os outros quatro. Agora podemos falar com Clay."])
  end

  def self.take_custody
    add(field(4015,CLAY_POINT),[REPORTED],CUSTODY,
      ["Clay: Pessoal, levem Zinzolin e os recrutas. Vou esperar vocês na entrada do ginásio."])
  end

  def self.release
    add(field(4019,GHETSIS_POINT),[REPORTED,CUSTODY],RELEASED,
      ["Ghetsis: Deixe que minha equipe vá embora, Clay.", "Clay: Podem ir. Depois conversamos no ginásio."])
  end
end
