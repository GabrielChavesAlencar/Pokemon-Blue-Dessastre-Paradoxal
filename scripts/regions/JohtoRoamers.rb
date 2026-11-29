# Native roaming adapter limited to explicitly reviewed Johto-owned slots.
# Requiring this file doesn't register hooks, edit Settings or toggle switches.
module BlueJohtoRoamers
  SPECIES = [:RAIKOU, :ENTEI].freeze
  SAVE_KEY = "johto_native_roaming_binding"
  RESET_KEY = "johto_native_roaming_league_reset_once"
  BUG = :essentials_255_inverted_reset

  def self.native_rows
    return nil unless defined?(Settings::ROAMING_SPECIES)
    rows = Settings::ROAMING_SPECIES
    rows if rows.is_a?(Array)
  end

  def self.matches?(rows, species, spec)
    return false unless rows && spec.is_a?(Hash) && spec[:slot].is_a?(Integer) && spec[:slot] >= 0
    idx, sw, level, areas = spec.values_at(:slot, :switch, :level, :areas)
    native = rows[idx]
    return false unless sw.is_a?(Integer) && sw > 0 && level.is_a?(Integer) && (1..100).cover?(level) &&
                        areas.is_a?(Hash) && areas.size >= 2 && native.is_a?(Array) &&
                        native[0, 4] == [species, level, sw, 1] && native[5] == areas
    valid_areas = areas.all? do |source, neighbors|
      source.is_a?(Integer) && (1..999).cover?(source) && neighbors.is_a?(Array) &&
        !neighbors.empty? && neighbors.uniq == neighbors && !neighbors.include?(source) &&
        neighbors.all? { |dst| areas.key?(dst) }
    end
    return false unless valid_areas
    !rows.each_with_index.any? do |entry, i|
      i != idx && entry.is_a?(Array) && (entry[0] == species || entry[2] == sw)
    end
  end

  def self.prepare(bindings, bug_variant = nil)
    return false unless bug_variant.nil? || bug_variant == BUG
    return false unless bindings.is_a?(Hash) && bindings.keys.sort == SPECIES.sort
    rows = native_rows
    return false unless SPECIES.all? { |species| matches?(rows, species, bindings[species]) }
    return false unless SPECIES.map { |species| bindings[species][:slot] }.uniq.size == SPECIES.size
    return false unless SPECIES.map { |species| bindings[species][:switch] }.uniq.size == SPECIES.size
    copy = {}
    SPECIES.each do |species|
      b = bindings[species]
      areas = {}
      b[:areas].each { |id, exits| areas[id] = exits.dup.freeze }
      copy[species] = {slot: b[:slot], switch: b[:switch], level: b[:level], areas: areas.freeze}.freeze
    end
    return false if @bindings && (@bindings != copy || @bug_variant != bug_variant)
    @bindings = copy.freeze
    @bug_variant = bug_variant
    true
  end

  def self.context
    return nil unless @bindings && defined?(BlueJohtoEcruteak) && $PokemonGlobal && $game_switches &&
                      defined?(GameData::Species) && GameData::Species.respond_to?(:exists?)
    rows = native_rows
    valid_rows = SPECIES.all? do |species|
      GameData::Species.exists?(species) && matches?(rows, species, @bindings[species])
    end
    return nil unless valid_rows
    flags = BlueJohtoEcruteak.progress
    flags if flags && flags["burned_tower_rival_defeated"] && flags["burned_tower_beasts_awakened"]
  end

  def self.receipt
    # Deterministic value-keyed identity, not an offset or a new native row.
    SPECIES.map do |species|
      entry = @bindings[species]
      [species.to_s, entry[:slot], entry[:switch], entry[:level],
       entry[:areas].sort_by { |id, _| id }.map { |id, paths| [id, paths.dup] }]
    end
  end

  def self.slot_in_flight?(idx)
    pending = $PokemonGlobal.roamEncounter
    return true if pending.is_a?(Array) && pending[0] == idx
    $game_temp && $game_temp.respond_to?(:roamer_index_for_encounter) &&
      $game_temp.roamer_index_for_encounter == idx
  end

  def self.release_after_tower
    flags = context
    return false unless flags && $PokemonGlobal.respond_to?(:roamPokemon) &&
                        $PokemonGlobal.respond_to?(:roamPokemonCaught)
    signature = receipt
    prior = flags[SAVE_KEY]
    unless prior.nil?
      return false unless prior == signature
      protect_captured_sentinels
      return true
    end
    roaming = $PokemonGlobal.roamPokemon
    caught = $PokemonGlobal.roamPokemonCaught
    return false unless (roaming.nil? || roaming.is_a?(Array)) && caught.is_a?(Array)
    # A saved battle, capture, active switch or unknown slot belongs to
    # previous gameplay and cannot be silently adopted in a new binding.
    slots_empty = @bindings.values.all? do |entry|
      idx, sw = entry.values_at(:slot, :switch)
      (!roaming || roaming[idx].nil?) && caught[idx].nil? &&
        !$game_switches[sw] && !slot_in_flight?(idx)
    end
    return false unless slots_empty
    @bindings.each_value { |spec| $game_switches[spec[:switch]] = true }
    flags[SAVE_KEY] = signature
    true
  end

  # Optional salvage for this particular engine regression after a
  # previously approved legacy reset removed a caught slot's sentinel.
  # Never overwrite a Pokémon object, a non-owned slot, or a capture flag.
  def self.protect_captured_sentinels
    flags = context
    return 0 unless @bug_variant == BUG && flags && flags[SAVE_KEY] == receipt
    native = $PokemonGlobal.roamPokemon
    caught = $PokemonGlobal.roamPokemonCaught
    return 0 unless native.is_a?(Array) && caught.is_a?(Array)
    changed = 0
    @bindings.each_value do |entry|
      idx = entry[:slot]
      next if slot_in_flight?(idx) || caught[idx] != true || !native[idx].nil?
      native[idx] = true
      changed += 1
    end
    changed
  end

  # Call only at the Johto Hall of Fame completion/reconciliation point,
  # instead of using the known inverted global pbResetAllRoamers call.
  def self.reset_after_recorded_league
    flags = context
    return 0 unless @bug_variant == BUG && flags && flags[SAVE_KEY] == receipt &&
                    flags["johto_league_cleared"] == true && defined?(BlueJohtoLeague) &&
                    BlueJohtoLeague.respond_to?(:league_cleared?) && BlueJohtoLeague.league_cleared?
    return 0 if flags[RESET_KEY]
    native = $PokemonGlobal.roamPokemon
    caught = $PokemonGlobal.roamPokemonCaught
    return 0 unless native.is_a?(Array) && caught.is_a?(Array)
    return 0 if @bindings.values.any? { |entry| slot_in_flight?(entry[:slot]) }
    protect_captured_sentinels
    changed = 0
    @bindings.each_value do |entry|
      idx = entry[:slot]
      # Native true means resolved; exact false is a known defeat. Nil does
      # not prove a defeat, and true proves capture. Keep HP/status objects.
      next unless native[idx] == true && caught[idx] == false
      native[idx] = nil
      changed += 1
    end
    flags[RESET_KEY] = true
    changed
  end
end
