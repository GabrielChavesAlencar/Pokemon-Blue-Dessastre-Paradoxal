# Source-backed Casseroya Lake Water roster; native water terrain only.
# https://bulbapedia.bulbagarden.net/wiki/Casseroya_Lake, Lake (water surface/underwater)
# 2D water encounters adapt submerged spawns because no free underwater dive map.
# Localized southern/eastern lake species held until exact subregion proof.
module MapIDPaldeaAquatic
  ROSTER = {
   8036=>[
    [20,:GOLDUCK,49,55],[60,:SLOWPOKE,49,55],[15,:SLOWBRO,49,55],
    [1,:VAPOREON,49,55],[40,:DRATINI,49,52],[10,:DRAGONAIR,50,54],
    [30,:AZUMARILL,49,50],[20,:DREDNAW,49,55],[30,:VELUZA,49,55],
    [30,:DONDOZO,49,55],[20,:TATSUGIRI,49,55],[20,:TATSUGIRI_1,49,55],[20,:TATSUGIRI_2,49,55]
   ].map(&:freeze).freeze
  }.freeze
  RATE=10
  def self.rows(mid)
    ROSTER[mid]&.select{|r| GameData::Species.exists?(r[1])}
  end
  def self.here?
    map=$game_map;p=$game_player
    map && p && $PokemonGlobal&.surfing && ROSTER.key?(map.map_id)
  end
  def self.water_here
    return unless identity_bound? && here? && $player && $player.party.any?{|mon| mon.able?}
    p=$game_player;m=$game_map
    return unless m.valid?(p.x,p.y) && m.terrain_tag(p.x,p.y).can_surf_freely
    return if m.events.values.any?{|e|e.at_coordinate?(p.x,p.y) && !e.through}
    # Prefer native current surface. Never classify ground or static Titan as wild.
    list=rows(m.map_id)
    return if list.nil? || list.empty?
    [:Water,RATE,list]
  end
  module Habitat
    def managed?
      MapIDPaldeaAquatic.here? || super
    end
    def here
      return MapIDPaldeaAquatic.water_here if MapIDPaldeaAquatic.here?
      super
    end
    def dex_maps
      (super+MapIDPaldeaAquatic::ROSTER.keys).uniq.freeze
    end
    def dex_methods(mid,variant)
      result=super
      list=MapIDPaldeaAquatic.rows(mid)
      return result if list.nil? || list.empty?
      result.merge(:Water=>(result.fetch(:Water,[])+list).uniq.freeze).freeze
    end
  end
  # Casseroya's existing authored bank events remain intact and use original receipt.
  # Contact entry onto native *water* is also allowed after the same actual Titan
  # receipt and only during Mount's own guarded native jump.
  module Lake
    def ready?
      return true if MapIDPaldeaMount.launching? && MapIDPaldeaMount.swim? &&
        $game_map && $game_map.map_id==8036 &&
        $game_player.pbFacingTerrainTag.can_surf_freely
      super
    end
  end
  module Identity
    def scope
      prior=super
      return prior if prior
      return nil unless MapIDPaldeaAquatic.identity_bound? && BlueCampaign.active? &&
        MapIDPaldeaFieldEncounter.live? && MapIDPaldeaAquatic.here? && 
        PaldeaWildNaturalRoutesPilotQA.has_able_party?
      context=MapIDPaldeaFieldEncounter.instance_variable_get(:@scope)
      entry=MapIDPaldeaAquatic.water_here
      return nil unless context.is_a?(Hash) && entry && context[:method]==:Water
      [context,entry]
    end
  end
  # The older QA guard is inactive in production. Reuse its exact six
  # authenticated-identity hooks, BUT never set its global @bound flag.
  # Our scope only grants a receipt for native Water steps in this roster.
  def self.identity_bound?; @identity_bound==true;end
  def self.bind_identity!
    return true if identity_bound?
    return false unless defined?(PaldeaAuthoredWildIdentityQA) &&
      defined?(BlueEvolutionScaling::WildEncounters) && defined?(BlueJourney::WildTeams) &&
      defined?(BluePaldeaHabitat::NativeStep) && defined?(MapIDPaldeaFieldEncounter::NativeTrigger) &&
      PokemonEncounters.ancestors.include?(BlueEvolutionScaling::WildEncounters) &&
      PokemonEncounters.ancestors.include?(BluePaldeaHabitat::NativeStep) &&
      Object.ancestors.include?(MapIDPaldeaFieldEncounter::NativeTrigger) &&
      Object.ancestors.include?(BlueJourney::Wild) &&
      Battle.ancestors.include?(BlueJourney::WildTeams)
    guard=PaldeaAuthoredWildIdentityQA
    # Reuse only the audited original source owner, not a replacement
    # module that may happen to define similarly named methods.
    source=guard.method(:matches?).source_location
    return false unless source && File.expand_path(source[0])==
      File.expand_path("Data/blue-paldea-integrated-qa/PaldeaAuthoredWildIdentityQA.rb")
    pairs=[[PokemonEncounters,guard::Selection],
      [BlueEvolutionScaling.singleton_class,guard::Evolution],
      [WildBattle.singleton_class,guard::BattleEntry],
      [Object,guard::Generation],
      [BlueStory.singleton_class,guard::StoryPolicy],
      [Battle,guard::FinalBattle]]
    pairs.each do |klass,mod|
      klass.prepend(mod) unless klass.ancestors.include?(mod)
    end
    return false unless pairs.all?{|klass,mod|klass.ancestors.include?(mod)}
    @identity_bound=true
    Paldea02.note("MAPID_PALDEA_AQUATIC_IDENTITY_READY hooks=6 water_only=true")
    true
  rescue StandardError,ScriptError=>e
    @identity_bound=false
    Paldea02.note("MAPID_PALDEA_AQUATIC_IDENTITY_REFUSED #{e.class}")
    false
  end
  def self.bind!
    return false unless defined?(BluePaldeaHabitat) && defined?(MapIDPaldeaMount)
    return false unless bind_identity!
    BluePaldeaHabitat.singleton_class.prepend(Habitat) unless BluePaldeaHabitat.singleton_class.ancestors.include?(Habitat)
    if defined?(PaldeaAuthoredWildIdentityQA)
      PaldeaAuthoredWildIdentityQA.singleton_class.prepend(Identity) unless PaldeaAuthoredWildIdentityQA.singleton_class.ancestors.include?(Identity)
    end
    if defined?(PaldeaAndroidCasseroyaRide)
      PaldeaAndroidCasseroyaRide.singleton_class.prepend(Lake) unless PaldeaAndroidCasseroyaRide.singleton_class.ancestors.include?(Lake)
    end
    @bound=true
    Paldea02.note("MAPID_PALDEA_AQUATIC_READY maps=#{ROSTER.size} rows=#{ROSTER.values.flatten(1).size}")
    true
  end
  module Boot
    def note(msg)
      ret=super
      MapIDPaldeaAquatic.bind! if msg.to_s.start_with?("PALDEA_FASTBOOT_FINISH")
      ret
    end
  end
  def self.install_boot!
    return false unless defined?(Paldea02)
    Paldea02.singleton_class.prepend(Boot)
    # wait for all native habitat loaders during verified boot
    true
  end
end

