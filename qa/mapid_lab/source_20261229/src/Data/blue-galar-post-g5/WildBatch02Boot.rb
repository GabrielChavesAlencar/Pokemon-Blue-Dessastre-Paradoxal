# Complete Batch02 native source candidate, lifecycle proof required before deployment
module MapIDGalarWildBatch02Boot
 extend self
 SHA256="d36a846bf258df64dfcaa6051028f36fa9c4697a9db056e68ce18d557f1fd684".freeze
 def activate!
  return true if @ready
  return false if @busy||@attempted
  return false unless defined?(MapIDGalarWildAreaClimateRuntime)&&MapIDGalarWildAreaClimateRuntime.configured?&&MapIDGalarWildAreaClimateRuntime.active_daily_maps==[7039]&&MapIDGalarWildAreaClimateRuntime.count_new_tables==32&&defined?(MapIDGalarFixedSectorBattlebacks)&&MapIDGalarFixedSectorBattlebacks.installed?
  @busy=true
  begin
   @attempted=true
   raise "Batch02 actual prior ownership" unless MapIDGalarEncounterBridge.approved_count==350&&MapIDGalarFixedRouteVisibleRuntime.source_tables_count==6&&MapIDGalarLaprasBaySpotCandidate.installed?&&MapIDGalarMineWoobatBridgeCandidate.installed?
   raise "Batch02 exact complete native release" unless MapIDGalarWildAreaClimateRuntime.add_verified_release!(release_id:"WildBatch02",release_sha256:SHA256)&&MapIDGalarWildAreaClimateRuntime.count_new_tables==80&&MapIDGalarActiveDailyWeatherGate.active_daily_maps.sort==[7039,7040,7041,7042]&&MapIDGalarActiveFixedWeatherGate.active_fixed_maps==[7016,7018,7019]
   @ready=true;Paldea02.note("MAPID_GALAR_WILD_BATCH02_READY 48 new tables; 6 previous normal retained; 4 active daily maps");true
  rescue StandardError,ScriptError=>e
   Paldea02.note("MAPID_GALAR_WILD_BATCH02_REFUSED #{e.class}: #{e.message}");false
  ensure
   @busy=false
  end
 end
 module Hook
  def note(m);r=super;MapIDGalarWildBatch02Boot.activate! if m.to_s.start_with?("MAPID_GALAR_FIXED_SECTOR_BATTLEBACKS_READY");r;end
 end
end
Paldea02.singleton_class.prepend(MapIDGalarWildBatch02Boot::Hook) unless Paldea02.singleton_class.ancestors.include?(MapIDGalarWildBatch02Boot::Hook)
MapIDGalarWildBatch02Boot.activate!
