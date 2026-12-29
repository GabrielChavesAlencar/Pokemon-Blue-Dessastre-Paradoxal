# Exact signed ordinary visible-water actor release; not random Water or fishing or island.
module MapIDGalarEastLakeVisibleWaterBoot
 extend self
 PATH="Data/blue-galar-post-g5/MapIDGalarEastLakeVisibleWater.rb".freeze
 SHA256="df153ce17e6e327025ddc0b2c89504ddd7fabd8c1c6e4c0b5222dcb3d5922e67".freeze
 def ready?;@ready==true;end
 def activate!
  return true if ready?
  return false if @busy||@attempted
  return false unless defined?(MapIDGalarEastLakePureWaterBoot)&&MapIDGalarEastLakePureWaterBoot.ready?&&defined?(MapIDGalarEastLakeShoreRodBoot)&&MapIDGalarEastLakeShoreRodBoot.ready?&&defined?(MapIDGalarWildAreaClimateRuntime)&&MapIDGalarWildAreaClimateRuntime.active_daily_maps.include?(7042)&&MapIDGalarWildAreaClimateRuntime.count_new_tables>=322&&defined?(MapIDGalarEncounterBridge)&&MapIDGalarEncounterBridge.approved_count==350
  @busy=true
  begin
   @attempted=true
   raise "East Lake visible-water payload pin" unless MapIDGalarEncounterBridge.validate_file(PATH,SHA256)
   raise "East Lake visible-water runtime collision" if defined?(MapIDGalarEastLakeVisibleWaterCandidate)
   load PATH
   raise "East Lake visible-water binding refused" unless MapIDGalarEastLakeVisibleWaterCandidate.install!&&MapIDGalarEastLakeVisibleWaterCandidate.ready?
   @ready=true
   Paldea02.note("MAPID_GALAR_EASTLAKE_7042_VISIBLE_WATER_READY 18 source tables; native bike only; separate rod and 350 owner; island held")
   true
  rescue StandardError,ScriptError=>e
   Paldea02.note("MAPID_GALAR_EASTLAKE_7042_VISIBLE_WATER_REFUSED #{e.class}: #{e.message}");false
  ensure
   @busy=false
  end
 end
 module Hook
  def note(m)
   r=super
   MapIDGalarEastLakeVisibleWaterBoot.activate! if m.to_s.start_with?("MAPID_GALAR_EASTLAKE_7042_SHORE_ROD_READY","MAPID_GALAR_POST_G5_READY","PALDEA_FASTBOOT_FINISH")
   r
  end
 end
end
Paldea02.singleton_class.prepend(MapIDGalarEastLakeVisibleWaterBoot::Hook) unless Paldea02.singleton_class.ancestors.include?(MapIDGalarEastLakeVisibleWaterBoot::Hook)
MapIDGalarEastLakeVisibleWaterBoot.activate!
