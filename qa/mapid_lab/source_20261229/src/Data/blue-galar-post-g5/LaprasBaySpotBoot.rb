# Exact native correction; hook only after Rolling and established owner.
module MapIDGalarLaprasBaySpotBoot
 extend self
 PATH="Data/blue-galar-post-g5/MapIDGalarLaprasBaySpot.rb".freeze
 SHA256="f8dcbd1d22701ac8918e8b0fe23b51fa04d90e100cb8b8b9e85c87ff1a3e0d83".freeze
 def activate!
  return true if @ready
  return false if @busy||@attempted
  return false unless defined?(MapIDGalarWildAreaClimateRuntime)&&MapIDGalarWildAreaClimateRuntime.active_daily_maps.include?(7039)&&MapIDGalarWildAreaClimateRuntime.count_new_tables>=32&&defined?(MapIDGalarEncounterBridge)&&MapIDGalarEncounterBridge.approved_count==350
  @busy=true
  begin
   @attempted=true
   raise "Lapras payload SHA" unless MapIDGalarEncounterBridge.validate_file(PATH,SHA256)
   load PATH
   raise "Lapras scoped filter refused" unless MapIDGalarLaprasBaySpotCandidate.install!
   @ready=true
   Paldea02.note("MAPID_GALAR_LAPRAS_BAY_SPOT_READY 49 faces exclude source Lapras; 350 owner unchanged")
   true
  rescue StandardError,ScriptError=>e
   Paldea02.note("MAPID_GALAR_LAPRAS_BAY_SPOT_REFUSED #{e.class}: #{e.message}")
   false
  ensure
   @busy=false
  end
 end
 module Hook
  def note(message);r=super;MapIDGalarLaprasBaySpotBoot.activate! if message.to_s.start_with?("MAPID_GALAR_ROLLING_WEATHER_READY");r;end
 end
end
Paldea02.singleton_class.prepend(MapIDGalarLaprasBaySpotBoot::Hook) unless Paldea02.singleton_class.ancestors.include?(MapIDGalarLaprasBaySpotBoot::Hook)
MapIDGalarLaprasBaySpotBoot.activate!
