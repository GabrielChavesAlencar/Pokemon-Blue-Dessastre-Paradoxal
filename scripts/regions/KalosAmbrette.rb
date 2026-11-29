# Source-only Ambrette and Route 8 callbacks, no global menu or event hooks.
module BlueKalosAmbrette
  FOSSILS = { :JAWFOSSIL => :TYRUNT, :SAILFOSSIL => :AMAURA }.freeze
  REFUND = "ambrette_fossil_refund_due".freeze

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

  def self.lab_restore
    local = flags
    return false unless local && defined?($player) && $player &&
                        defined?($bag) && $bag
    bag = $bag
    if local.key?(REFUND)
      fossil = FOSSILS.keys.find { |key| key.to_s == local[REFUND] }
      return false unless fossil && GameData::Item.try_get(fossil)
      reimbursed = fossil_refund(local, bag, fossil)
      pbMessage(reimbursed ? _INTL("Seu fóssil foi devolvido.") :
                              _INTL("Abra espaço na Bolsa para receber seu fóssil."))
      return reimbursed
    end
    available = FOSSILS.keys.select do |fossil|
      GameData::Item.try_get(fossil) && bag.has?(fossil) &&
        GameData::Species.try_get(FOSSILS.fetch(fossil))
    end
    if available.empty?
      pbMessage(_INTL("Pesquisador: Traga um Fóssil Mandíbula ou um Fóssil Vela da Caverna Cintilante."))
      return false
    end
    if $player.party_full?
      pbMessage(_INTL("Pesquisador: Deixe uma vaga livre na equipe antes de restaurar um fóssil."))
      return false
    end
    options = available.map { |fossil| GameData::Item.get(fossil).name } << _INTL("Cancelar")
    choice = pbMessage(_INTL("Qual fóssil deseja restaurar?"), options, -1)
    return false unless choice.is_a?(Integer) && choice.between?(0, available.length - 1)
    fossil = available.fetch(choice)
    species = FOSSILS.fetch(fossil)
    name = GameData::Species.get(species).name
    return false unless pbConfirmMessage(_INTL("Restaurar {1}?", name))
    return false unless $bag.equal?(bag) && !$player.party_full? && flags.equal?(local)
    # Creating the Pokémon before removing the fossil makes lookup/generation
    # failures non-destructive. The native party-only API never sends it to a Box.
    restored = Pokemon.new(species, 20)
    party = $player.party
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
  end
end
