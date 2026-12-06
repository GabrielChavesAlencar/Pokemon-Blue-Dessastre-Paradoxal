# Event handlers for the opening route only. Loading this module does not
# register a global hook, change the starter menu, or activate the region.
module BlueKalosOpening
  STARTERS = [:CHESPIN, :FENNEKIN, :FROAKIE].freeze

  def self.regional_state
    return nil unless defined?($PokemonGlobal) && $PokemonGlobal &&
                      $PokemonGlobal.respond_to?(:blue_regions)
    state = $PokemonGlobal.blue_regions
    return nil unless state.is_a?(Hash) && state["version"] == 1 &&
                      state["current"] == "KALOS"
    state
  end

  def self.flags
    state = regional_state
    return nil unless state
    state["kalos_opening"] = {} unless state.key?("kalos_opening")
    record = state["kalos_opening"]
    record.is_a?(Hash) ? record : nil
  end

  def self.has_partner?
    defined?($player) && $player &&
      $player.party.any? { |pkmn| !pkmn.egg? && !pkmn.fainted? }
  end

  # MapID Lab's fixed role IDs; legacy low aliases still require the active
  # authored page and exact physical event. Event #101 is reused in the
  # bedroom area, Aquacorde and Route 2, so its number alone proves nothing.
  OPENING_CONTACTS = {
    mother: [5001, 101, "KALOS_MOTHER", 5, 3].freeze,
    aquacorde_plaza: [5004, 101, "KALOS_PLAZA_STARTER", 10, 9].freeze
  }.freeze

  def self.opening_contact(action)
    spec = OPENING_CONTACTS[action]
    state, status, map, actor, player = regional_state, flags, $game_map, $game_player, $player
    return nil unless spec && state && status && player && player.respond_to?(:party) &&
                      player.party.is_a?(Array) && map && map.respond_to?(:map_id) &&
                      map.respond_to?(:events) && actor && actor.respond_to?(:pbFacingEvent)
    high_id, number, name, x, y = spec
    id = map.map_id
    return nil unless id.is_a?(Integer) && (id.between?(1, 999) || id == high_id)
    events = map.events
    return nil unless events.is_a?(Hash)
    event = events[number]
    return nil unless event && event.id == number && event.map_id == id && event.name == name &&
                      [event.x, event.y] == [x, y] && actor.pbFacingEvent(true).equal?(event) &&
                      event.respond_to?(:list) && event.list.is_a?(Array)
    commands = event.list.map { |command| [command.code, command.parameters] }
    return nil unless commands == [[355, ["BlueKalosOpening.#{action}"]], [0, []]]
    [state, status, map, actor, player, player.party, event]
  end

  def self.same_opening_contact?(action, original)
    live = opening_contact(action)
    live && live.zip(original).all? { |now, first| now.equal?(first) }
  end

  def self.mother
    action = :mother
    context = opening_contact(action)
    return false unless context
    _, status = context
    if status["letter_delivered"] == true
      pbMessage(_INTL("Mãe: Boa viagem! Siga pela floresta até Santalune."))
    elsif status["letter_received"] == true
      pbMessage(_INTL("Mãe: Uma carta do Professor Sycamore? Entendi. Boa viagem!"))
      return false unless same_opening_contact?(action, context) && status["letter_received"] == true
      status["letter_delivered"] = true
    else
      pbMessage(_INTL("Mãe: Os seus novos amigos estão esperando na praça de Aquacorde."))
    end
    true
  end

  def self.chosen_starter?(status)
    STARTERS.any? { |id| status["starter"] == id.to_s }
  end

  def self.choose_starter(context)
    action = :aquacorde_plaza
    state, status, _, _, _, party = context
    return false unless state["initial"] == "KALOS" && !status.key?("starter") &&
                        party.empty? && defined?(GameData::Species)
    species = STARTERS.map { |id| GameData::Species.try_get(id) }
    return false if species.any?(&:nil?)
    options = species.map(&:name) << _INTL("Agora não")
    selected = pbMessage(_INTL("Qual Pokémon vai acompanhar você?"), options, -1)
    return false unless selected.is_a?(Integer) && selected.between?(0, STARTERS.length - 1) &&
                        same_opening_contact?(action, context) && party.empty? && !status.key?("starter")
    chosen = STARTERS.fetch(selected)
    return false unless pbConfirmMessage(_INTL("Escolher {1}?", species.fetch(selected).name))
    return false unless same_opening_contact?(action, context) && party.empty? && !status.key?("starter") &&
                        pbAddPokemonSilent(chosen, 5)
    return false unless same_opening_contact?(action, context) && party.length == 1 &&
                        party.first.respond_to?(:species) && party.first.species == chosen && has_partner? &&
                        !status.key?("starter")
    status["starter"] = chosen.to_s
    true
  end
  private_class_method :choose_starter

  def self.aquacorde_plaza
    return false if @plaza_open
    action = :aquacorde_plaza
    context = opening_contact(action)
    return false unless context
    state, status = context
    @plaza_open = true
    begin
      if status["letter_delivered"] == true
        pbMessage(_INTL("Seus amigos: Nos vemos na Rota 2!"))
        return false
      elsif status["letter_received"] == true
        pbMessage(_INTL("Seus amigos: Sua mãe espera a carta em Vaniville."))
        return false
      end
      if state["initial"] == "KALOS" && !chosen_starter?(status)
        return false unless choose_starter(context)
      end
      unless has_partner?
        pbMessage(_INTL("Seus amigos: Você vai precisar de um Pokémon capaz de batalhar para seguir."))
        return false
      end
      # Local receipt only. Visitor teams are never replaced. Previously
      # recorded progress still works; do not rewrite saves on opening.
      pbMessage(_INTL("Seus amigos: O Professor Sycamore pediu para levar esta carta à sua mãe."))
      return false unless same_opening_contact?(action, context) && has_partner? &&
                          (state["initial"] != "KALOS" || chosen_starter?(status))
      status["letter_received"] = true
      true
    ensure
      @plaza_open = false
    end
  end

  def self.route2_open?
    status = flags
    status && status["letter_delivered"] == true && has_partner?
  end

  def self.route2_blocked
    status = flags
    return unless status
    pbMessage(status["letter_delivered"] == true ?
      _INTL("Leve um Pokémon capaz de batalhar antes de seguir.") :
      _INTL("Leve a carta do professor à sua mãe, em Vaniville, antes de seguir."))
  end

  def self.route2_supplies
    status = flags
    return false unless status && route2_open?
    if status["route2_balls"] == true
      pbMessage(_INTL("Procure Pokémon nas áreas de grama alta."))
      return false
    end
    pbMessage(_INTL("Enfraqueça o Pokémon selvagem antes de jogar uma Poké Bola."))
    return false unless pbReceiveItem(:POKEBALL, 10)
    status["route2_balls"] = true
    true
  end

  def self.supply_shop(item)
    return false unless flags && [:POKEBALL, :POTION].include?(item)
    pbPokemonMart([item])
    true
  end

  def self.aquacorde_heal
    return false unless flags && defined?($player) && $player && !$player.party.empty?
    $player.heal_party
    pbMessage(_INTL("Seus Pokémon descansaram e recuperaram a energia!"))
    true
  end

  def self.santalune_heal
    return false unless flags && defined?($player) && $player && !$player.party.empty?
    return false unless pbConfirmMessage(_INTL("Descansar seus Pokémon?"))
    $player.heal_party
    # Called only by the actual Center map event during future integration.
    # The separate regional blackout adapter must still support Kalos.
    pbSetPokemonCenter
    pbMessage(_INTL("Seus Pokémon estão recuperados!"))
    true
  end
end
