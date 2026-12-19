# This is the optional reception, not a competition or venue in play.
module BlueJohtoPokeathlonDesk
  KEY = "pokeathlon_practice_member"

  def self.context(map_id)
    return nil unless map_id.is_a?(Integer) && defined?(BlueJohtoGoldenrod) && $game_map && $game_map.map_id == map_id
    flags = BlueJohtoGoldenrod.progress
    flags if flags && flags["ilex_passed"] == true
  end

  def self.identity(pokemon)
    return nil unless pokemon && pokemon.respond_to?(:personalID) && pokemon.respond_to?(:owner)
    personal = pokemon.personalID
    owner_id = pokemon.owner.id if pokemon.owner && pokemon.owner.respond_to?(:id)
    return nil unless personal.is_a?(Integer) && personal >= 0 && owner_id.is_a?(Integer)
    {"pokemon_id" => personal, "owner_id" => owner_id}
  end

  def self.rules(map_id)
    return false unless context(map_id)
    pbMessage(_INTL("Aqui você pode montar uma ficha de treino. A recepção não inscreve em provas nem distribui pontos."))
    true
  end

  def self.register(map_id)
    flags = context(map_id)
    player = $player
    return false unless flags && !flags.frozen? && player
    choices = player.party.filter_map do |pokemon|
      key = identity(pokemon)
      [pokemon, key] if key && pokemon.respond_to?(:able?) && pokemon.able?
    end
    if choices.empty?
      pbMessage(_INTL("Traga um Pokémon em condições de treinar para montar sua ficha."))
      return false
    end
    names = choices.map { |pokemon, _| _INTL("{1} (Nv. {2})", pokemon.name, pokemon.level) }
    n = pbMessage(_INTL("Qual Pokémon você quer acompanhar nos treinos?"),
                  names + [_INTL("Voltar")], names.length)
    return false unless n.is_a?(Integer) && n >= 0 && n < choices.length
    chosen, key = choices[n]
    return false unless valid_selection?(map_id, flags, player, chosen, key)
    return false unless pbConfirmMessage(_INTL("Registrar {1} na ficha de treino?", chosen.name))
    return false unless valid_selection?(map_id, flags, player, chosen, key)
    flags[KEY] = key
    pbMessage(_INTL("Ficha salva: {1}. Consulte o quadro de treino para rever os dados.", chosen.name))
    true
  end

  def self.valid_selection?(map_id, flags, player, chosen, key)
    context(map_id).equal?(flags) && !flags.frozen? && $player.equal?(player) &&
      player.party.any? { |pokemon| pokemon.equal?(chosen) } && chosen.able? && identity(chosen) == key
  end
  private_class_method :valid_selection?

  def self.card(map_id)
    flags = context(map_id)
    return false unless flags && $player
    receipt = flags[KEY]
    unless receipt.is_a?(Hash)
      pbMessage(_INTL("Ainda não há ficha de treino. Procure a recepção."))
      return false
    end
    pokemon = $player.party.find { |candidate| identity(candidate) == receipt }
    unless pokemon
      pbMessage(_INTL("O Pokémon registrado não está na sua equipe. Você pode trocar a ficha na recepção."))
      return false
    end
    # Report real battle stats, not fabricated Pokéathlon performance stats.
    pbMessage(_INTL("Ficha: {1}, Nv. {2}. Velocidade {3} / Ataque {4} / Defesa {5} / PS máx. {6}.",
                    pokemon.name, pokemon.level, pokemon.speed, pokemon.attack,
                    pokemon.defense, pokemon.totalhp))
    true
  end

  def self.service(map_id)
    return false unless context(map_id)
    action = pbMessage(_INTL("Bem-vindo à recepção do Pokéathlon. O que você quer fazer?"),
                       [_INTL("Escolher Pokémon"), _INTL("Ver ficha"), _INTL("Como funciona"), _INTL("Voltar")], 3)
    case action
    when 0 then register(map_id)
    when 1 then card(map_id)
    when 2 then rules(map_id)
    else false
    end
  end
end
