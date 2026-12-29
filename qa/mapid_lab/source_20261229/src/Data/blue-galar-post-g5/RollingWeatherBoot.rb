# Verified Rolling exact native lifecycle. Gate default none; no QA.
module MapIDGalarRollingWeatherBoot
 extend self
 ROOT="Data/blue-galar-post-g5".freeze
 PINS={"MapIDGalarDailyWeather.rb"=>"3543fd318ef283c745ce57f8c55b2e53434e97aab9b451837d07efbfad6a3c1e","FixedRouteWeatherSource.rb"=>"469728945c381bafd1cb82041d9f8daef9cd53637bc927d372d25509e0e15693","MapIDGalarFixedRouteWeather.rb"=>"e42d2fce40e87b10fa26d03467185b92b7bab26b8208b95ff5054666a6721d6e","FixedRouteActiveWeatherGate.rb"=>"94ac623ac1da0abb27adc4a4db5275f65d1fd450701a98b4290acc8e2c97c931","MapIDGalarActorWeatherReevaluation.rb"=>"b034c8fcf0eedafa9eacb0f715d707c4c5cd3af8d266f38d7e2653c5e3bf9298","WildAreaClimateSourceData.rb"=>"e1d7a30113d6e5f988f3fe7f9dc2520038988302e0934fe33e28df92e005139a","WildAreaClimateCatalog.rb"=>"4d36ee65524237e6f0f652c05bf9af3514edf9237e7afe19dc407cdabbbaddcb","WildAreaActiveDailyWeatherGate.rb"=>"a592ba61d22277c3ac15024461cb405b72916f45dc7b4c8442ca21c817584684","WildAreaClimateRuntime.rb"=>"e3361c229e3f2eb64eb812474042781a4d4ca78f7a5af1ee9d41eb3bf87e1f40","WildAreaClimateApproved_RollingFields.rb"=>"d2c018fd57bae367329846be7bbdf8297720c17495f1980c328b0b3a23b5c038"}.freeze
 LOAD_ORDER=["MapIDGalarDailyWeather.rb", "FixedRouteWeatherSource.rb", "MapIDGalarFixedRouteWeather.rb", "FixedRouteActiveWeatherGate.rb", "MapIDGalarActorWeatherReevaluation.rb", "WildAreaClimateSourceData.rb", "WildAreaClimateCatalog.rb", "WildAreaActiveDailyWeatherGate.rb", "WildAreaClimateRuntime.rb"].freeze
 def activate!
  return true if @ready
  return false if @busy||@attempted||!defined?(MapIDGalarEncounterBridge)||MapIDGalarEncounterBridge.approved_count!=350||!defined?(MapIDGalarDryVisibleBatch04Runtime)||MapIDGalarDryVisibleBatch04Runtime.source_tables_count!=6||!defined?(MapIDGalarFirstActorOverlayRuntime)||!MapIDGalarFirstActorOverlayRuntime.configured?
  @busy=true
  begin
   PINS.each{|name,d|raise "Rolling weather payload SHA #{name}" unless MapIDGalarEncounterBridge.validate_file("#{ROOT}/#{name}",d)}
   @attempted=true; LOAD_ORDER.each{|name|load "#{ROOT}/#{name}"}
   raise "Rolling dormant gates" unless MapIDGalarActiveDailyWeatherGate.install!&&MapIDGalarActiveFixedWeatherGate.install!&&MapIDGalarActiveDailyWeatherGate.active_daily_maps.empty?&&MapIDGalarActiveFixedWeatherGate.active_fixed_maps.empty?
   raise "Rolling native providers" unless MapIDGalarDailyWeather.install!&&MapIDGalarFixedRouteWeather.install!&&MapIDGalarActorWeatherReevaluation.install!&&MapIDGalarWildAreaClimateRuntime.install!
   raise "Rolling complete release" unless MapIDGalarWildAreaClimateRuntime.add_verified_release!(release_id:"RollingFields",release_sha256:"d2c018fd57bae367329846be7bbdf8297720c17495f1980c328b0b3a23b5c038")&&MapIDGalarWildAreaClimateRuntime.active_daily_maps==[7039]&&MapIDGalarWildAreaClimateRuntime.count_new_tables==32&&MapIDGalarActiveFixedWeatherGate.active_fixed_maps.empty?
   @ready=true;Paldea02.note("MAPID_GALAR_ROLLING_WEATHER_READY 32 new tables; 4 normal retained; base350; fixed disabled") if defined?(Paldea02);true
  rescue StandardError,ScriptError=>e
   Paldea02.note("MAPID_GALAR_ROLLING_WEATHER_REFUSED #{e.class}: #{e.message}") if defined?(Paldea02);false
  ensure
   @busy=false
  end
 end
 module Hook
  def note(message);r=super;MapIDGalarRollingWeatherBoot.activate! if message.to_s.start_with?("MAPID_GALAR_DRY_VISIBLE_BATCH04_READY");r;end
 end
end
Paldea02.singleton_class.prepend(MapIDGalarRollingWeatherBoot::Hook) unless Paldea02.singleton_class.ancestors.include?(MapIDGalarRollingWeatherBoot::Hook)
MapIDGalarRollingWeatherBoot.activate!
