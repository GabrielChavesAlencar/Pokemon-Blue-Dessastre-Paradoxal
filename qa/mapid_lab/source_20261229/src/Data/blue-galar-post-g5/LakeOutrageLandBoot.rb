module MapIDGalarLakeOutrageLandBoot
 extend self
 DATA="Data/blue-galar-post-g5/WildAreaClimateApproved_LakeOutrageLand.rb".freeze
 SHA="cf9c51a1258dff923715feac99bd11f6d954a8a31e1092c72a711395a1e8b3be".freeze
 LIFE="Data/blue-galar-post-g5/MapIDGalarLakeOutrageLandActorLifecycle.rb".freeze
 LIFE_SHA="1cd27733b5095265becbd59b7c076c0352d0b3aed4ff46d1034e15211f467b93".freeze
 def ready?;@ready==true;end
 def activate!
  return true if ready?
  return false if @busy||@attempted
  return false unless defined?(MapIDGalarVerifiedVisibleWaterBoot)&&MapIDGalarVerifiedVisibleWaterBoot.ready?&&defined?(MapIDGalarWildAreaClimateRuntime)&&MapIDGalarWildAreaClimateRuntime.count_new_tables==358&&!MapIDGalarWildAreaClimateRuntime.active_map?(7054)&&MapIDGalarEncounterBridge.approved_count==350
  @busy=true
  begin
   @attempted=true
   raise "exact Lake land lifecycle payload" unless MapIDGalarEncounterBridge.validate_file(LIFE,LIFE_SHA)
   load LIFE
   raise "verified native Lake land source release refused" unless MapIDGalarWildAreaClimateRuntime.add_verified_release!(release_id:"LakeOutrageLand",release_sha256:SHA)&&MapIDGalarWildAreaClimateRuntime.count_new_tables==376&&MapIDGalarActiveDailyWeatherGate.active_daily_maps.include?(7054)
   raise "native vehicle lifecycle refused" unless MapIDGalarLakeOutrageLandActorLifecycle.install!&&MapIDGalarLakeOutrageLandActorLifecycle.ready?
   @ready=true;Paldea02.note("MAPID_GALAR_LAKE_OUTRAGE_LAND_READY 18 source tables; exact Water Bike gate and native walking lifecycle");true
  rescue StandardError,ScriptError=>e
   Paldea02.note("MAPID_GALAR_LAKE_OUTRAGE_LAND_REFUSED #{e.class}: #{e.message}");false
  ensure
   @busy=false
  end
 end
 module Hook
  def note(m);r=super;MapIDGalarLakeOutrageLandBoot.activate! if m.to_s.start_with?("MAPID_GALAR_THREE_MAP_VISIBLE_WATER_READY","MAPID_GALAR_WILD_BATCH06_READY","PALDEA_FASTBOOT_FINISH");r;end
 end
end
Paldea02.singleton_class.prepend(MapIDGalarLakeOutrageLandBoot::Hook) unless Paldea02.singleton_class.ancestors.include?(MapIDGalarLakeOutrageLandBoot::Hook)
MapIDGalarLakeOutrageLandBoot.activate!
