# The tour opens only the local gym threshold. The two outward doors stay unconditional.
module BlueUnovaNacreneHawes
  N_DONE="NACRENE_N_DEFEATED".freeze
  DONE="NACRENE_HAWES_TOUR".freeze
  STAND=[9,15].freeze
  LINES=[
    "Hawes: Bem-vindo ao Museu de Nacrene. Aqui guardamos vestígios de Pokémon de outras eras.",
    "Hawes: Este esqueleto é uma das peças mais visitadas. Na galeria também estudamos fósseis.",
    "Hawes: A biblioteca do ginásio fica no fundo do museu. A Lenora está por lá."
  ].freeze

  def self.local
    state=BlueUnovaFennelCut.regional_state
    return nil unless state && BlueRegions.local_achievements(state,"UNOVA").include?("TRIO")
    state.fetch("field_events").fetch("UNOVA",[])
  end

  def self.museum_open?
    $game_map && $game_map.map_id==4035 && local&.include?(N_DONE)
  end

  def self.library_open?
    $game_map && $game_map.map_id==4037 && local&.include?(N_DONE) && local.include?(DONE)
  end

  def self.play
    return false if @playing || $DEBUG || !$game_map || $game_map.map_id!=4037 ||
      !$game_player || [$game_player.x,$game_player.y]!=STAND || $game_player.direction!=8
    records=local
    return false unless records && records.include?(N_DONE) && !records.include?(DONE)
    @playing=true
    begin
      LINES.each { |line| pbMessage(line) }
      BlueUnovaFennelCut.regional_state.fetch("field_events")["UNOVA"]=records+[DONE]
      true
    ensure
      @playing=false
    end
  end
end
