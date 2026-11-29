# No new Dex slot, no shared settings/data patch and no National unlock.
module BlueKalosMountainDex
  LABEL = "Pokédex de Montanha de Kalos".freeze
  STATUS_KEY = "kalos_mountain_dex_received".freeze
  READY_FILE = "Data/blue-kalos-mountain-dex-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_MOUNTAIN_DEX_V1_READY".freeze

  def self.flags
    return nil unless defined?(BlueKalosCoumarineGym) && BlueKalosCoumarineGym.plant_open?
    BlueKalosCoumarineGym.flags
  end

  def self.ready?
    File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
      File.read(READY_FILE).strip == READY_VALUE
  rescue IOError, SystemCallError
    false
  end

  def self.existing_slot(dex)
    return nil unless defined?(BlueKalosMountainDexOrder::SPECIES) && defined?(Settings) &&
                      Settings.respond_to?(:pokedex_names) && defined?(Settings::USE_CURRENT_REGION_DEX) &&
                      !Settings::USE_CURRENT_REGION_DEX && dex.respond_to?(:dexes_count) &&
                      dex.respond_to?(:unlocked?) && dex.respond_to?(:unlock)
    order = BlueKalosMountainDexOrder::SPECIES
    return nil unless order.is_a?(Array) && order.size == 151 && order.uniq.size == 151 &&
                      order.first == :DIGLETT && order.last == :MEWTWO
    names = Settings.pokedex_names
    return nil unless names.is_a?(Array) && names.size > 1 && dex.dexes_count == names.size
    labels = [LABEL, _INTL(LABEL), _INTL("Mountain Kalos Pokédex"), "Mountain Kalos Pokédex", _INTL("Kalos Mountain Pokédex"), "Kalos Mountain Pokédex"]
    # The final native Dex slot is National; never pass it to unlock.
    slots = (0...(names.size - 1)).select do |slot|
      label = names[slot].is_a?(Array) ? names[slot][0] : names[slot]
      labels.include?(label) && pbAllRegionalSpecies(slot) == order
    end
    slots.size == 1 ? slots.first : nil
  end

  def self.supply(quiet = false)
    local = flags
    return false unless local && ready? && defined?($player) && $player
    unless $player.has_pokedex && $player.pokedex
      pbMessage(_INTL("Sina: Volte quando tiver a Pokédex.")) unless quiet
      return false
    end
    dex = $player.pokedex
    slot = existing_slot(dex)
    if slot.nil?
      pbMessage(_INTL("Dexio: Esta instalação ainda não tem uma Pokédex de Montanha compatível.")) unless quiet
      return false
    end
    if dex.unlocked?(slot)
      local[STATUS_KEY] = true
      pbMessage(_INTL("Sina: A lista de Montanha já está na sua Pokédex.")) unless quiet
      return false
    end
    dex.unlock(slot)
    return false unless dex.unlocked?(slot)
    local[STATUS_KEY] = true
    pbMessage(_INTL("Sina e Dexio adicionaram a Pokédex de Montanha de Kalos!"))
    true
  end
end
