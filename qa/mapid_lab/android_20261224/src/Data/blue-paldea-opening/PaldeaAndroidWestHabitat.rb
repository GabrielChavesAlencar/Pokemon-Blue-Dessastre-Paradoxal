# frozen_string_literal: true
# Shared Windows/JoiPlay QA runtime. No hook is installed on require.
# Invoke bind! only after a release manifest has verified the matching
# palettes, map data and authored encounter-plan file. No save writes.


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
      pair=blue_paldea_with_pool(habitat) { super(kind, chance_rolls) }
      defined?(MapIDPaldeaFieldEncounter) ? MapIDPaldeaFieldEncounter.rolled(kind,pair) : pair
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

PALDEA_ANDROID_WEST_HABITATS = {"format"=>1,"maps"=>[{"map_id"=>8034,"shape"=>[116,50],"map_sha256"=>"7dc79540c550c035a21ad8c9705d4310d848f4083fc942a404a6d7d413e151c6","reserved"=>[[0,22],[1,22],[34,27],[34,28],[35,28],[36,28],[36,29],[37,28],[37,29],[37,30],[38,30],[39,30],[40,30],[41,30],[42,30],[43,30],[44,30],[45,30],[46,30],[47,30],[48,30],[49,30],[50,29],[50,30],[50,31],[51,31],[52,28],[52,29],[52,30],[52,31],[53,27],[53,28],[53,29],[53,31],[54,27],[54,28],[54,29],[55,28],[55,29],[56,27],[56,28],[56,29],[56,30],[57,28],[57,29],[58,28],[80,31],[81,31],[88,0],[88,1],[88,2],[88,3],[88,4],[88,5],[88,6],[88,7],[88,8],[88,9],[88,10],[88,11],[88,12],[88,13],[88,14],[88,15],[88,16],[88,17],[88,18],[88,19],[88,20],[88,21],[89,0],[89,1],[89,2],[89,3],[89,4],[89,5],[89,6],[89,7],[89,8],[89,9],[89,10],[89,11],[89,12],[89,13],[89,14],[89,15],[89,16],[89,17],[89,18],[89,19],[89,20],[89,21],[90,0],[90,1],[90,2],[90,3],[90,4],[90,5],[90,6],[90,7],[90,8],[90,9],[90,10],[90,11],[90,12],[90,13],[90,14],[90,15],[90,16],[90,17],[90,18],[90,19],[90,20],[90,21],[91,0],[91,1],[91,2],[91,3],[91,4],[91,5],[91,6],[91,7],[91,8],[91,9],[91,10],[91,11],[91,12],[91,13],[91,14],[91,15],[91,16],[91,17],[91,18],[91,19],[91,20],[91,21],[92,0],[92,1],[92,2],[92,3],[92,4],[92,5],[92,6],[92,7],[92,8],[92,9],[92,10],[92,11],[92,12],[92,13],[92,14],[92,15],[92,16],[92,17],[92,18],[92,19],[92,20],[92,21],[93,0],[93,1],[93,2],[93,3],[93,4],[93,5],[93,6],[93,7],[93,8],[93,9],[93,10],[93,11],[93,12],[93,13],[93,14],[93,15],[93,16],[93,17],[93,18],[93,19],[93,20],[93,21],[94,0],[94,1],[94,2],[94,3],[94,4],[94,5],[94,6],[94,7],[94,8],[94,9],[94,10],[94,11],[94,12],[94,13],[94,14],[94,15],[94,16],[94,17],[94,18],[94,19],[94,20],[94,21],[95,0],[95,1],[95,2],[95,3],[95,4],[95,5],[95,6],[95,7],[95,8],[95,9],[95,10],[95,11],[95,12],[95,13],[95,14],[95,15],[95,16],[95,17],[95,18],[95,19],[95,20],[95,21],[96,0],[96,1],[96,2],[96,3],[96,4],[96,5],[96,6],[96,7],[96,8],[96,9],[96,10],[96,11],[96,12],[96,13],[96,14],[96,15],[96,16],[96,17],[96,18],[96,19],[96,20],[96,21],[97,0],[97,1],[97,2],[97,3],[97,4],[97,5],[97,6],[97,7],[97,8],[97,9],[97,10],[97,11],[97,12],[97,13],[97,14],[97,15],[97,16],[97,17],[97,18],[97,19],[97,20],[97,21],[98,0],[98,1],[98,2],[98,3],[98,4],[98,5],[98,6],[98,7],[98,8],[98,9],[98,10],[98,11],[98,12],[98,13],[98,14],[98,15],[98,16],[98,17],[98,18],[98,19],[98,20],[98,21],[99,0],[99,1],[99,2],[99,3],[99,4],[99,5],[99,6],[99,7],[99,8],[99,9],[99,10],[99,11],[99,12],[99,13],[99,14],[99,15],[99,16],[99,17],[99,18],[99,19],[99,20],[99,21],[100,0],[100,1],[100,2],[100,3],[100,4],[100,5],[100,6],[100,7],[100,8],[100,9],[100,10],[100,11],[100,12],[100,13],[100,14],[100,15],[100,16],[100,17],[100,18],[100,19],[100,20],[100,21],[101,0],[101,1],[101,2],[101,3],[101,4],[101,5],[101,6],[101,7],[101,8],[101,9],[101,10],[101,11],[101,12],[101,13],[101,14],[101,15],[101,16],[101,17],[101,18],[101,19],[101,20],[101,21],[102,0],[102,1],[102,2],[102,3],[102,4],[102,5],[102,6],[102,7],[102,8],[102,9],[102,10],[102,11],[102,12],[102,13],[102,14],[102,15],[102,16],[102,17],[102,18],[102,19],[102,20],[102,21],[103,0],[103,1],[103,2],[103,3],[103,4],[103,5],[103,6],[103,7],[103,8],[103,9],[103,10],[103,11],[103,12],[103,13],[103,14],[103,15],[103,16],[103,17],[103,18],[103,19],[103,20],[103,21],[104,0],[104,1],[104,2],[104,3],[104,4],[104,5],[104,6],[104,7],[104,8],[104,9],[104,10],[104,11],[104,12],[104,13],[104,14],[104,15],[104,16],[104,17],[104,18],[104,19],[104,20],[104,21],[105,0],[105,1],[105,2],[105,3],[105,4],[105,5],[105,6],[105,7],[105,8],[105,9],[105,10],[105,11],[105,12],[105,13],[105,14],[105,15],[105,16],[105,17],[105,18],[105,19],[105,20],[105,21],[106,0],[106,1],[106,2],[106,3],[106,4],[106,5],[106,6],[106,7],[106,8],[106,9],[106,10],[106,11],[106,12],[106,13],[106,14],[106,15],[106,16],[106,17],[106,18],[106,19],[106,20],[106,21],[107,0],[107,1],[107,2],[107,3],[107,4],[107,5],[107,6],[107,7],[107,8],[107,9],[107,10],[107,11],[107,12],[107,13],[107,14],[107,15],[107,16],[107,17],[107,18],[107,19],[107,20],[107,21],[108,0],[108,1],[108,2],[108,3],[108,4],[108,5],[108,6],[108,7],[108,8],[108,9],[108,10],[108,11],[108,12],[108,13],[108,14],[108,15],[108,16],[108,17],[108,18],[108,19],[108,20],[108,21],[109,0],[109,1],[109,2],[109,3],[109,4],[109,5],[109,6],[109,7],[109,8],[109,9],[109,10],[109,11],[109,12],[109,13],[109,14],[109,15],[109,16],[109,17],[109,18],[109,19],[109,20],[109,21],[110,0],[110,1],[110,2],[110,3],[110,4],[110,5],[110,6],[110,7],[110,8],[110,9],[110,10],[110,11],[110,12],[110,13],[110,14],[110,15],[110,16],[110,17],[110,18],[110,19],[110,20],[110,21],[111,0],[111,1],[111,2],[111,3],[111,4],[111,5],[111,6],[111,7],[111,8],[111,9],[111,10],[111,11],[111,12],[111,13],[111,14],[111,15],[111,16],[111,17],[111,18],[111,19],[111,20],[111,21],[112,0],[112,1],[112,2],[112,3],[112,4],[112,5],[112,6],[112,7],[112,8],[112,9],[112,10],[112,11],[112,12],[112,13],[112,14],[112,15],[112,16],[112,17],[112,18],[112,19],[112,20],[112,21],[113,0],[113,1],[113,2],[113,3],[113,4],[113,5],[113,6],[113,7],[113,8],[113,9],[113,10],[113,11],[113,12],[113,13],[113,14],[113,15],[113,16],[113,17],[113,18],[113,19],[113,20],[113,21],[114,0],[114,1],[114,2],[114,3],[114,4],[114,5],[114,6],[114,7],[114,8],[114,9],[114,10],[114,11],[114,12],[114,13],[114,14],[114,15],[114,16],[114,17],[114,18],[114,19],[114,20],[114,21],[115,0],[115,1],[115,2],[115,3],[115,4],[115,5],[115,6],[115,7],[115,8],[115,9],[115,10],[115,11],[115,12],[115,13],[115,14],[115,15],[115,16],[115,17],[115,18],[115,19],[115,20],[115,21]],"habitats"=>[{"method"=>"land","step_chance"=>17,"cells"=>[[59,28],[58,29],[59,29],[60,29],[54,30],[55,30],[57,30],[58,30],[59,30],[60,30],[61,30],[61,31],[62,31],[54,32],[55,32],[56,32],[57,32],[60,32],[61,32],[62,32],[53,33],[54,33],[55,33],[56,33],[57,33],[59,33],[60,33],[53,34],[54,34],[55,34],[56,34],[57,34],[58,34],[60,35],[54,36],[56,36],[60,36]],"pools"=>{"scarlet"=>{"morning"=>[[20,"PHANPY",19,22],[20,"DONPHAN",25,26],[90,"CACNEA",20,24],[60,"RUFFLET",21,26],[5,"LARVESTA",24,26],[30,"SILICOBRA",22,26],[30,"BRAMBLIN",25,26],[30,"CAPSAKID",19,26],[80,"RELLOR",26,26],[5,"STONJOURNER",20,26]],"day"=>[[20,"PHANPY",19,22],[20,"DONPHAN",25,26],[90,"CACNEA",20,24],[60,"RUFFLET",21,26],[5,"LARVESTA",24,26],[30,"SILICOBRA",22,26],[30,"BRAMBLIN",25,26],[30,"CAPSAKID",19,26],[80,"RELLOR",26,26],[5,"STONJOURNER",20,26]],"evening"=>[[20,"PHANPY",19,22],[20,"DONPHAN",25,26],[90,"CACNEA",20,24],[60,"RUFFLET",21,26],[5,"LARVESTA",24,26],[30,"SILICOBRA",22,26],[30,"BRAMBLIN",25,26],[30,"CAPSAKID",19,26],[80,"RELLOR",26,26],[5,"STONJOURNER",20,26]],"night"=>[[20,"PHANPY",19,22],[20,"DONPHAN",25,26],[90,"CACNEA",20,24],[60,"RUFFLET",21,26],[5,"LARVESTA",24,26],[30,"SILICOBRA",22,26],[30,"BRAMBLIN",25,26],[30,"CAPSAKID",19,26],[80,"RELLOR",26,26],[5,"STONJOURNER",20,26]]},"violet"=>{"morning"=>[[20,"PHANPY",19,22],[20,"DONPHAN",25,26],[90,"CACNEA",20,24],[60,"RUFFLET",21,26],[5,"LARVESTA",24,26],[30,"SILICOBRA",22,26],[30,"BRAMBLIN",25,26],[30,"CAPSAKID",19,26],[80,"RELLOR",26,26]],"day"=>[[20,"PHANPY",19,22],[20,"DONPHAN",25,26],[90,"CACNEA",20,24],[60,"RUFFLET",21,26],[5,"LARVESTA",24,26],[30,"SILICOBRA",22,26],[30,"BRAMBLIN",25,26],[30,"CAPSAKID",19,26],[80,"RELLOR",26,26]],"evening"=>[[20,"PHANPY",19,22],[20,"DONPHAN",25,26],[90,"CACNEA",20,24],[60,"RUFFLET",21,26],[5,"LARVESTA",24,26],[30,"SILICOBRA",22,26],[30,"BRAMBLIN",25,26],[30,"CAPSAKID",19,26],[80,"RELLOR",26,26]],"night"=>[[20,"PHANPY",19,22],[20,"DONPHAN",25,26],[90,"CACNEA",20,24],[60,"RUFFLET",21,26],[5,"LARVESTA",24,26],[30,"SILICOBRA",22,26],[30,"BRAMBLIN",25,26],[30,"CAPSAKID",19,26],[80,"RELLOR",26,26]]}}}]},{"map_id"=>8018,"shape"=>[143,81],"map_sha256"=>"154aa0166136e6bc784656ff73c87f991c13f12e42605e0ccfee0d7e887f01c7","reserved"=>[[16,26],[17,25],[17,26],[17,27],[18,24],[18,25],[18,26],[18,27],[18,28],[19,24],[19,25],[19,26],[19,27],[19,28],[20,25],[20,26],[20,27],[21,26],[21,27],[21,28],[22,25],[22,26],[22,27],[22,28],[22,29],[23,26],[23,27],[23,28],[24,27],[28,35],[29,34],[29,35],[29,36],[30,33],[30,34],[30,35],[30,36],[30,37],[31,34],[31,35],[31,36],[32,35],[44,5],[44,6],[45,4],[45,5],[45,6],[45,7],[45,56],[45,57],[46,3],[46,4],[46,5],[46,6],[46,7],[46,8],[46,55],[46,56],[46,57],[46,58],[47,4],[47,5],[47,6],[47,7],[47,54],[47,55],[47,56],[47,57],[47,58],[47,59],[48,5],[48,6],[48,55],[48,56],[48,57],[48,58],[49,56],[49,57],[49,73],[50,72],[50,73],[50,74],[51,62],[51,71],[51,72],[51,73],[51,74],[51,75],[52,29],[52,62],[52,72],[52,73],[52,74],[53,28],[53,29],[53,30],[53,62],[53,73],[54,27],[54,28],[54,29],[54,30],[54,31],[54,62],[55,28],[55,29],[55,30],[55,56],[55,57],[55,58],[55,59],[55,60],[55,61],[55,62],[56,29],[56,56],[57,56],[58,48],[58,49],[58,50],[58,51],[58,52],[58,53],[58,54],[58,55],[58,56],[59,48],[60,48],[61,46],[61,47],[61,48],[62,46],[63,46],[64,46],[65,46],[66,43],[66,46],[67,42],[67,43],[67,44],[67,46],[68,41],[68,42],[68,43],[68,44],[68,45],[68,46],[69,42],[69,43],[69,44],[69,46],[70,43],[70,46],[73,14],[74,13],[74,14],[74,15],[75,12],[75,13],[75,14],[75,15],[75,16],[76,11],[76,12],[76,13],[76,14],[76,15],[76,16],[77,12],[77,13],[77,14],[77,15],[78,13],[78,14],[98,62],[99,61],[99,62],[99,63],[100,60],[100,61],[100,62],[100,63],[100,64],[101,60],[101,61],[101,62],[101,63],[101,64],[102,61],[102,62],[102,63],[103,62],[126,20],[126,21],[127,13],[127,19],[127,20],[127,21],[127,22],[128,12],[128,13],[128,14],[128,18],[128,19],[128,20],[128,21],[128,22],[128,23],[129,11],[129,12],[129,13],[129,14],[129,15],[129,19],[129,20],[129,21],[129,22],[130,12],[130,13],[130,14],[130,20],[130,21],[131,13]],"habitats"=>[{"method"=>"land","step_chance"=>16,"cells"=>[[52,53],[52,54],[52,55],[52,56],[52,61],[53,56],[53,57],[53,61],[53,63],[53,64],[54,52],[54,53],[54,54],[54,55],[54,56],[54,57],[54,58]],"pools"=>{"scarlet"=>{"morning"=>[[20,"MANKEY",15,19],[20,"PHANPY",13,20],[60,"NUMEL",18,20],[70,"SWABLU",18,20],[30,"SKIDDO",14,20],[40,"ROCKRUFF",13,17],[60,"MUDBRAY",16,20],[30,"NYMBLE",14,20],[15,"PAWMO",18,20],[1,"CHARCADET",13,20],[30,"CAPSAKID",15,20]],"day"=>[[20,"MANKEY",15,19],[20,"PHANPY",13,20],[60,"NUMEL",18,20],[70,"SWABLU",18,20],[30,"SKIDDO",14,20],[40,"ROCKRUFF",13,17],[60,"MUDBRAY",16,20],[30,"NYMBLE",14,20],[15,"PAWMO",18,20],[1,"CHARCADET",13,20],[30,"CAPSAKID",15,20]],"evening"=>[[20,"MANKEY",15,19],[20,"PHANPY",13,20],[60,"NUMEL",18,20],[70,"SWABLU",18,20],[30,"SKIDDO",14,20],[40,"ROCKRUFF",13,17],[60,"MUDBRAY",16,20],[30,"NYMBLE",14,20],[15,"PAWMO",18,20],[1,"CHARCADET",13,20],[30,"CAPSAKID",15,20]],"night"=>[[20,"MANKEY",15,19],[20,"PHANPY",13,20],[60,"NUMEL",18,20],[70,"SWABLU",18,20],[30,"SKIDDO",14,20],[40,"ROCKRUFF",13,17],[60,"MUDBRAY",16,20],[30,"NYMBLE",14,20],[15,"PAWMO",18,20],[1,"CHARCADET",13,20],[30,"CAPSAKID",15,20]]},"violet"=>{"morning"=>[[20,"MANKEY",15,19],[20,"PHANPY",13,20],[60,"NUMEL",18,20],[70,"SWABLU",18,20],[30,"SKIDDO",14,20],[40,"ROCKRUFF",13,17],[60,"MUDBRAY",16,20],[30,"NYMBLE",14,20],[15,"PAWMO",18,20],[1,"CHARCADET",13,20],[30,"CAPSAKID",15,20]],"day"=>[[20,"MANKEY",15,19],[20,"PHANPY",13,20],[60,"NUMEL",18,20],[70,"SWABLU",18,20],[30,"SKIDDO",14,20],[40,"ROCKRUFF",13,17],[60,"MUDBRAY",16,20],[30,"NYMBLE",14,20],[15,"PAWMO",18,20],[1,"CHARCADET",13,20],[30,"CAPSAKID",15,20]],"evening"=>[[20,"MANKEY",15,19],[20,"PHANPY",13,20],[60,"NUMEL",18,20],[70,"SWABLU",18,20],[30,"SKIDDO",14,20],[40,"ROCKRUFF",13,17],[60,"MUDBRAY",16,20],[30,"NYMBLE",14,20],[15,"PAWMO",18,20],[1,"CHARCADET",13,20],[30,"CAPSAKID",15,20]],"night"=>[[20,"MANKEY",15,19],[20,"PHANPY",13,20],[60,"NUMEL",18,20],[70,"SWABLU",18,20],[30,"SKIDDO",14,20],[40,"ROCKRUFF",13,17],[60,"MUDBRAY",16,20],[30,"NYMBLE",14,20],[15,"PAWMO",18,20],[1,"CHARCADET",13,20],[30,"CAPSAKID",15,20]]}}}]}]}.freeze

module PaldeaAndroidWestHabitat
  OWNER_MAPS = [8018, 8034].freeze
  def self.install!(crypto, approved_copy:)
    return false unless approved_copy.equal?(true) && crypto.respond_to?(:sha256)
    return true if @installed
    return false unless OWNER_MAPS.all? { |id| BluePocoPaldeaNative.active?(id) }
    BluePaldeaHabitat.bind!(PALDEA_ANDROID_WEST_HABITATS, terrain_number: 241,
      edition: -> {
        state = $PokemonGlobal&.instance_variable_get(:@blue_paldea_sv_opening_v1)
        state.is_a?(Hash) ? state["poco_rescue_version"] : nil
      },
      daypart: -> {
        now = pbGetTimeNow
        next "morning" if PBDayNight.isMorning?(now)
        next "evening" if PBDayNight.isEvening?(now)
        PBDayNight.isNight?(now) ? "night" : "day"
      },
      map_digest: ->(id) {
        raise ArgumentError, "Unexpected Android habitat map" unless OWNER_MAPS.include?(id)
        crypto.sha256(File.binread("Data/blue-paldea-opening/Map#{id}.rxdata"))
      })
    @installed = true
  end
end
