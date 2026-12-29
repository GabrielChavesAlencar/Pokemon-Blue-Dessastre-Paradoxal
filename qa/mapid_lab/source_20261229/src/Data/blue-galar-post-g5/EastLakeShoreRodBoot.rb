# Source-backed representative mainland shore only. No global fishing fallback and no island.
module MapIDGalarEastLakeShoreRodBoot
 extend self
 PATH="Data/blue-galar-post-g5/MapIDGalarEastLakeShoreRod.rb".freeze
 SHA256="35441d4d519dd635e2b6b521bd862c40cacadb78d808963313785f64e882f0b5".freeze
 def ready?;@ready==true;end
 def activate!
  return true if ready?
  return false if @busy||@attempted
  return false unless defined?(MapIDGalarEastLakePureWaterBoot)&&MapIDGalarEastLakePureWaterBoot.ready?&&defined?(MapIDGalarWildAreaClimateRuntime)&&MapIDGalarWildAreaClimateRuntime.active_daily_maps.include?(7042)&&MapIDGalarWildAreaClimateRuntime.count_new_tables>=322&&defined?(MapIDGalarEncounterBridge)&&MapIDGalarEncounterBridge.approved_count==350
  @busy=true
  begin
   @attempted=true
   raise "East Lake shore rod payload pin" unless MapIDGalarEncounterBridge.validate_file(PATH,SHA256)
   raise "East Lake shore rod runtime collision" if defined?(MapIDGalarEastLakeShoreRodCandidate)
   load PATH
   raise "East Lake shore rod scoped binding refused" unless MapIDGalarEastLakeShoreRodCandidate.install!&&MapIDGalarEastLakeShoreRodCandidate.ready?
   @ready=true
   Paldea02.note("MAPID_GALAR_EASTLAKE_7042_SHORE_ROD_READY 2 source tables; representative mainland face only; island/water channels held; base350")
   true
  rescue StandardError,ScriptError=>e
   Paldea02.note("MAPID_GALAR_EASTLAKE_7042_SHORE_ROD_REFUSED #{e.class}: #{e.message}");false
  ensure
   @busy=false
  end
 end
 module Hook
  def note(m)
   r=super
   MapIDGalarEastLakeShoreRodBoot.activate! if m.to_s.start_with?("MAPID_GALAR_WILD_BATCH05_READY","MAPID_GALAR_POST_G5_READY","PALDEA_FASTBOOT_FINISH")
   r
  end
 end
end
Paldea02.singleton_class.prepend(MapIDGalarEastLakeShoreRodBoot::Hook) unless Paldea02.singleton_class.ancestors.include?(MapIDGalarEastLakeShoreRodBoot::Hook)
MapIDGalarEastLakeShoreRodBoot.activate!
