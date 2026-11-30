# One regional Elm Aide gift. No venue or variant selected at load time.
module BlueJohtoVioletTogepi
  NAME = "JH_VIOLET_ELM_AIDE_TOGEPI".freeze

  def self.interact(mid, eid, x, y, sx, sy)
    return false unless defined?(BlueJohtoPilot) && defined?(BlueJohtoViolet) &&
                        $game_map && $game_map.map_id == mid && $game_player &&
                        $game_player.respond_to?(:pbFacingEvent)
    record = BlueJohtoPilot.regional_state
    flags = record && record["johto_pilot"]
    return false unless flags.is_a?(Hash) && !flags.frozen?
    npc = $game_map.events[eid]
    return false unless npc && npc.name == NAME && [npc.x, npc.y] == [x, y] &&
                        [$game_player.x, $game_player.y] == [sx, sy] &&
                        (x - sx).abs + (y - sy).abs == 1 &&
                        $game_player.pbFacingEvent(true).equal?(npc)
    unless flags["violet_falkner_defeated"] == true && BlueJohtoViolet.badge_earned?
      pbMessage(_INTL("Vou esperar sua vitória sobre Falkner antes de entregar a encomenda de Elm."))
      return false
    end
    key = "violet_elm_aide_togepi_received"
    if flags[key] == true
      pbMessage(_INTL("O professor Elm ficaria feliz em saber como está o ovo."))
      return false
    end
    return false if flags.key?(key)
    return false unless $player && $player.respond_to?(:party_full?) &&
                        defined?(GameData::Species) && GameData::Species.exists?(:TOGEPI) &&
                        respond_to?(:pbGenerateEgg, true)
    if $player.party_full?
      pbMessage(_INTL("Libere um espaço na sua equipe e volte para buscar o ovo."))
      return false
    end
    return false unless pbConfirmMessage(_INTL("Você aceita cuidar do ovo do professor Elm?"))
    return false if $player.party_full? || flags.key?(key)
    party = $player.party
    count = party.length
    return false unless pbGenerateEgg(:TOGEPI, _INTL("Recebido do ajudante de Elm em Violet.")) == true
    egg = party[count]
    return false unless party.length == count + 1 && egg && egg.egg? && egg.species == :TOGEPI
    flags[key] = true
    pbMessage(_INTL("O ajudante de Elm confiou um ovo a você!"))
    true
  end
end
