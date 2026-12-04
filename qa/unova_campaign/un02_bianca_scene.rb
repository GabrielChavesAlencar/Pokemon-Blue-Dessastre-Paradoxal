# Episodio BW1, em portugues, para a sobreposicao privada de Unova.
module BlueUnovaBiancaScene
  PREVIOUS = "UNOVA_U07_MOM_XTRANSCEIVER".freeze
  VISIT = "UNOVA_U07_VISIT_BIANCA_HOME".freeze
  HOUSE = 4078 # UR03 descartavel somente. Nao e ID de campanha.
  CUE = [7,5].freeze
  LINES = [
    "Pai da Bianca: Eu não quero que você saia em uma viagem tão perigosa.",
    "Bianca: Pai, eu também quero conhecer Unova. Eu já tomei a minha decisão.",
    "Bianca: Vamos ao laboratório da Professora Juniper."
  ].freeze

  def self.progress
    return nil unless $PokemonGlobal
    record=$PokemonGlobal.instance_variable_get(:@blue_unova_bw1_prologue)
    return nil unless record.is_a?(Hash) && record.keys.all? { |key| key.is_a?(String) }
    record
  end

  def self.completed?
    progress && progress[VISIT]==true
  end

  def self.play
    return false if @playing
    record=progress
    return false unless record && record[PREVIOUS]==true && record[VISIT].nil?
    return false unless $game_map && $game_map.map_id==HOUSE && $game_player &&
                        [$game_player.x,$game_player.y]==CUE
    @playing=true
    begin
      LINES.each { |line| pbMessage(line) }
      record[VISIT]=true
      true
    ensure
      @playing=false
    end
  end
end
