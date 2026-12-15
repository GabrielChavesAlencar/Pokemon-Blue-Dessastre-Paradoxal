# Exact Android v6 companion candidate. Do not expose before native copy smoke.
module BluePocoPaldeaEntries
  N = BluePocoPaldeaNative
  REGION = "PALDEA".freeze
  NPC_NAME = "Agente Regional Paldea".freeze
  PARTNERS = [:SPRIGATITO,:FUECOCO,:QUAXLY].freeze
  # Snapshot sources used to audit these hooks. Refuse changed ones at bind.
  PLUGIN_PIN = "f26052741aae78f33ad953350d644d606f1093fdc77417c0899d84a694ec901d".freeze
  TRAVEL_PIN = "ac4feca1c24039ef2d1b6eddbf9699ff6a4d48194e920bc6e41f7a89dae282d8".freeze

  def self.ready?
    @ready == true
  end

  def self.requires_game_data?
    required = {
      GameData::Species=>[:SPRIGATITO,:FUECOCO,:QUAXLY,:LECHONK,:KORAIDON,:MIRAIDON,:HOUNDOUR,:HOUNDOOM,
                          :SKWOVET,:PAWMI,:SHROODLE,:YUNGOOS,:NYMBLE,:TAROUNTULA,:TEDDIURSA],
      GameData::Ability=>[:OVERGROW,:BLAZE,:TORRENT,:CHEEKPOUCH,:UNBURDEN,:STAKEOUT,:SWARM,:INSOMNIA,:PICKUP],
      GameData::Move=>[:SCRATCH,:TAILWHIP,:LEAFAGE,:TACKLE,:LEER,:EMBER,:POUND,:GROWL,:WATERGUN,:BITE,
                      :WORKUP,:ROUND,:STRUGGLEBUG,:DOUBLEKICK,:BUGBITE,:ASSURANCE,:FURYCUTTER,:FURYSWIPES],
      GameData::Item=>[:POKEBALL,:REVIVE,:BICYCLE,:TERAORB]
    }
    required.all? { |type,ids| ids.all? { |id| type.exists?(id) } } &&
      Battle::AI.method_defined?(:pbRegisterEnemySpecialAction) &&
      Battle.method_defined?(:pbCanTerastallize?)
  end

  # Terrain is checked in the native Game_Map, not inferred from PNG pixels.
  # A terrain probe is scoped to the disposable candidate and attaches no NPC.
  def self.point_probe?(point, edge=nil)
    id,x,y,dir=point
    return false unless N.active?(id)
    map=Game_Map.new
    map.instance_variable_set(:@blue_lab_terrain_probe,true)
    map.setup(id)
    sane=map.valid?(x,y) && map.events.values.none?{|entry| entry.x==x && entry.y==y}
    return false unless sane
    return map.passable?(x,y,dir) if edge.nil?
    return false unless map.valid?(edge[1],edge[2]) &&
      map.events.values.none?{|entry| entry.x==edge[1] && entry.y==edge[2]}
    map.passable?(x,y,dir) && map.passable?(edge[1],edge[2],edge[3])
  rescue StandardError
    false
  end

  module PhysicalReceipt
    def offer_physical(*args,&block)
      start=BlueMapIDLabRegionalStart
      pending=start.prologue_pending?(BluePocoPaldeaEntries::REGION)
      result=super
      if pending && result==:granted
        pokemon=$player&.party&.first
        region=BluePocoPaldeaEntries::REGION
        if start.record_prologue_starter!(region,pokemon)
          start.finish_prologue!(region)
        end
      end
      result
    end
  end

  module SceneProvider
    def verified_spawn(region)
      return super unless region == BluePocoPaldeaEntries::REGION
      return nil unless BluePocoPaldeaEntries.ready? && exact_world?(load_data("Data/MapInfos.rxdata"))
      BluePocoPaldeaEntries::N::INITIAL.dup
    end
  end

  module RegionalStart
    def scene_point(region)
      return super unless region == BluePocoPaldeaEntries::REGION
      # Same stock prereqs, except Paldea's body is internally namespaced
      # and already verified before this method. Never fake an existing Map.
      return nil unless BluePocoPaldeaEntries.ready? && @lab_enabled.equal?(true) &&
        BlueRegionTravel.installed? && !File.exist?("Data/blue-compile-request.txt") &&
        !%w[Kanto Johto Hoenn Sinnoh].any? { |item| File.exist?("#{item} pilot.json") }
      candidate=BlueMapIDRegionalPrologue.verified_spawn(region)
      point=BluePocoPaldeaEntries::N::INITIAL
      return nil unless candidate == point && BluePocoPaldeaEntries::N.boot_point?(point)
      point.dup.freeze
    rescue StandardError
      nil
    end
  end

  module Travel
    def source_valid?(state)
      return super unless state.is_a?(Hash) && state["current"] == BluePocoPaldeaEntries::REGION
      state["version"] == 1 && BluePocoPaldeaEntries.ready? && installed? &&
        BlueRegions.known?(BluePocoPaldeaEntries::REGION)
    end
    def destination(state,key)
      return super unless key == BluePocoPaldeaEntries::REGION
      return nil unless state.is_a?(Hash) && state["version"]==1 && state["current"] != key &&
        BluePocoPaldeaEntries.ready? && installed? && BlueRegions.unlocked(state).include?(key)
      n=BluePocoPaldeaEntries::N
      return nil unless BluePocoPaldeaEntries.point_probe?(n::ARRIVAL,n::AGENT)
      n::ARRIVAL.dup
    rescue StandardError
      nil
    end
    def at_departure_town?(state)
      return super unless state.is_a?(Hash) && state["current"] == BluePocoPaldeaEntries::REGION
      n=BluePocoPaldeaEntries::N
      BluePocoPaldeaEntries.ready? && $game_map && $game_map.map_id==n::AGENT[0] &&
        $game_map.events.values.any?{|e| e.name==BluePocoPaldeaEntries::NPC_NAME && [e.x,e.y]==n::AGENT[1,2]}
    end
    def attach_agents(map)
      result=super
      n=BluePocoPaldeaEntries::N
      return result unless BluePocoPaldeaEntries.ready? && map&.map_id==n::AGENT[0] &&
        map.events.is_a?(Hash) && $PokemonGlobal&.respond_to?(:blue_regions)
      state=$PokemonGlobal.blue_regions
      return result unless state.is_a?(Hash) && state["version"]==1 && state["current"]==BluePocoPaldeaEntries::REGION
      x,y,dir=n::AGENT[1,3]
      ax,ay,arrival_dir=n::ARRIVAL[1,3]
      return result if map.events.values.any? { |actor| actor.name==BluePocoPaldeaEntries::NPC_NAME ||
        [[ax,ay],[x,y]].include?([actor.x,actor.y]) }
      return result unless map.valid?(ax,ay) && map.valid?(x,y) &&
        map.passable?(ax,ay,arrival_dir) && map.passable?(x,y,dir)
      name=BlueRegionTravel.const_get(:DECADES_AGENT_GRAPHIC)
      return result unless pbResolveBitmap("Graphics/Characters/#{name}")
      event=RPG::Event.new(x,y)
      event.id=(map.events.keys.max || 0)+1
      event.name=BluePocoPaldeaEntries::NPC_NAME
      page=event.pages.first
      page.graphic.character_name=name
      page.graphic.direction=dir
      page.trigger=0
      page.list=[RPG::EventCommand.new(355,0,["BlueRegionTravel.agent(true)"]),RPG::EventCommand.new(0,0,[])]
      map.events[event.id]=Game_Event.new(map.map_id,event,map)
      result
    end
  end

  # Explicit scoped candidate activation; intentionally not invoked by the ZIP.
  def self.bind!(crypto)
    return true if ready?
    return false unless BlueKalosAndroidBoot.owned? && N.active?(N::INITIAL.first)
    return false unless crypto.sha256(File.binread("Data/PluginScripts.rxdata")) == PLUGIN_PIN &&
      crypto.sha256(File.binread("Data/kalos-android-travel.rb")) == TRAVEL_PIN
    return false unless BlueRegions.known?(REGION) && BlueRegions.circuit.include?(REGION) &&
      BlueMapIDRegionalPrologue.exact_world?(load_data("Data/MapInfos.rxdata")) &&
      requires_game_data? && N.boot_point?(N::INITIAL) && N.boot_point?(N::ARRIVAL) && N.boot_point?(N::AGENT)
    start=BlueMapIDLabRegionalStart
    ranges=start.const_get(:REGION_MAPS,false)
    partners=start.const_get(:PARTNERS,false)
    return false unless ranges.is_a?(Hash) && partners.is_a?(Hash) &&
      !ranges.key?(REGION) && !partners.key?(REGION) && start.respond_to?(:scene_point) &&
      start.respond_to?(:finish_prologue!) && BlueRegionTravel.respond_to?(:attach_agents)
    start.send(:remove_const,:REGION_MAPS)
    start.const_set(:REGION_MAPS,ranges.merge(REGION=>(8000...8032)).freeze)
    start.send(:remove_const,:PARTNERS)
    start.const_set(:PARTNERS,partners.merge(REGION=>PARTNERS).freeze)
    BlueMapIDRegionalPrologue.singleton_class.prepend(SceneProvider)
    start.singleton_class.prepend(RegionalStart)
    PaldeaOpeningStarter.singleton_class.prepend(PhysicalReceipt)
    BlueRegionTravel.singleton_class.prepend(Travel)
    @ready=true
  rescue StandardError
    false
  end
end
