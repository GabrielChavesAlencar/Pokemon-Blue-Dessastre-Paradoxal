# frozen_string_literal: true
# Shared Windows/JoiPlay QA runtime. No hook is installed on require.
# Invoke bind! only after a release manifest has verified the matching
# palettes, map data and authored encounter-plan file. No save writes.
require "digest"

module BluePaldeaHabitat
  METHODS = { "land" => :Land, "water" => :Water, "cave" => :Cave }.freeze
  SEASONS = %w[morning day evening night].freeze
  EDITIONS = %w[scarlet violet].freeze

  def self.verify!(condition, message)
    raise ArgumentError, message unless condition
  end

  def self.bind!(plan, terrain_number:, edition:, daypart:, map_digest:, postgame: nil)
    verify!(@maps.nil?, "Paldea habitat already bound")
    verify!(terrain_number.is_a?(Integer) && terrain_number.positive?, "Invalid habitat terrain")
    verify!([edition, daypart, map_digest].all? { |fn| fn.respond_to?(:call) }, "Missing runtime providers")
    verify!(plan.is_a?(Hash) && plan["format"] == 1 && plan["maps"].is_a?(Array) &&
            !plan["maps"].empty?, "Unknown Paldea habitat contract")
    maps = {}
    plan["maps"].each do |map|
      mid = map.fetch("map_id")
      w, h = map.fetch("shape")
      digest = map.fetch("map_sha256")
      verify!(mid.is_a?(Integer) && (8000..8999).cover?(mid) && !maps.key?(mid),
              "Invalid or duplicated Paldea MapID")
      verify!([w, h].all? { |d| d.is_a?(Integer) && (1..2048).cover?(d) },
              "Invalid Paldea map dimensions")
      verify!(digest.is_a?(String) && /\A[0-9a-f]{64}\z/.match?(digest) &&
              digest == map_digest.call(mid), "Unexpected Paldea map bytes")
      coord = {}
      index_for = lambda do |xy|
        x, y = xy
        verify!(xy.is_a?(Array) && xy.length == 2 && x.is_a?(Integer) &&
                y.is_a?(Integer) && (0...w).cover?(x) && (0...h).cover?(y),
                "Habitat cell outside approved map")
        y * w + x
      end
      safe = map.fetch("reserved").map(&index_for)
      map.fetch("habitats").each do |habitat|
        method = METHODS[habitat.fetch("method")]
        chance = habitat.fetch("step_chance")
        verify!(method && chance.is_a?(Integer) && (1..100).cover?(chance), "Invalid encounter method or rate")
        pools = load_pools(habitat.fetch("pools"))
        later = nil
        if habitat.key?("postgame_pools")
          verify!(postgame.respond_to?(:call), "Missing local Paldea postgame provider")
          later = load_pools(habitat.fetch("postgame_pools"))
        end
        entry = [method, chance, pools, later].freeze
        habitat.fetch("cells").each do |xy|
          index = index_for.call(xy)
          verify!(!coord.key?(index) && !safe.include?(index), "Overlapping or protected habitat tile")
          coord[index] = entry
        end
      end
      verify!(!coord.empty?, "Paldea habitat has no approved cells")
      maps[mid] = [w, h, coord.freeze].freeze
    end
    tag = GameData::TerrainTag.get(terrain_number)
    verify!(tag.id_number == terrain_number && tag.land_wild_encounters &&
            !tag.shows_grass_rustle && (!tag.respond_to?(:shows_tall_grass_rustle) || !tag.shows_tall_grass_rustle) &&
            !tag.deep_bush && !tag.can_surf && !tag.ice && !tag.ledge,
            "Outdoor habitat terrain has unsafe mechanics")
    @terrain_number, @edition, @daypart = terrain_number, edition, daypart
    @postgame = postgame
    @maps = maps.freeze
    PokemonEncounters.prepend(NativeStep)
  end

  def self.load_pools(variant_table)
    pools = {}
    EDITIONS.each do |version|
      SEASONS.each do |period|
        rows = variant_table.fetch(version).fetch(period)
        verify!(rows.is_a?(Array), "Invalid Paldea encounter pool")
        pools[[version, period]] = rows.map do |row|
          weight, species, lo, hi = row
          verify!(row.is_a?(Array) && row.length == 4 && weight.is_a?(Integer) && weight.between?(1, 100) &&
                  lo.is_a?(Integer) && hi.is_a?(Integer) && lo.between?(1, hi) && hi <= 100 &&
                  species.is_a?(String) && /\A[A-Z][A-Z_0-9]*\z/.match?(species) &&
                  GameData::Species.exists?(species.to_sym), "Invalid native Paldea species or level")
          [weight, species.to_sym, lo, hi].freeze
        end.freeze
      end
    end
    pools.freeze
  end

  # Read-only atlas projection. These arrays come from the same checked,
  # frozen, coordinate-owned entries used by NativeStep.
  def self.dex_maps
    @maps ? @maps.keys.freeze : [].freeze
  end

  def self.dex_variant
    return nil unless @maps
    version, period = @edition.call.to_s, @daypart.call.to_s
    return nil unless EDITIONS.include?(version) && SEASONS.include?(period)
    [version, period, (@postgame && @postgame.call == true) ? true : false].freeze
  end

  def self.dex_methods(mid, variant)
    return {}.freeze unless @maps && @maps[mid] && variant
    _, _, coord = @maps.fetch(mid)
    version, period, after = variant
    methods = {}
    coord.values.uniq.each do |entry|
      rows = rows_for(entry, version, period, after)
      next if !rows || rows.empty?
      methods[entry[0]] = (methods.fetch(entry[0], []) + rows).uniq.freeze
    end
    methods.freeze
  end

  def self.rows_for(entry, version, period, after)
    _, _, starting, later = entry
    (later && after ? later : starting)[[version, period]]
  end

  def self.managed?
    !!(@maps && $game_map && @maps.key?($game_map.map_id))
  end

  def self.here
    return nil unless managed? && $game_player && $PokemonGlobal
    return nil if $PokemonGlobal.respond_to?(:forced_movement?) && $PokemonGlobal.forced_movement?
    w, h, coord = @maps.fetch($game_map.map_id)
    x, y = $game_player.x, $game_player.y
    return nil unless $game_map.width == w && $game_map.height == h &&
                      x.between?(0, w - 1) && y.between?(0, h - 1)
    entry = coord[y * w + x]
    return nil unless entry
    method, chance, _, later = entry
    actual = $game_map.terrain_tag(x, y)
    if method == :Water
      return nil unless $PokemonGlobal.surfing && actual.can_surf_freely
    else
      return nil if $PokemonGlobal.surfing || actual.ice || actual.can_surf
      return nil if method == :Land && actual.id_number != @terrain_number
    end
    rows = rows_for(entry, @edition.call.to_s, @daypart.call.to_s, later && @postgame.call == true)
    return nil unless rows && !rows.empty?
    [method, chance, rows]
  end

  module NativeStep
    def encounter_possible_here?
      return super unless BluePaldeaHabitat.managed?
      !BluePaldeaHabitat.here.nil?
    end

    def encounter_type
      return super unless BluePaldeaHabitat.managed?
      habitat = BluePaldeaHabitat.here
      habitat && habitat[0]
    end

    def encounter_triggered?(kind, repel_active = false, triggered_by_step = true)
      return super unless triggered_by_step && BluePaldeaHabitat.managed? && METHODS.value?(kind)
      habitat = BluePaldeaHabitat.here
      return false unless habitat && habitat[0] == kind
      blue_paldea_with_pool(habitat) { super(kind, repel_active, triggered_by_step) }
    end

    def choose_wild_pokemon(kind, chance_rolls = 1)
      return super unless BluePaldeaHabitat.managed? && METHODS.value?(kind)
      habitat = BluePaldeaHabitat.here
      return nil unless habitat && habitat[0] == kind
      blue_paldea_with_pool(habitat) { super(kind, chance_rolls) }
    end

    private

    def blue_paldea_with_pool(habitat)
      kind, chance, rows = habitat
      old_rows, old_rates = @encounter_tables, @step_chances
      @encounter_tables = old_rows.merge(kind => rows.map(&:dup))
      @step_chances = old_rates.merge(kind => chance)
      yield
    ensure
      @encounter_tables, @step_chances = old_rows, old_rates
    end
  end
end
