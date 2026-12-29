# Complete Batch05 native source candidate, lifecycle proof required before deployment
module MapIDGalarWildBatch05Boot
 extend self
 SHA256="4f2664eac9d860d4a3487e1f9eca28a769b9e64e25e5d655f70b19636c37b2c8".freeze
 def activate!
  return true if @ready
  return false if @busy||@attempted
  return false unless defined?(MapIDGalarWildAreaClimateRuntime)&&MapIDGalarWildAreaClimateRuntime.configured?&&MapIDGalarWildAreaClimateRuntime.active_daily_maps.sort==[7039,7040,7041,7042,7043,7045,7046,7047,7048,7049,7051]&&MapIDGalarWildAreaClimateRuntime.count_new_tables==214&&defined?(MapIDGalarFixedSectorBattlebacks)&&MapIDGalarFixedSectorBattlebacks.installed?&&defined?(MapIDGalarEastLakePureWaterBoot)&&MapIDGalarEastLakePureWaterBoot.ready?&&MapIDGalarEastLakePureWater.ready?&&MapIDGalarEastLakePureWater::CELLS.size==763
  @busy=true
  begin
   @attempted=true
   raise "Batch05 actual prior ownership" unless MapIDGalarEncounterBridge.approved_count==350&&MapIDGalarFixedRouteVisibleRuntime.source_tables_count==6&&MapIDGalarLaprasBaySpotCandidate.installed?&&MapIDGalarMineWoobatBridgeCandidate.installed?
   raise "Batch05 exact complete native release" unless MapIDGalarWildAreaClimateRuntime.add_verified_release!(release_id:"WildBatch05",release_sha256:SHA256)&&MapIDGalarWildAreaClimateRuntime.count_new_tables==322&&MapIDGalarActiveDailyWeatherGate.active_daily_maps.sort==[7039,7040,7041,7042,7043,7045,7046,7047,7048,7049,7050,7051,7053]&&MapIDGalarActiveFixedWeatherGate.active_fixed_maps==[7016,7018,7019]
   @ready=true;Paldea02.note("MAPID_GALAR_WILD_BATCH05_READY 108 new tables; 0 old normal replaced; 13 active daily maps");true
  rescue StandardError,ScriptError=>e
   Paldea02.note("MAPID_GALAR_WILD_BATCH05_REFUSED #{e.class}: #{e.message}");false
  ensure
   @busy=false
  end
 end
 module Hook
  def note(m);r=super;MapIDGalarWildBatch05Boot.activate! if m.to_s.start_with?("MAPID_GALAR_EASTLAKE_7042_WATER_READY","MAPID_GALAR_WILD_BATCH04_READY");r;end
 end
end
Paldea02.singleton_class.prepend(MapIDGalarWildBatch05Boot::Hook) unless Paldea02.singleton_class.ancestors.include?(MapIDGalarWildBatch05Boot::Hook)
MapIDGalarWildBatch05Boot.activate!
