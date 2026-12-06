# The original Route 34 service uses native Essentials DayCare/DayCareSlot.
# Do not read or replace $PokemonGlobal.day_care: that is the other facility.
module BlueJohtoDayCare
  SAVE_KEY = :@blue_johto_route34_day_care

  def self.story
    return nil unless defined?(BlueJohtoGoldenrod)
    flags = BlueJohtoGoldenrod.progress
    flags if flags && flags["ilex_passed"] == true && flags["ilex_authored_tree_cut"] == true
  end

  def self.context(map_id)
    story && $game_map && $game_map.map_id == map_id
  end

  def self.facility(create = false)
    return nil unless defined?(DayCare) && $PokemonGlobal
    previous = $PokemonGlobal.instance_variable_get(SAVE_KEY)
    return previous if previous.is_a?(DayCare)
    return nil if !previous.nil? || !create
    fresh = DayCare.new
    $PokemonGlobal.instance_variable_set(SAVE_KEY, fresh)
    fresh
  end

  def self.on_step
    return unless story
    daycare = facility
    daycare.update_on_step_taken if daycare && daycare.count > 0
  end

  def self.pick(prompt, options)
    return nil if options.empty?
    idx = pbMessage(prompt, options + [_INTL("Voltar")], options.length)
    idx if idx.is_a?(Integer) && idx >= 0 && idx < options.length
  end

  def self.usable?(pokemon)
    pokemon && pokemon.respond_to?(:able?) && pokemon.able?
  end

  def self.can_deposit?(party, index)
    candidate = party[index]
    candidate && !candidate.egg? && !candidate.shadowPokemon? &&
      party.each_with_index.any? { |member, i| i != index && usable?(member) }
  end

  def self.deposit(daycare)
    return false if daycare.egg_generated
    slot = daycare.slots.find { |x| !x.filled? }
    return false unless slot
    party = $player.party
    choices = party.each_index.filter_map { |i| [i, party[i]] if can_deposit?(party, i) }
    if choices.empty?
      pbMessage(_INTL("Deixe ao menos um Pokémon em condições de batalhar com você."))
      return false
    end
    choice = pick(_INTL("Qual Pokémon você quer deixar na creche?"),
                  choices.map { |_i, pokemon| pokemon.name })
    return false if choice.nil?
    index, pokemon = choices[choice]
    return false unless party[index].equal?(pokemon) && pbConfirmMessage(_INTL("Deixar {1} aos nossos cuidados?", pokemon.name))
    return false unless party[index].equal?(pokemon) && can_deposit?(party, index) && !slot.filled?
    # Reuse native slot handling; the selected party member is moved, not
    # cloned or transferred into the pre-existing facility's slots.
    begin
      slot.deposit(pokemon)
    rescue StandardError
      slot.reset if slot.pokemon.equal?(pokemon)
      raise
    end
    party.delete_at(index)
    daycare.reset_egg_counters
    pbMessage(_INTL("{1} ficará aqui até você voltar.", pokemon.name))
    true
  end

  def self.withdraw(daycare)
    return false if daycare.egg_generated
    if $player.party_full?
      pbMessage(_INTL("Sua equipe está cheia. Libere espaço para retirar um Pokémon."))
      return false
    end
    choices = daycare.slots.filter_map { |slot| [slot, slot.pokemon, slot.cost] if slot.filled? }
    choice = pick(_INTL("Qual Pokémon você quer buscar?"),
                  choices.map { |slot, _pokemon, _cost| slot.choice_text })
    return false if choice.nil?
    slot, pokemon, cost = choices[choice]
    return false unless slot.pokemon.equal?(pokemon) && slot.cost == cost
    unless $player.money >= cost
      pbMessage(_INTL("Você precisa de {1} para buscar {2}.", cost, pokemon.name))
      return false
    end
    return false unless pbConfirmMessage(_INTL("Buscar {1} por {2}?", pokemon.name, cost))
    return false if $player.party_full? || $player.money < cost ||
                    !slot.pokemon.equal?(pokemon) || slot.cost != cost
    cash_before = $player.money
    $player.money = cash_before - cost
    begin
      $player.party.push(pokemon)
    rescue StandardError
      $player.money = cash_before
      raise
    end
    slot.reset
    daycare.reset_egg_counters
    pbMessage(_INTL("{1} voltou para sua equipe.", pokemon.name))
    true
  end

  def self.egg(daycare)
    return false unless daycare.egg_generated && daycare.count == 2
    if $player.party_full?
      pbMessage(_INTL("Sua equipe está cheia. Guardaremos o ovo até você voltar."))
      return false
    end
    return false unless pbConfirmMessage(_INTL("Quer levar o ovo agora?"))
    return false if $player.party_full? || !daycare.egg_generated
    egg = daycare.generate_egg
    return false unless egg
    $player.party.push(egg)
    daycare.reset_egg_counters
    pbMessage(_INTL("Você recebeu um ovo da Creche de Johto!"))
    true
  end

  def self.explain(map_id)
    return false unless context(map_id)
    pbMessage(_INTL("Deixe até dois Pokémon. A retirada é cobrada pelos níveis ganhos. Se houver um ovo, busque-o antes de retirar os pais."))
    true
  end

  def self.status(daycare)
    if daycare.count < 2
      pbMessage(_INTL("Pokémon na creche: {1} de 2.", daycare.count))
      return true
    end
    messages = [
      _INTL("Estes Pokémon não parecem compatíveis."),
      _INTL("Estes Pokémon estão se conhecendo."),
      _INTL("Estes Pokémon se dão bem."),
      _INTL("Estes Pokémon se dão muito bem!")
    ]
    pbMessage(messages[daycare.get_compatibility] || messages[0])
    true
  end

  def self.service(map_id)
    return false unless context(map_id) && $player
    daycare = facility(true)
    return false unless daycare
    labels, actions = [], []
    if daycare.egg_generated
      labels << _INTL("Buscar ovo")
      actions << :egg
    else
      if daycare.slots.any? { |slot| !slot.filled? }
        labels << _INTL("Deixar Pokémon")
        actions << :deposit
      end
      if daycare.count > 0
        labels << _INTL("Retirar Pokémon")
        actions << :withdraw
      end
    end
    labels << _INTL("Ver como estão")
    actions << :status
    choice = pick(_INTL("Bem-vindo à Creche de Johto! Como podemos ajudar?"), labels)
    return false if choice.nil? || !context(map_id)
    story["route34_daycare_met"] = true
    public_send(actions[choice], daycare)
  end
end

if defined?(EventHandlers) && EventHandlers.respond_to?(:add)
  EventHandlers.add(:on_player_step_taken, :blue_johto_route34_day_care,
                    proc { BlueJohtoDayCare.on_step })
end
