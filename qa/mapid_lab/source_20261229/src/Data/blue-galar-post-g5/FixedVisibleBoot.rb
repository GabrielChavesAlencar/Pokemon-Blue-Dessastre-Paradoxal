# Fixed visible complete source runtime only; pending lifecycle proof.
module MapIDGalarFixedVisibleBoot
 extend self
 ROOT="Data/blue-galar-post-g5".freeze
 PINS={"FixedRouteVisibleSourceData.rb"=>"06bbef8e313daac77e77facf109ce230e3cbc610aabeefd9cdf5746c3ca09b7d","FixedRouteVisibleCatalog.rb"=>"f8e5055001f1bf9a6b855274b3f04902a5cd1903928ce3a756b56321b37acbef","FixedRouteVisibleRuntime.rb"=>"6fede754945e7d3f3fd439e93588489f9d168791db2c159bbcf7fe9645cfd771","FixedRouteVisibleApprovedData.rb"=>"382b1c338a985ab22104bb10ef1f26568081f6c40e71f4d1849ca49717c1ff56"}.freeze
 ORDER=["FixedRouteVisibleSourceData.rb", "FixedRouteVisibleCatalog.rb", "FixedRouteVisibleRuntime.rb"].freeze
 def activate!
  return true if @ready
  return false if @busy||@attempted||!defined?(MapIDGalarWildAreaClimateRuntime)||MapIDGalarWildAreaClimateRuntime.active_daily_maps!=[7039]||MapIDGalarWildAreaClimateRuntime.count_new_tables!=32
  @busy=true
  begin
   @attempted=true
   raise "fixed gate initially dormant" unless MapIDGalarActiveFixedWeatherGate.active_fixed_maps.empty?&&MapIDGalarEncounterBridge.approved_count==350
   PINS.each{|n,h|raise "fixed payload SHA #{n}" unless MapIDGalarEncounterBridge.validate_file("#{ROOT}/#{n}",h)}
   ORDER.each{|n|load "#{ROOT}/#{n}"}
   raise "complete fixed source release" unless MapIDGalarFixedRouteVisibleRuntime.install_verified!(release_sha256:PINS.fetch("FixedRouteVisibleApprovedData.rb"))&&MapIDGalarActiveFixedWeatherGate.active_fixed_maps==[7016,7018,7019]&&MapIDGalarFixedRouteVisibleRuntime.source_tables_count==6
   @ready=true;Paldea02.note("MAPID_GALAR_FIXED_VISIBLE_READY 6 native tables; original R8 normal retained");true
  rescue StandardError,ScriptError=>e
   Paldea02.note("MAPID_GALAR_FIXED_VISIBLE_REFUSED #{e.class}: #{e.message}");false
  ensure
   @busy=false
  end
 end
 module Hook
  def note(message);r=super;MapIDGalarFixedVisibleBoot.activate! if message.to_s.start_with?("MAPID_GALAR_ROLLING_WEATHER_READY");r;end
 end
end
Paldea02.singleton_class.prepend(MapIDGalarFixedVisibleBoot::Hook) unless Paldea02.singleton_class.ancestors.include?(MapIDGalarFixedVisibleBoot::Hook)
MapIDGalarFixedVisibleBoot.activate!
