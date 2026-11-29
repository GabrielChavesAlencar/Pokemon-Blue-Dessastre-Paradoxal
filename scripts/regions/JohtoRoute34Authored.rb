# Used only when the authored Ilex/Route 34 overlay is mounted.
module BlueJohtoRoute34Authored
  GINA_TYPE = :BLUE_JOHTO_ROUTE34_GINA

  def self.gina(map_id)
    return false unless $game_map && $game_map.map_id == map_id &&
                        defined?(BlueJohtoGoldenrod)
    flags = BlueJohtoGoldenrod.progress
    return false unless flags && flags["ilex_passed"] && flags["ilex_authored_tree_cut"]
    if flags["route34_gina_defeated"]
      pbMessage(_INTL("Gina: Você já experimentou deixar seus Pokémon no Day Care?"))
      return false
    end
    unless defined?(TrainerBattle) && TrainerBattle.respond_to?(:start) &&
           defined?(GameData::Trainer) && GameData::Trainer.respond_to?(:exists?) &&
           GameData::Trainer.exists?(GINA_TYPE, "Gina", 0)
      pbMessage(_INTL("Gina: Ainda estou me preparando para batalhar."))
      return false
    end
    pbMessage(_INTL("Gina: Saiu da floresta agora? Vamos treinar antes de Goldenrod!"))
    return false unless TrainerBattle.start(GINA_TYPE, "Gina", 0) == true
    flags["route34_gina_defeated"] = true
    true
  end
end
