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

  def self.mother
    status = flags
    return false unless status
    if status["letter_delivered"] == true
      pbMessage(_INTL("Mãe: Boa viagem! Siga pela floresta até Santalune."))
    elsif status["letter_received"] == true
      pbMessage(_INTL("Mãe: Uma carta do Professor Sycamore? Entendi. Boa viagem!"))
      status["letter_delivered"] = true
    else
      pbMessage(_INTL("Mãe: Os seus novos amigos estão esperando na praça de Aquacorde."))
    end
    true
  end

  def self.choose_starter(status)
    return false unless regional_state["initial"] == "KALOS" &&
                        !status.key?("starter") && $player &&
                        $player.party.empty? && defined?(GameData::Species)
    species = STARTERS.map { |id| GameData::Species.try_get(id) }
    return false if species.any?(&:nil?)
    options = species.map(&:name) << _INTL("Agora não")
    selected = pbMessage(_INTL("Qual Pokémon vai acompanhar você?"), options, -1)
    return false unless selected.is_a?(Integer) && selected.between?(0, STARTERS.length - 1)
    chosen = STARTERS.fetch(selected)
    return false unless pbConfirmMessage(_INTL("Escolher {1}?", species.fetch(selected).name))
    return false unless $player.party.empty? && pbAddPokemonSilent(chosen, 5)
    status["starter"] = chosen.to_s
    true
  end

  def self.aquacorde_plaza
    state = regional_state
    status = flags
    return false unless state && status && defined?($player) && $player
    if status["letter_delivered"] == true
      pbMessage(_INTL("Seus amigos: Nos vemos na Rota 2!"))
      return false
    elsif status["letter_received"] == true
      pbMessage(_INTL("Seus amigos: Sua mãe espera a carta em Vaniville."))
      return false
    end
    if state["initial"] == "KALOS" && !status.key?("starter") && $player.party.empty?
      return false unless choose_starter(status)
    end
    unless has_partner?
      pbMessage(_INTL("Seus amigos: Você vai precisar de um Pokémon capaz de batalhar para seguir."))
      return false
    end
    # The letter is a Kalos story flag, not a new global item or an item
    # borrowed from another campaign. Visitor teams are never replaced.
    pbMessage(_INTL("Seus amigos: O Professor Sycamore pediu para levar esta carta à sua mãe."))
    status["letter_received"] = true
    true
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
