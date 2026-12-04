module BlueUnovaAccumulaCenter
  DEMO = BlueUnovaCaptureTutorial::PROOF
  TUTORIAL = BlueUnovaCaptureTutorial::DONE
  DONE = "UNOVA_U07_ACCUMULA_CENTER_INTRO".freeze
  POSITION = [8,8].freeze
  LINES = [
    "Professora Juniper: Aqui você pode cuidar dos seus Pokémon antes de continuar.",
    "Professora Juniper: Aproveite para conhecer a praça de Accumula quando sair."
  ].freeze

  def self.play
    return false if @playing
    state=BlueUnovaBiancaScene.progress
    return false unless state && state[DEMO]==true && state[TUTORIAL]==true && state[DONE].nil?
    return false unless $game_map && $game_map.map_id==4006 && $game_player &&
                        [$game_player.x,$game_player.y]==POSITION && $game_player.direction==8
    @playing=true
    begin
      LINES.each { |line| pbMessage(line) }
      state[DONE]=true
      true
    ensure
      @playing=false
    end
  end
end
