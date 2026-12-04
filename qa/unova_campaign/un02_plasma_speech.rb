module BlueUnovaPlasmaSpeech
  PREVIOUS = BlueUnovaAccumulaCenter::DONE
  DONE = "UNOVA_U07_PLASMA_SPEECH".freeze
  CUE = [18,16].freeze
  LINES = [
    "Ghetsis: Devemos pensar com cuidado na relação entre pessoas e Pokémon.",
    "Ghetsis: O Team Plasma pede que reflitam: os Pokémon deveriam viver livres de seus treinadores."
  ].freeze

  def self.play
    return false if @playing
    state=BlueUnovaBiancaScene.progress
    return false unless state && state[PREVIOUS]==true && state[DONE].nil?
    return false unless $game_map && $game_map.map_id==4005 && $game_player &&
                        [$game_player.x,$game_player.y]==CUE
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
