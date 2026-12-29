# Candidate only. This file is not installed or enabled.
# Final preload injection must use exact, validated release files and explicit activation.
module MapIDPaldeaRaidRuntime
  ENABLED=true
  SUPPORTED_COPY_NAMES=[
    "BlueMapID-Paldea-OFFLINE-QA-westroad00a1",
    "Pokemon Blue - MapID Windows Portatil"
  ].freeze
  ROOT_PART="Data/blue-paldea-tera-raid"
  @items_ready=false
  @runtime=nil
  @activation_failed=false
  @copy_ok=nil
  def self.release_copy?
    return false unless ENABLED && defined?(MapIDPortable::ROOT)
    return @copy_ok unless @copy_ok.nil?
    root=File.realpath(MapIDPortable::ROOT)
    @copy_ok=SUPPORTED_COPY_NAMES.include?(File.basename(root)) &&
      File.realpath(System.data_directory)==File.realpath(File.join(root,"UserData"))
  rescue StandardError
    false
  end
  def self.data_root
    File.join(MapIDPortable::ROOT,ROOT_PART)
  end
  def self.read_code(name)
    raise "invalid raid module path" unless name.match?(/\A[A-Za-z0-9_]+\.rb\z/)
    path=File.join(data_root,name)
    raise "missing verified raid module #{name}" unless File.file?(path)
    resolved=File.realpath(path);root=File.realpath(data_root)
    raise "raid module outside intended data root" unless File.dirname(resolved)==root
    load resolved
  end
  def self.bind_items!
    return true if @items_ready
    return false unless release_copy?
    read_code("MapIDPaldeaRaidMaterialsV3.rb")
    read_code("MapIDPaldeaRaidExtraRewardsV4.rb")
    read_code("MapIDPaldeaRaidMaterialHoldRestrictionV2.rb")
    raise "native raid materials failed" unless MapIDPaldeaRaidMaterials.bind!
    raise "native raid consumables failed" unless MapIDPaldeaRaidExtraRewards.bind!
    raise "native material restriction failed" unless MapIDPaldeaRaidMaterialHoldRestriction.bind!
    read_code("RaidWorldRelease.rb")
    @items_ready=true
  rescue StandardError=>e
    log_failure("items",e);false
  end
  def self.log_failure(part,error)
    # No save content or personal data in diagnostics; only native error type and message.
    puts "MAPID_TERA_RAID_#{part}_REFUSED #{error.class}: #{error.message}"
  end
  def self.actual_gate?
    @items_ready && defined?(MapIDPaldeaRaidWorld::Gate) &&
      MapIDPaldeaRaidWorld::Gate.open?($PokemonGlobal,$bag)
  end
  def self.activate_if_ready!(cold:false)
    return false unless actual_gate? && !@activation_failed
    return true if @runtime
    return false if @starting
    @starting=true
    begin
      %w[raid_portable_support.rb raid_portable_data.rb blue_paldea_tera_catalog.rb
         blue_paldea_tera_npcs.rb blue_paldea_tera_individual.rb NativeMappingRecords.rb
         VerifiedRaidAnchors.rb NativeFactoryRelease.rb NativeBossBuilder.rb
         NativeCombatRelease.rb TeraRaidSchedulerRelease.rb NativePilotBridgeRelease.rb
         MapIDTeraRaidHUDRelease.rb MapIDRaidPokemonSelectorV2.rb
         MapIDPaldeaRaidInteraction.rb RaidCrystalBinding.rb MapIDPaldeaRaidTownMap.rb].each{|name|read_code(name)}
      catalog=BluePaldeaTeraRaid::Catalog.load
      roster=BluePaldeaTeraRaid::NpcRoster.load
      individual=BluePaldeaTeraRaid::BossIndividual.load
      registry=BluePaldeaTeraRaid::DailyRegistry.new(catalog)
      extra=MapIDPaldeaRaidMaterials::ITEM_MAP.merge(MapIDPaldeaRaidExtraRewards::ITEM_MAP)
      raise "incomplete native rewards" unless extra.size==205
      mapping=BluePaldeaTeraRaid::NativeMappingRecords.create(extra)
      anchors=MapIDPaldeaRaidVerifiedAnchors::ROWS
      raise "invalid verified anchor pool" unless anchors.size==161 && anchors.all?{|r|r["engine_verified"]==true}
      factory=BluePaldeaTeraRaid::NativeFactory.new(mapping:mapping,roster:roster,allow_visual_fallback:true)
      boss_builder=BluePaldeaTeraRaid::NativeBossBuilder.new(individual:individual)
      controller=MapIDPaldeaRaidInteraction::Controller.new(catalog:catalog,mapping:mapping)
      raise "native Pokemon selector unavailable" unless MapIDRaidPokemonSelector.bind!(authorized:true)
      coordinator=nil
      # Explicit native actual-stage provider; never infer badges from encounter level.
      stage=->(_player,_den){
        snap=coordinator.send(:snapshot)
        raise "raid progression unavailable" unless snap && snap["stage"].is_a?(Integer)
        snap["stage"]
      }
      # This authorization override is ONLY constructed inside the verified release copy
      # and does not exist in disposable pilot code. ENABLED remains false pending tests.
      release_bridge=Class.new(BluePaldeaTeraRaid::NativePilotBridge) do
        def authorized?
          MapIDPaldeaRaidRuntime.release_copy? && MapIDPaldeaRaidRuntime.actual_gate?
        end
      end
      bridge=release_bridge.new(factory:factory,boss_builder:boss_builder,stage_provider:stage,host_selector:controller.host_selector)
      coordinator=MapIDPaldeaRaidWorld::Coordinator.new(catalog:catalog,registry:registry,mapping:mapping,
        anchors:anchors,active_count:69,combat:bridge,authorized_anchors:true)
      raise "controller binding failed" unless controller.bind!(coordinator,bridge,authorized:true)
      binder=MapIDPaldeaRaidCrystals::Binder.new(coordinator:coordinator,anchors:anchors,interaction:controller,authorized_copy:true)
      raise "town map binding refused" unless MapIDPaldeaRaidTownMap.bind!(coordinator,authorized:true)
      raise "crystal binder refused" unless MapIDPaldeaRaidCrystals.install!(binder)
      @runtime={coordinator:coordinator,binder:binder,controller:controller}.freeze
      binder.reconcile($game_map) if !cold && defined?($game_map) && $game_map
      true
    rescue StandardError,LoadError=>e
      log_failure("activation",e)
      MapIDPaldeaRaidTownMap.unbind if defined?(MapIDPaldeaRaidTownMap)
      @runtime=nil
      @activation_failed=true
      false
    ensure
      @starting=false
    end
  end
  module Boot
    def note(s)
      result=super
      if s.to_s.start_with?("PALDEA_FASTBOOT_FINISH") && MapIDPaldeaRaidRuntime.release_copy?
        if MapIDPaldeaRaidRuntime.bind_items! && defined?(Scene_Map)
          Scene_Map.prepend(LazyGate) unless Scene_Map.ancestors.include?(LazyGate)
        end
      end
      result
    end
  end
  module LazyGate
    def createSpritesets(*args,&block)
      # Continue/start: activate after native world/bag load but before cached
      # event sprites are constructed, so no stale event executes unbound.
      MapIDPaldeaRaidRuntime.activate_if_ready!(cold:true) if MapIDPaldeaRaidRuntime.release_copy?
      super
    end
    def update(*args,&block)
      result=super
      if MapIDPaldeaRaidRuntime.release_copy? && ($game_map && $game_map.map_id.between?(8000,8199))
        frame=Graphics.frame_count
        MapIDPaldeaRaidRuntime.activate_if_ready! if frame%60==0
      end
      result
    end
  end
  def self.install_boot!
    return false unless ENABLED && defined?(MapIDPortable::ROOT) &&
      SUPPORTED_COPY_NAMES.include?(File.basename(File.realpath(MapIDPortable::ROOT)))
    Paldea02.singleton_class.prepend(Boot) unless Paldea02.singleton_class.ancestors.include?(Boot)
    true
  end
end
