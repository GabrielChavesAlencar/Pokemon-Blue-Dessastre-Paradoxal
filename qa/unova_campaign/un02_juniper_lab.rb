# Ensaio isolado: nao altere a Pokedex nem as flags fora do laboratorio de Unova.
module BlueUnovaJuniperLab
  VISIT = BlueUnovaBiancaScene::VISIT
  DONE = "UNOVA_U07_JUNIPER_LAB_POKEDEX".freeze
  MAP = 4003
  APPROACH = [11,6].freeze
  MESSAGE = "Professora Juniper: Quero que vocês conheçam os Pokémon de Unova. Esta Pokédex vai ajudar.".freeze

  def self.play
    return false if @playing
    record=BlueUnovaBiancaScene.progress
    return false unless record && record[VISIT]==true && record[DONE].nil?
    return false unless $game_map && $game_map.map_id==MAP && $game_player &&
                        [$game_player.x,$game_player.y]==APPROACH && $game_player.direction==8
    return false unless $player && $player.respond_to?(:has_pokedex) && $player.respond_to?(:has_pokedex=)
    @playing=true
    begin
      pbMessage(MESSAGE)
      $player.has_pokedex=true unless $player.has_pokedex
      return false unless $player.has_pokedex==true
      record[DONE]=true
      true
    ensure
      @playing=false
    end
  end
end
