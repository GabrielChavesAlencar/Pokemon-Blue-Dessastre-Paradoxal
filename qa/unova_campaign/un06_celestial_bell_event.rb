# BW1 rooftop cue: Skyla asks for the bell before offering a Gym challenge.
module BlueUnovaCelestialBell
  ASKED="CELESTIAL_SKYLA_ASKED_FOR_BELL".freeze
  RUNG="CELESTIAL_BELL_RUNG".freeze
  INVITED="MISTRALTON_SKYLA_GYM_INVITATION".freeze
  ARRIVED="MISTRALTON_ARRIVED_FROM_CHARGESTONE".freeze
  CUE="Skyla: Já ajudei o Pokémon. Agora que você chegou ao topo, gostaria de tocar o sino?"
  THANKS="Skyla: Obrigada por tocar o sino. Vou esperar você no ginásio de Mistralton."

  def self.field(at)
    return nil if @working || $DEBUG || !$game_map || $game_map.map_id!=4012 ||
      !$game_player || [$game_player.x,$game_player.y]!=at || $game_player.direction!=8
    state=BlueUnovaFennelCut.regional_state
    return nil unless state && BlueRegions.local_achievements(state,"UNOVA").include?("QUAKE")
    events=state.fetch("field_events")
    events if events.fetch("UNOVA",[]).include?(ARRIVED)
  end

  def self.ask
    events=field([12,8])
    return false unless events
    marks=events.fetch("UNOVA",[])
    return false if marks.include?(ASKED)
    @working=true
    begin
      pbMessage(CUE)
      events["UNOVA"]=marks+[ASKED]
      true
    ensure
      @working=false
    end
  end

  def self.ring
    events=field([9,6])
    return false unless events
    marks=events.fetch("UNOVA",[])
    return false unless marks.include?(ASKED) && !marks.include?(RUNG) && !marks.include?(INVITED)
    @working=true
    begin
      pbSEPlay("BlueUnovaCelestialBell")
      pbMessage(THANKS)
      events["UNOVA"]=marks+[RUNG,INVITED]
      true
    ensure
      @working=false
    end
  end
end
