# Source-only Ambrette and Route 8 callbacks, no global menu or event hooks.
module BlueKalosAmbrette
  FOSSILS = { :JAWFOSSIL => :TYRUNT, :SAILFOSSIL => :AMAURA }.freeze
  REFUND = "ambrette_fossil_refund_due".freeze
  AERODACTYLITE = :AERODACTYLITE
  STONE_RECEIPT = "ambrette_aerodactylite_received".freeze
  LAB_RESTORE_CONTACT = [5070, 701, "KALOS_FOSSIL_ASSISTANT", 8, 4].freeze


  def self.flags
    return nil unless defined?(BlueKalosConnecting)
    BlueKalosConnecting.flags
  end

  def self.cliff_sign
    return unless flags
    pbMessage(_INTL("Pela encosta sul, você chega a Ambrette. A passagem da caverna leva de volta à Rota 7."))
  end

  def self.town_guide
    return unless flags
    pbMessage(_INTL("O laboratório restaura fósseis. Desça pelo aquário para chegar à praia da Rota 8."))
  end

  def self.coast_sign
    return unless flags
    pbMessage(_INTL("A escada do aquário leva de volta a Ambrette. O trecho rumo a Cyllage ainda está fechado."))
  end

  def self.old_rod
    local = flags
    return false unless local && defined?($bag) && $bag &&
                        GameData::Item.try_get(:OLDROD)
    if local["ambrette_rod_received"] == true || $bag.has?(:OLDROD)
      pbMessage(_INTL("Pescador: Você já tem uma Vara Velha. Experimente pescar em água calma."))
      return false
    end
    return false unless pbReceiveItem(:OLDROD)
    local["ambrette_rod_received"] = true
    true
  end

  def self.fossil_refund(local, bag, fossil)
    # Usually the attempted consumption has just freed this exact space.
    # If a plugin prevents the immediate return, preserve a local claim.
    if bag.add(fossil, 1)
      local.delete(REFUND)
      true
    else
      local[REFUND] = fossil.to_s
      false
    end
  end

  def self.aerodactylite_known?(player, bag, storage, global)
    stone = AERODACTYLITE
    return true if bag.has?(stone) || player.party.any? { |mon| mon && mon.item_id == stone }
    # RegionalStorage can create a new regional box merely by being read.
    # Only inspect the already-open native, nonregional store; otherwise
    # withhold the optional donation without affecting fossil restoration.
    return true unless defined?(PokemonStorage) && storage.instance_of?(PokemonStorage) &&
                       global && global.respond_to?(:pcItemStorage)
    pc = global.pcItemStorage
    return true if pc && (!pc.respond_to?(:quantity) || pc.quantity(stone) > 0)
    storage.maxBoxes.times.any? do |box|
      storage.maxPokemon(box).times.any? do |slot|
        mon = storage[box, slot]
        mon && mon.item_id == stone
      end
    end
  end

  def self.aerodactylite_available?(local, player, bag, storage, global)
    return false unless local && flags.equal?(local) && !local.key?(REFUND) &&
                        !local.key?(STONE_RECEIPT) && defined?(BlueKalosGlittering) &&
                        BlueKalosGlittering.ready? && BlueKalosGlittering.flags.equal?(local)
    flare_wins = %w[glittering_flare_entrance glittering_flare_lower glittering_flare_pair]
    return false unless flare_wins.all? { |key| local[key] == true }
    return false unless FOSSILS.keys.any? { |id| id.to_s == local["glittering_fossil"] }
    return false unless player && bag && defined?(GameData::Item) && defined?(GameData::Species) &&
                        GameData::Species.respond_to?(:get_species_form)
    item = GameData::Item.try_get(AERODACTYLITE)
    return false unless item && item.id == AERODACTYLITE && GameData::Species.try_get(:AERODACTYL)
    form = GameData::Species.get_species_form(:AERODACTYL, 1)
    return false unless form && form.species == :AERODACTYL && form.form == 1 &&
                        form.respond_to?(:mega_stone) && form.mega_stone == AERODACTYLITE
    !aerodactylite_known?(player, bag, storage, global)
  end

  def self.lab_contact
    local, map, actor, player, bag = flags, $game_map, $game_player, $player, $bag
    return nil unless local && map && map.respond_to?(:map_id) && map.respond_to?(:events) &&
                      actor && actor.respond_to?(:pbFacingEvent) && actor.respond_to?(:x) && actor.respond_to?(:y) &&
                      player && player.respond_to?(:party) && player.respond_to?(:party_full?) &&
                      bag && bag.respond_to?(:quantity)
    owner, id, name, x, y = LAB_RESTORE_CONTACT
    mid = map.map_id
    # Historic independently mounted Kalos fixtures use small IDs but still
    # need the exact local event/page; never accept another regional block.
    return nil unless mid.is_a?(Integer) && (mid == owner || mid.between?(1, 999))
    events = map.events
    return nil unless events.is_a?(Hash)
    event, party = events[id], player.party
    return nil unless event && event.id == id && event.map_id == mid && event.name == name &&
                      [event.x, event.y] == [x, y] && actor.pbFacingEvent(true).equal?(event) &&
                      event.respond_to?(:list) && event.list.is_a?(Array) && party.is_a?(Array)
    ops = event.list.map { |command| [command.code, command.parameters] }
    return nil unless ops == [[355, ["BlueKalosAmbrette.lab_restore"]], [0, []]]
    [local, map, actor, player, event, party, bag, [actor.x, actor.y]]
  end

  def self.same_lab_contact?(original, members)
    current = lab_contact
    return false unless current && current.last == original.last &&
                        current[0...-1].zip(original[0...-1]).all? { |a, b| a.equal?(b) }
    party = current[5]
    party.length == members.length && party.zip(members).all? { |a, b| a.equal?(b) }
  end

  def self.lab_service_choice(local, player, bag, contact, members)
    map, storage, global = $game_map, $PokemonStorage, $PokemonGlobal
    return :restore unless map && aerodactylite_available?(local, player, bag, storage, global)
    return false if @stone_dialog
    @stone_dialog = true
    begin
      choices = [_INTL("Restaurar um fóssil"), _INTL("Conversar sobre Aerodactylite"), _INTL("Voltar")]
      choice = pbMessage(_INTL("Pesquisador: Como posso ajudar?"), choices, -1)
      return :restore if choice == 0
      return false unless choice == 1
      item = GameData::Item.try_get(AERODACTYLITE)
      return false unless item && pbConfirmMessage(_INTL("Pesquisador: Quer levar {1}?", item.name))
      return false unless same_lab_contact?(contact, members) && $game_map.equal?(map) &&
                          $PokemonStorage.equal?(storage) && $PokemonGlobal.equal?(global) &&
                          aerodactylite_available?(local, player, bag, storage, global)
      return false unless pbReceiveItem(AERODACTYLITE)
      return false unless flags.equal?(local) && $bag.equal?(bag) &&
                          !local.key?(STONE_RECEIPT) && bag.has?(AERODACTYLITE)
      local[STONE_RECEIPT] = true
      true
    ensure
      @stone_dialog = false
    end
  end

  def self.lab_restore
    return false if @lab_active || @stone_dialog
    contact = lab_contact
    return false unless contact
    local, player, party, bag = contact.values_at(0, 3, 5, 6)
    members = party.dup
    @lab_active = true
    begin
      if local.key?(REFUND)
        fossil = FOSSILS.keys.find { |key| key.to_s == local[REFUND] }
        return false unless fossil && GameData::Item.try_get(fossil)
        reimbursed = fossil_refund(local, bag, fossil)
        pbMessage(reimbursed ? _INTL("Seu fóssil foi devolvido.") :
                                _INTL("Abra espaço na Bolsa para receber seu fóssil."))
        return reimbursed
      end
      action = lab_service_choice(local, player, bag, contact, members)
      return action unless action == :restore
      return false unless same_lab_contact?(contact, members)
      quantities = FOSSILS.keys.to_h { |id| [id, bag.quantity(id)] }
      available = FOSSILS.keys.select do |fossil|
        quantities.fetch(fossil) > 0 && GameData::Item.try_get(fossil) &&
          GameData::Species.try_get(FOSSILS.fetch(fossil))
      end
      if available.empty?
        pbMessage(_INTL("Pesquisador: Traga um Fóssil Mandíbula ou um Fóssil Vela da Caverna Cintilante."))
        return false
      end
      if player.party_full?
        pbMessage(_INTL("Pesquisador: Deixe uma vaga livre na equipe antes de restaurar um fóssil."))
        return false
      end
      options = available.map { |fossil| GameData::Item.get(fossil).name } << _INTL("Cancelar")
      choice = pbMessage(_INTL("Qual fóssil deseja restaurar?"), options, -1)
      return false unless choice.is_a?(Integer) && choice.between?(0, available.length - 1)
      fossil = available.fetch(choice)
      species = FOSSILS.fetch(fossil)
      return false unless same_lab_contact?(contact, members) && !player.party_full? &&
                          bag.quantity(fossil) == quantities.fetch(fossil)
      name = GameData::Species.get(species).name
      return false unless pbConfirmMessage(_INTL("Restaurar {1}?", name))
      return false unless same_lab_contact?(contact, members) && !player.party_full? &&
                          bag.quantity(fossil) == quantities.fetch(fossil)
      # Creating the Pokémon before removing the fossil makes lookup/generation
      # failures non-destructive. The native party-only API never sends it to a Box.
      restored = Pokemon.new(species, 20)
      return false unless same_lab_contact?(contact, members) && !player.party_full? &&
                          bag.quantity(fossil) == quantities.fetch(fossil)
      return false unless bag.remove(fossil, 1)
      begin
        pbAddToPartySilent(restored)
      ensure
        fossil_refund(local, bag, fossil) unless party.any? { |member| member.equal?(restored) }
      end
      unless party.any? { |member| member.equal?(restored) }
        pbMessage(local.key?(REFUND) ? _INTL("Restauro interrompido. Volte para recuperar o fóssil.") :
                                      _INTL("Restauro interrompido. Seu fóssil foi devolvido."))
        return false
      end
      pbMessage(_INTL("O Laboratório de Ambrette restaurou {1}!", name))
      true
    ensure
      @lab_active = false
    end
  end
end
