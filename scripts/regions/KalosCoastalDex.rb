# Native Essentials 21.1 Pokédex adapter. It never adds a slot, writes a
# data file, turns on the National Dex, or migrates another regional Dex.
module BlueKalosCoastalDex
  FILE = "Data/blue-kalos-coastal-dex.json".freeze
  LABEL = "Pokédex Costeira de Kalos".freeze
  STATUS_KEY = "kalos_coastal_dex_received".freeze
  SIZE = 153

  def self.flags
    return nil unless defined?(BlueKalosConnecting)
    BlueKalosConnecting.flags
  end

  def self.expected_order
    return nil unless File.file?(FILE) && !File.symlink?(FILE)
    raw = File.binread(FILE, 32_769)
    return nil if raw.bytesize > 32_768
    require "json" unless defined?(::JSON) && ::JSON.respond_to?(:parse)
    data = ::JSON.parse(raw)
    return nil unless data.is_a?(Hash) && data["schema"] == 1 && data["key"] == "KALOS_COASTAL"
    rows = data["entries"]
    return nil unless rows.is_a?(Array) && rows.length == SIZE
    valid_rows = rows.each_with_index.all? do |entry, i|
      entry.is_a?(Hash) && entry["coastal"] == i + 1 &&
        entry["species"].is_a?(String) && entry["species"].match?(/\A[A-Za-z][A-Za-z0-9_]*\z/)
    end
    return nil unless valid_rows
    list = rows.map { |row| row["species"].to_sym }
    return nil unless list.uniq.length == SIZE && list.first == :DRIFLOON && list.last == :MOLTRES
    list
  rescue LoadError, IOError, SystemCallError, ArgumentError, TypeError
    nil
  rescue StandardError => error
    raise unless defined?(::JSON::ParserError) && error.is_a?(::JSON::ParserError)
    nil
  end

  def self.existing_slot(pokedex)
    order = expected_order
    return nil unless order && defined?(Settings) && Settings.respond_to?(:pokedex_names) &&
                      defined?(Settings::USE_CURRENT_REGION_DEX) && !Settings::USE_CURRENT_REGION_DEX
    names = Settings.pokedex_names
    return nil unless names.is_a?(Array) && pokedex.respond_to?(:dexes_count) &&
                      pokedex.respond_to?(:unlocked?) && pokedex.respond_to?(:unlock)
    # Existing saves with a stale bit array must never use unlock's
    # fallback for an out-of-range dex; that fallback targets National.
    return nil unless pokedex.dexes_count == names.length && names.length > 1
    labels = [LABEL, _INTL(LABEL), _INTL("Coastal Kalos Pokédex"), "Coastal Kalos Pokédex"]
    regional = (0...(names.length - 1)).select do |index|
      configured = names[index]
      configured = configured[0] if configured.is_a?(Array)
      labels.include?(configured) && pbAllRegionalSpecies(index) == order
    end
    return nil unless regional.length == 1
    regional.first
  end

  def self.supply(quiet = false)
    local = flags
    return false unless local && defined?($player) && $player
    unless $player.has_pokedex && $player.pokedex
      pbMessage(_INTL("Sina: Volte quando já estiver com a sua Pokédex.")) unless quiet
      return false
    end
    dex = $player.pokedex
    slot = existing_slot(dex)
    if slot.nil?
      pbMessage(_INTL("Dexio: Esta instalação ainda não tem uma lista costeira compatível no menu Pokédex.")) unless quiet
      return false
    end
    if dex.unlocked?(slot)
      local[STATUS_KEY] = true
      pbMessage(_INTL("Sina: Você já pode consultar a lista costeira na Pokédex.")) unless quiet
      return false
    end
    dex.unlock(slot)
    return false unless dex.unlocked?(slot)
    local[STATUS_KEY] = true
    pbMessage(_INTL("Sina e Dexio adicionaram a Pokédex Costeira de Kalos!"))
    true
  end
end
