# Integrated post-G5 candidate. Load explicitly from approved staged clone.
# No Game.exe launch, no save, no automatic bind on require.
module MapIDGalarPostG5Bridge
  extend self
  G6_ROOT="Data/blue-galar-sixth-eighth-gym"
  EXTRA_ROOT="Data/blue-galar-post-g5"
  FINALE_ROOT="Data/blue-galar-finale"
  E_ROOT="Data/blue-galar-complete-encounters"
  G6_FILES=%w[MapIDGalarSixthEighthGyms.rb NativeHost-G6-8.rb G6-8-NATIVE-DATA.rb NativeLoader-G6-8.rb].freeze
  E_FILES=%w[MapIDGalarCompleteEncounterData.rb MapIDGalarCompleteEncounters-CANDIDATE.rb MapIDGalarCompleteNativeAdapter-CANDIDATE.rb MapIDGalarVisibleActors-CANDIDATE.rb MapIDGalarBerryShake-CANDIDATE.rb MapIDGalarStaticEncounters-CANDIDATE.rb].freeze
  def load_candidates!
    return true if @loaded
    G6_FILES.each{|n|load File.join(G6_ROOT,n)}
    load File.join(EXTRA_ROOT,"Integrated-ExtraData.rb")
    load File.join(EXTRA_ROOT,"ExtraGeometryLoader.rb")
    E_FILES.each{|n|load File.join(E_ROOT,n)}
    load File.join(EXTRA_ROOT,"EncounterPendingData.rb")
    load File.join(EXTRA_ROOT,"EncounterBridge.rb")
    load File.join(E_ROOT,"MapIDGalarBayBeachGate-VNEXT.rb")
    load File.join(EXTRA_ROOT,"BayBeachData.rb")
    load File.join(EXTRA_ROOT,"BayBeachNativeOverlay.rb")
    MapIDGalarSixthEighthGyms::NativeHost.prepend(LocalChampionScope)
    MapIDGalarSixthEighthGyms::Campaign.prepend(FinaleOwnedActorsScope)
    @loaded=true
  end
  module LocalChampionScope
    def champion?
      defined?(MapIDGalarFinaleMount) && MapIDGalarFinaleMount.mounted? &&
        MapIDGalarFinale.complete?(:local_title) &&
        MapIDGalarFinale::NativeLocalTitle.owned?($PokemonGlobal,$player.id)
    end
  end
  module FinaleOwnedActorsScope
    # Do not re-add a G6 actor after finale has authentically reused its event.
    # First native setup still creates original actor for source witness.
    def actor_visible?(key)
      if defined?(MapIDGalarFinaleMount) && MapIDGalarFinaleMount.mounted?
        return false if key=="arrival_wyndon" # guarded physical gate records actual arrival
        if $game_map
          a=actors.values.find{|z|z["key"]==key && z["map"]==$game_map.map_id}
          e=a && $game_map.events[a["eid"]]
          return false if e && e.instance_variable_get(:@mapid_galar_finale_owned)
        end
      end
      super
    end
  end
  def bind!(badge6:, preferred_format:nil, old_body_proofs:{}, enable_finale:false, enable_bay_overlay:false, refresh_sprite:nil, music:nil, map_music:nil)
    raise "already bound" if @bound
    load_candidates!
    raise "G5 readiness required" unless MapIDGalarFifthGym.ready?
    @old_body_proofs=old_body_proofs
    @finale_enabled=enable_finale==true
    raise "badge milestone mismatch" unless BlueRegions.info("GALAR")["milestones"].include?(badge6)
    MapIDGalarG6Native.bind!(badge6:badge6,champion_milestone:nil,preferred_format:preferred_format||method(:native_preferred_format),
      music:music,map_music:map_music,refresh_sprite:refresh_sprite,finale_portal:method(:route10_finale),shared_portal:method(:hammerlocke_shared))
    MapIDGalarExtraGeometry.bind!(old_body_proofs:old_body_proofs)
    MapIDGalarBayBeachNativeOverlay.bind! if enable_bay_overlay==true
    raise "40-map partition not complete" unless (MapIDGalarG6NativeData::MAPS.keys | MapIDGalarIntegratedData::MAPS.keys).size==40
    @bound=true
    # Post-G5 bind can occur while the already-loaded Hammerlocke map
    # is still current. Native setup hooks only affect subsequent setups.
    # Inject now using exact existing event ownership/contact checks.
    if $game_map && MapIDGalarFifthGym.complete?
      MapIDGalarG6Native.inject($game_map,$game_map.map_id)
      MapIDGalarExtraGeometry.inject($game_map,$game_map.map_id)
    end
    true
  end
  # Actual player option source: MapIDPaldeaDoubleMode uses battlesize==1.
  # Ordinary trainer double only with two able Pok?mon on both sides.
  def native_preferred_format(foes)
    return "single" unless $PokemonSystem && $PokemonSystem.respond_to?(:battlesize) && $PokemonSystem.battlesize==1 && $player && $player.able_pokemon_count>=2
    able=Array(foes).flat_map{|t|t.party}.count{|p|p && !p.egg? && !p.fainted?}
    able>=2 ? "double" : "single"
  end
  def bound?;@bound==true;end
  def enable_finale!;raise "integration not bound" unless bound?;@finale_enabled=true;end
  def exact_eight_badges?
    return false unless MapIDGalarSixthEighthGyms.dragon_badge? && $PokemonGlobal && $player
    req=BlueRegions.info("GALAR")["milestones"]
    actual=BlueRegions.local_achievements($PokemonGlobal.blue_regions,"GALAR")
    req.size==8 && req.all?{|id|actual.include?(id)}
  end
  def probe_map(id)
    # No scene movement or save; create real native map and inject exact events,
    # preserving current map/owner state. Do not use terrain probe for actor check.
    m=Game_Map.new;m.setup(id);m
  end
  def verify_event(proof,probe_cache,expected_name=nil)
    mid=proof.fetch("map_id");eid=proof.fetch("event_id");xy=proof.fetch("xy")
    m=probe_cache[mid] ||= probe_map(mid)
    e=m.events[eid]
    raise "native event absent/mismatch #{mid}/#{eid} at #{xy}" unless e && [e.x,e.y]==xy && e.name.is_a?(String)
    name=expected_name || proof["name"]
    raise "native event label mismatch #{mid}/#{eid}" if name && e.name!=name
    {map_id:mid,event_id:eid,xy:xy,name:e.name}
  end
  def body_sources
    crypto=BlueMapIDKalosStartSeal.crypto
    MapIDGalarIntegratedData::BODY_SOURCES.each_with_object({}) do |(id,entry),h|
      if entry["path"] && entry["sha256"]
        r={path:entry["path"],sha256:entry["sha256"]}
        raise "body hash mismatch #{id}" unless MapIDGalarExtraGeometry.verify_body(r,crypto)
      else
        r=MapIDGalarExtraGeometry.resolve_old_body(id,expected:entry["sha256"],explicit:@old_body_proofs[id])
      end
      h[id]=r
    end
  end
  def prepare_finale_dependencies!
    %w[json digest].each do |name|
      begin;require name;rescue LoadError;end
    end
    need_json=!(defined?(JSON) && JSON.respond_to?(:parse))
    need_digest=!(defined?(Digest::SHA256) && Digest::SHA256.respond_to?(:file))
    if need_json || need_digest
      load File.join(EXTRA_ROOT,"VerifiedFinaleJsonData.rb") if need_json
      @compat_path=File.expand_path(File.join(EXTRA_ROOT,"compat"))
      @compat_added=!$LOAD_PATH.include?(@compat_path)
      $LOAD_PATH.unshift(@compat_path) if @compat_added
      # A native provider may exist but lack the needed API. Explicitly load
      # signed compatibility, not require's already-loaded shortcut.
      load File.join(@compat_path,"json.rb") if need_json
      load File.join(@compat_path,"digest.rb") if need_digest
    end
    raise "native JSON unavailable" unless defined?(JSON) && JSON.respond_to?(:parse)
    raise "native SHA unavailable" unless defined?(Digest::SHA256) && Digest::SHA256.respond_to?(:file)
  end
  def bind_finale_identity!
    load File.join(EXTRA_ROOT,"FinaleIdentity.rb") unless defined?(MapIDGalarFinaleIdentity)
    MapIDGalarFinaleIdentity.bind!(MapIDGalarFinaleMount.instance_variable_get(:@trainer_runner))
  end
  def mount_finale!
    return bind_finale_identity! if defined?(MapIDGalarFinaleMount) && MapIDGalarFinaleMount.mounted?
    raise "Finale explicit enable required" unless @finale_enabled && bound? && exact_eight_badges?
    raise "source binding conflict" unless MapIDGalarIntegratedData::PENDING.empty?
    begin
      prepare_finale_dependencies!
      load File.join(FINALE_ROOT,"NativeFinaleMount.rb")
    variant=MapIDGalarFifthGym.variant
    role_raw=variant=="shield" ? MapIDGalarIntegratedData::ROLE_MAPS_SHIELD : MapIDGalarIntegratedData::ROLE_MAPS_SWORD
    roles=role_raw.transform_keys(&:to_sym)
    probes={}
    gates=MapIDGalarIntegratedData::GATE_BINDINGS.each_with_object({}){|(k,v),h|h[k.to_sym]=verify_event(v,probes)}
    doors=MapIDGalarIntegratedData::DOOR_BINDINGS.each_with_object({}){|(k,v),h|h[k]=verify_event(v,probes)}
    reuse={}
    MapIDGalarIntegratedData::REUSE_CANDIDATES.each do |k,v|
      if k.start_with?("circhester_stadium:","stow_stadium:")
        next unless k.end_with?(":"+variant)
        reuse[k.split(":").first.to_sym]=verify_event(v,probes)
      else
        reuse[k.to_sym]=verify_event(v,probes)
      end
    end
    native_bodies=body_sources
    MapIDGalarFinaleMount.mount!(root:FINALE_ROOT,role_maps:roles,body_sources:native_bodies,
      edition_proc:-> {MapIDGalarFifthGym.variant},eight_badges_proc:method(:exact_eight_badges?),
      champion_milestone:nil,gate_bindings:gates,reuse_bindings:reuse,door_bindings:doors,
      visual_plan:File.join(FINALE_ROOT,"visual_plan.json"),weald_edges_path:File.join(FINALE_ROOT,"weald-altar-edges.json"))
    raise "Finale identity bind refused" unless bind_finale_identity!
    true
    ensure
      $LOAD_PATH.delete(@compat_path) if @compat_path && @compat_added
      @compat_path=nil;@compat_added=false
    end
  end
  def route10_finale(interpreter,row,target)
    return MapIDGalarG6Native.travel(target) unless @finale_enabled
    return false unless mount_finale!
    r=MapIDGalarFinaleMount.gate_before_transfer(interpreter,:enter_wyndon)
    case r
    when :advanced
      [$game_map.map_id,$game_player.x,$game_player.y]==target.first(3)
    when :already_done,:continue_transfer
      MapIDGalarG6Native.travel(target)
    else
      false
    end
  end
  def hammerlocke_shared(interpreter,row)
    return nil unless defined?(MapIDGalarFinaleMount) && MapIDGalarFinaleMount.mounted?
    data=MapIDGalarIntegratedData::SHARED_PORTAL
    return nil unless data["source_portal"]["map"]==row["map"] && data["source_portal"]["eid"]==row["eid"] && data["source_portal"]["cap"]==row["cap"]
    return nil unless MapIDGalarExtraGeometry.guard?("plant_arrival")
    # Prior arena receipt permits both destinations once finale opens Plant;
    # never duplicate the authenticated 7118 portal.
    next_actions=MapIDGalarFinale.progress.fetch(:next_actions,[])
    return MapIDGalarExtraGeometry.travel(data["plant_target"]) if next_actions.include?(:plant_arrive)||next_actions.include?(:post_plant_unlock)
    answer=pbMessage("Para onde deseja ir?",["Arena","Central eletrica","Cancelar"],3)
    return nil if answer==0
    return MapIDGalarExtraGeometry.travel(data["plant_target"]) if answer==1
    false
  end
  def weald_reopened?;defined?(MapIDGalarFinaleMount) && MapIDGalarFinaleMount.weald_open?;end
end

