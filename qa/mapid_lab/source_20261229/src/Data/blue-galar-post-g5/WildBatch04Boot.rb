# Complete Batch04 native source candidate, lifecycle proof required before deployment
module MapIDGalarWildBatch04Boot
 extend self
 SHA256="fcc23e27b82fdbfb5644b7b4f89f0fc3e8ddaa3163f6667a6d9302235c0fbf55".freeze
 def activate!
  return true if @ready
  return false if @busy||@attempted
  return false unless defined?(MapIDGalarWildAreaClimateRuntime)&&MapIDGalarWildAreaClimateRuntime.configured?&&MapIDGalarWildAreaClimateRuntime.active_daily_maps.sort==[7039,7040,7041,7042,7043,7045,7046,7047]&&MapIDGalarWildAreaClimateRuntime.count_new_tables==160&&defined?(MapIDGalarFixedSectorBattlebacks)&&MapIDGalarFixedSectorBattlebacks.installed?&&defined?(MapIDGalarEastLakePureWaterBoot)&&MapIDGalarEastLakePureWaterBoot.ready?&&MapIDGalarEastLakePureWater.ready?&&MapIDGalarEastLakePureWater::CELLS.size==763
  @busy=true
  begin
   @attempted=true
   raise "Batch04 actual prior ownership" unless MapIDGalarEncounterBridge.approved_count==350&&MapIDGalarFixedRouteVisibleRuntime.source_tables_count==6&&MapIDGalarLaprasBaySpotCandidate.installed?&&MapIDGalarMineWoobatBridgeCandidate.installed?
   raise "Batch04 exact complete native release" unless MapIDGalarWildAreaClimateRuntime.add_verified_release!(release_id:"WildBatch04",release_sha256:SHA256)&&MapIDGalarWildAreaClimateRuntime.count_new_tables==214&&MapIDGalarActiveDailyWeatherGate.active_daily_maps.sort==[7039,7040,7041,7042,7043,7045,7046,7047,7048,7049,7051]&&MapIDGalarActiveFixedWeatherGate.active_fixed_maps==[7016,7018,7019]
   @ready=true;Paldea02.note("MAPID_GALAR_WILD_BATCH04_READY 54 new tables; 0 old normal replaced; 11 active daily maps");true
  rescue StandardError,ScriptError=>e
   Paldea02.note("MAPID_GALAR_WILD_BATCH04_REFUSED #{e.class}: #{e.message}");false
  ensure
   @busy=false
  end
 end
 module Hook
  def note(m);r=super;MapIDGalarWildBatch04Boot.activate! if m.to_s.start_with?("MAPID_GALAR_EASTLAKE_7042_WATER_READY","MAPID_GALAR_WILD_BATCH03_READY");r;end
 end
end
Paldea02.singleton_class.prepend(MapIDGalarWildBatch04Boot::Hook) unless Paldea02.singleton_class.ancestors.include?(MapIDGalarWildBatch04Boot::Hook)
MapIDGalarWildBatch04Boot.activate!
