# Optional, physical reward at a reviewed existing Azalea kiln only.
module BlueJohtoAzaleaCharcoal
  def self.interact(map_id, event_id, x, y, stand_x, stand_y)
    return false unless defined?(BlueJohtoPilot) && defined?(BlueJohtoGoldenrod) &&
                        $game_map && $game_map.map_id == map_id && $game_player &&
                        $game_player.respond_to?(:pbFacingEvent)
    record = BlueJohtoPilot.regional_state
    flags = record && record["johto_pilot"]
    return false unless flags.is_a?(Hash) && !flags.frozen?
    npc = $game_map.events[event_id]
    return false unless npc && npc.id == event_id && [npc.x, npc.y] == [x, y] &&
                        [$game_player.x, $game_player.y] == [stand_x, stand_y] &&
                        (x - stand_x).abs + (y - stand_y).abs == 1 &&
                        $game_player.pbFacingEvent(true).equal?(npc)
    script = "BlueJohtoAzaleaCharcoal.interact(#{map_id},#{event_id},#{x},#{y},#{stand_x},#{stand_y})"
    commands = npc.list
    return false unless commands.is_a?(Array) && commands.length == 2 && commands.all? &&
                        commands[0].code == 355 && commands[0].parameters == [script] &&
                        commands[1].code == 0
    unless flags["ilex_entered"] == true && flags["ilex_cut_rewarded"] == true &&
           BlueJohtoGoldenrod.forest_puzzle_complete?
      pbMessage(_INTL("A oficina está esperando o aprendiz e os Farfetch'd voltarem da floresta."))
      return false
    end
    if flags["azalea_kiln_charcoal_received"] == true
      pbMessage(_INTL("Quando um Pokémon segura o carvão, seus golpes de fogo ganham força."))
      return false
    end
    return false if flags.key?("azalea_kiln_charcoal_received")
    return false unless defined?(GameData::Item) && GameData::Item.respond_to?(:try_get) &&
                        $bag && $bag.respond_to?(:add_all)
    charcoal = GameData::Item.try_get(:CHARCOAL)
    return false unless charcoal && charcoal.id == :CHARCOAL
    unless $bag.add_all(:CHARCOAL, 1) == true
      pbMessage(_INTL("Sua Bolsa está cheia. Vou guardar o presente para quando você voltar."))
      return false
    end
    # Native add_all and this existing regional ledger write precede dialog.
    flags["azalea_kiln_charcoal_received"] = true
    pbMessage(_INTL("Obrigado por resgatar os Farfetch'd. Você recebeu {1}!", charcoal.name))
    true
  end
end
