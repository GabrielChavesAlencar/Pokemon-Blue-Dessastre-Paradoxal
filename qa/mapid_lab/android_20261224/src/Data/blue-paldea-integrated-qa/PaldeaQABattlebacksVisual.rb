# QA-only visual selector. Load + bind explicitly from the authorized clone boot.
# Does not alter battle environment, time, teams, rules, terrain or rewards.
module PaldeaQABattlebacksVisual
  PREFIX = "Graphics/Battlebacks/paldea_".freeze
  GROUPS = {
    "campo" => [8000,8012,8013,8014,8015,8016,8018,8019,8022,8024,8026,8036,8051,8092,8113,8114,8117,8118,8119],
    "caminho" => [8021,8028,8093,8115],
    "cidade" => [8001,8002,8003,8004,8005,8006,8007,8008,8009,8010,8011],
    "floresta" => [8025,8037,8038,8112],
    "deserto" => [8034],
    "montanha" => [8017,8020,8023,8039,8096,8097,8104,8105,8111,8116,8120,8141],
    "neve" => [8040],
    "agua" => [8042,8043,8044,8045,8130,8131,8132,8133],
    "praia" => [8094,8134,8135,8140],
    "caverna" => [8029,8032,8101,8102,8103,8110],
    "interior" => [8027,8030,8031,8041,8050],
    "star" => [8058,8059,8060,8061,8062],
    "liga" => [8033],
    "zero_lab" => [8052,8053,8054,8055,8056]
  }.freeze
  MAP_FAMILIES = begin
    ret = {}
    GROUPS.each do |family, ids|
      ids.freeze
      ids.each { |id| ret[id] = family }
    end
    ret.freeze
  end
  # Only exact host map + native trainer type + native trainer name. No heuristic.
  LEADERS = {
    8005 => ["PALDEA_QA_IONO", "Iono", "ginasio"].freeze,
    8006 => ["PALDEA_QA_KOFU", "Kofu", "ginasio"].freeze,
    8009 => ["PALDEA_QA_LARRY", "Larry", "ginasio"].freeze,
    8010 => ["PALDEA_QA_TULIP", "Tulip", "ginasio"].freeze,
    8011 => ["PALDEA_QA_RYME", "Ryme", "interior"].freeze,
    8040 => ["PALDEA_QA_GRUSHA", "Grusha", "neve"].freeze
  }.freeze
  PROTECTED = ["star","liga","interior","caverna","zero_lab"].freeze
  COAST = [8000,8005,8007,8017,8019,8021,8022,8024,8025,8026,8028,8042,8043,8044,8045,8094,8130,8131,8132,8133,8134,8135,8140].freeze
  WATER = [:StillWater,:MovingWater,:Underwater].freeze
  GRASS = [:Grass,:TallGrass].freeze
  SNOW = [:Snow,:Ice].freeze

  def self.explicit_override?
    return true if !defined?($game_temp) || !$game_temp || !$game_temp.respond_to?(:battle_rules)
    rules = $game_temp.battle_rules
    return true if !rules.respond_to?(:[])
    return true if !rules["backdrop"].nil? || !rules["base"].nil?
    return true if !defined?($PokemonGlobal) || !$PokemonGlobal
    return true if !$PokemonGlobal.respond_to?(:nextBattleBack)
    return !!$PokemonGlobal.nextBattleBack
  rescue StandardError
    return true
  end

  def self.leader_family(map_id, battle)
    row = LEADERS[map_id]
    return nil if !row || !battle.respond_to?(:opponent)
    foe = battle.opponent
    if foe.is_a?(Array)
      return nil if foe.length != 1
      foe = foe[0]
    end
    return nil if !foe || !foe.respond_to?(:trainer_type) || !foe.respond_to?(:name)
    return row[2] if foe.trainer_type.to_s == row[0] && foe.name == row[1]
    return nil
  end

  def self.family_for(map_id, battle, aquatic)
    fam = MAP_FAMILIES[map_id]
    return nil if !fam
    lead = leader_family(map_id, battle)
    return lead if lead
    # Fixed story arenas and interiors cannot become generic outdoor scenes.
    return fam if PROTECTED.include?(fam)
    env = battle.environment
    return "zero" if map_id == 8051 && (env == :Cave || aquatic)
    return "agua" if aquatic
    if map_id == 8011
      return SNOW.include?(env) ? "neve" : "cidade"
    end
    return "campo" if GRASS.include?(env)
    return "floresta" if env == :ForestGrass || env == :Forest
    return "montanha" if env == :Rock
    return "neve" if SNOW.include?(env)
    if env == :Sand
      return "deserto" if map_id == 8034
      return "praia" if COAST.include?(map_id)
    end
    return fam
  end

  def self.terrain_base(family, environment, original_base, aquatic)
    case family
    when "campo"
      return "grass" if GRASS.include?(environment) || original_base == "grass"
    when "caminho"
      return "puddle" if environment == :Puddle || original_base == "puddle"
      return "grass" if GRASS.include?(environment) || original_base == "grass"
    when "floresta"
      return "grass" if environment == :ForestGrass || GRASS.include?(environment) || original_base == "grass"
    when "deserto", "praia"
      return "sand" if environment == :Sand || original_base == "sand"
    when "agua"
      return "water" if aquatic || original_base == "water"
    when "caverna"
      return "water" if aquatic || original_base == "water"
      return "ice" if environment == :Ice || original_base == "ice"
    when "neve"
      return "ice" if environment == :Ice || original_base == "ice"
    when "zero"
      return "water" if aquatic || original_base == "water"
    end
    return nil
  end

  # Mirrors QA02 Scene_Initialize (Section188, lines 94-132).
  # The pack uses local PNGs. GIF is recognized by Essentials too; no foreign
  # RTP/archived resolution is accepted as proof of a complete local family.
  def self.asset_state(stem)
    local = [stem + ".png", stem + ".gif"].find { |path| File.file?(path) }
    if respond_to?(:pbResolveBitmap, true)
      resolved = send(:pbResolveBitmap, stem)
      return :missing if !resolved && !local
      return :unsafe if !resolved || !local
      return :unsafe if File.expand_path(resolved) != File.expand_path(local)
    end
    return local ? :ready : :missing
  end

  def self.resolve_time(stem, part, suffix)
    if suffix
      timed = stem + "_" + suffix
      state = asset_state(timed + part)
      return timed if state == :ready
      return nil if state == :unsafe
    end
    return stem if asset_state(stem + part) == :ready
    return nil
  end

  def self.complete_family?(family, base, suffix)
    stem = PREFIX + family
    return false if !resolve_time(stem, "_bg", suffix)
    return false if !resolve_time(stem, "_message", suffix)
    base_stem = base ? stem + "_" + base : stem
    # Scene selects base0's suffix for both bases; validate base1 at that exact
    # selected suffix. Do not permit engine fallback to a generic unprefixed base.
    selected = resolve_time(base_stem, "_base0", suffix)
    return false if !selected
    return asset_state(selected + "_base1") == :ready
  end

  # Tile 385 may be ordinary land to the engine, but host a witnessed
  # natural encounter at an urban map's authored outskirts.
  def self.urban_natural_visual(map, battle, aquatic)
    return nil if aquatic || MAP_FAMILIES[map.map_id] != "cidade"
    return nil unless [nil, :None, :Grass, :TallGrass, :Snow, :Ice].include?(battle.environment)
    return nil unless defined?(BlueKalosAndroidBoot) && BlueKalosAndroidBoot.owned?
    return nil unless defined?(PaldeaWildUrbanWideQA) && PaldeaWildUrbanWideQA.ready? &&
                      defined?(PaldeaAuthoredWildIdentityQA) && $game_player
    return nil unless $PokemonGlobal.respond_to?(:partner) && !$PokemonGlobal.partner &&
                      !Thread.current[:paldea_titan_local] && !Thread.current[:paldea_zero_target]
    return nil if defined?(PaldeaQATitanAudio) && PaldeaQATitanAudio.respond_to?(:scope) &&
                  PaldeaQATitanAudio.scope
    return nil unless PaldeaAuthoredWildIdentityQA.authenticated_final_battle?(battle)
    row = PaldeaWildUrbanWideQA::DATA[map.map_id]
    return nil unless row && row["groups"].is_a?(Array)
    xy = [$game_player.x, $game_player.y]
    matches = []
    row["groups"].each do |group|
      %w[ground open].each do |source|
        matches << [group["habitat"], source.to_sym] if group[source].include?(xy)
      end
    end
    return nil unless matches.length == 1
    habitat, source = matches.first
    return nil unless PaldeaWildUrbanWideQA.witness?(map, xy, source)
    case habitat
    when "prairie"
      ["campo", "grass"] unless SNOW.include?(battle.environment)
    when "snowfield"
      ["neve", nil]
    end
  rescue StandardError, ScriptError
    nil
  end

  def self.apply_visual(battle, previously_explicit)
    return if previously_explicit || explicit_override?
    return if !defined?($game_map) || !$game_map || !$game_map.respond_to?(:map_id)
    map_id = $game_map.map_id
    return unless MAP_FAMILIES.key?(map_id)
    return if !battle.respond_to?(:backdrop) || !battle.respond_to?(:backdropBase) ||
              !battle.respond_to?(:backdrop=) || !battle.respond_to?(:backdropBase=) ||
              !battle.respond_to?(:environment) || !battle.respond_to?(:time)
    old_back = battle.backdrop
    old_base = battle.backdropBase
    # Respect any existing custom selector or an explicit nondefault map BG.
    return unless old_back == "indoor1" || old_back == "water"
    env = battle.environment
    aquatic = WATER.include?(env) || ($PokemonGlobal.respond_to?(:surfing) && $PokemonGlobal.surfing)
    natural_visual = urban_natural_visual($game_map, battle, aquatic)
    family = natural_visual ? natural_visual[0] : family_for(map_id, battle, aquatic)
    return if !family
    suffix = (battle.time == 1) ? "eve" : ((battle.time == 2) ? "night" : nil)
    base = natural_visual ? natural_visual[1] : terrain_base(family, env, old_base, aquatic)
    if !complete_family?(family, base, suffix)
      return if base.nil?
      base = nil
      return unless complete_family?(family, nil, suffix)
    end
    begin
      battle.backdrop = "paldea_" + family
      battle.backdropBase = base
    rescue StandardError
      # Fail closed. Roll back both visual fields separately; never swallow
      # errors from the engine's own prepare_battle.
      begin
        battle.backdrop = old_back
      rescue StandardError
      end
      begin
        battle.backdropBase = old_base
      rescue StandardError
      end
    end
  rescue StandardError
    # Visual validation/selection alone is optional. Leave the engine result.
    return nil
  end

  module Preparation
    def prepare_battle(battle)
      explicit_before = PaldeaQABattlebacksVisual.explicit_override?
      result = super
      PaldeaQABattlebacksVisual.apply_visual(battle, explicit_before)
      return result
    end
  end

  def self.bind!
    return false unless defined?(BattleCreationHelperMethods)
    return false unless BattleCreationHelperMethods.respond_to?(:prepare_battle, true)
    singleton = BattleCreationHelperMethods.singleton_class
    return true if singleton.ancestors.include?(Preparation)
    singleton.prepend(Preparation)
    return true
  rescue StandardError
    return false
  end
end
